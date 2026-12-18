"""Offline YOLOv8n person and PPE detection. No raw camera frames are persisted."""

import asyncio
import hashlib
import logging
import os
import re
import threading
import time
import uuid
from datetime import datetime
from functools import partial
from pathlib import Path

from . import config as cfg
from . import db, eventbus

HASHES = {
    "yolov8n": "f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36",
    "ppe": "07172ef3ae9e256c40a1fb0ce3eefe5547d90170645aa73dded0fffc382cdb31",
}


def after_hours(hours: str, now: datetime) -> bool:
    times = re.findall(r"(\d{1,2}):(\d{2})", hours)
    if len(times) != 2:
        return False
    start, end = [int(h) * 60 + int(m) for h, m in times]
    minute = now.hour * 60 + now.minute
    if start == end:
        return False
    if start < end:
        return not start <= minute < end
    return end <= minute < start


def violations(persons, gear, shape, hours, now):
    import cv2
    import numpy as np

    h, w = shape[:2]
    zones = [np.array(points, np.float32) for points in cfg.ZONES.values()]
    flags = set()
    for x, y, r, b in persons:
        pos = ((x + r) / 2 / w, b / h)
        height = b - y
        if any(cv2.pointPolygonTest(poly, pos, False) >= 0 for poly in zones):
            flags.add("restricted_zone")
        if after_hours(hours, now):
            flags.add("after_hours")
        visible = {
            label
            for label, cx, cy in gear
            if x <= cx <= r
            and y - 0.12 * height <= cy <= b
            and (
                cy <= y + 0.4 * height
                if label == "helmet"
                else y + 0.10 * height <= cy <= y + 0.8 * height
            )
        }
        if "helmet" not in visible:
            flags.add("no_helmet")
        if "vest" not in visible:
            flags.add("no_vest")
    return flags


class Cooldown:
    def __init__(self):
        self.last = {}

    def accept(self, flags, now):
        ready = []
        for rule in cfg.RULES:
            if rule in flags and now - self.last.get(rule, -1e9) >= cfg.COOLDOWN:
                ready.append(rule)
                self.last[rule] = now
        return ready


def snapshot(frame, persons):
    import cv2

    h, w = frame.shape[:2]
    # Obscure the entire scene for bystanders; further blur each head area.
    tiny = cv2.resize(frame, (max(1, w // 16), max(1, h // 16)), interpolation=cv2.INTER_AREA)
    safe = cv2.GaussianBlur(cv2.resize(tiny, (w, h)), (23, 23), 12)
    for x, y, r, b in persons:
        x, y, r, b = max(0, int(x)), max(0, int(y)), min(w, int(r)), min(h, int(b))
        top = int(y + 0.42 * (b - y))
        if r > x and top > y:
            roi = safe[y:top, x:r]
            roi[:] = cv2.GaussianBlur(roi, (61, 61), 25)
            cv2.rectangle(safe, (x, y), (r, b), (70, 145, 255), 3)
    name = uuid.uuid4().hex + ".jpg"
    if not cv2.imwrite(str(cfg.SNAPSHOTS / name), safe):
        raise OSError("Snapshot write failed")
    return name


def device_for(torch):
    try:
        if torch.cuda.is_available():
            return 0
        if torch.backends.mps.is_available():
            return "mps"
    except (AttributeError, RuntimeError):
        pass
    return "cpu"


class Detector:
    def __init__(self):
        import torch
        from ultralytics import YOLO

        self.device = device_for(torch)
        self.models = {}
        for name, digest in HASHES.items():
            file = cfg.BASE / "models" / (name + ".pt")
            if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                raise ValueError("Invalid weights")
            self.models[name] = YOLO(file, task="detect")

    def detect(self, frame):
        persons = []
        gear = []
        for name, m in self.models.items():
            try:
                result = m.predict(frame, conf=0.36, imgsz=480, device=self.device, verbose=False)[0]
            except Exception:
                if self.device == "cpu":
                    raise
                logging.warning("Accelerator unavailable; retrying on CPU")
                self.device = "cpu"
                for detector in self.models.values():
                    detector.predictor = None
                result = m.predict(frame, conf=0.36, imgsz=480, device="cpu", verbose=False)[0]
            for x, y, r, b, conf, cls in result.boxes.data.cpu().tolist():
                label = result.names[int(cls)].lower()
                if name == "yolov8n" and label == "person":
                    persons.append((x, y, r, b))
                if name == "ppe" and label in ("helmet", "vest"):
                    gear.append((label, (x + r) / 2, (y + b) / 2))
        return persons, gear


def process(source, stop, loop, cooldown):
    import cv2

    capture = cv2.VideoCapture(int(source) if source.isdigit() else source)
    try:
        if not capture.isOpened():
            raise OSError("Cannot open camera")
        detector = Detector()
        rewind = False
        while not stop.is_set():
            ok, frame = capture.read()
            if not ok:
                if not rewind and not source.isdigit() and Path(source).is_file():
                    capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    rewind = True
                    continue
                raise OSError("No camera frame")
            rewind = False
            people, gear = detector.detect(frame)
            biz = db.business()
            flags = violations(people, gear, frame.shape, biz["hours"], datetime.now())
            ready = cooldown.accept(flags, time.monotonic())
            if eventbus.services["camera"] != "ok":
                eventbus.services.update(camera="ok", camera_source=source_label(source))
                logging.getLogger("uvicorn.error").info("Camera active: %s", source_label(source))
            if ready and not stop.is_set():
                filename = snapshot(frame, people)
                for flag in ready:
                    loop.call_soon_threadsafe(
                        partial(eventbus.emit, "vision", org=biz["id"], kind=flag, snapshot=filename)
                    )
            stop.wait(0.18)
    finally:
        capture.release()


def source_label(source):
    if source.isdigit():
        return "webcam:" + source
    if "://" in source:
        return "rtsp"
    return "demo_camera.mp4" if cfg.DEMO_MODE else "video"


def candidates():
    if os.getenv("KLYRA_NO_CAMERA") == "1" or cfg.CAMERA.lower() == "off":
        return []
    if cfg.DEMO_MODE:
        path = Path(cfg.CAMERA)
        try:
            if path.is_file() and path.stat().st_size:
                return [str(path), "0"]
        except OSError:
            pass
        return ["0"]
    if not cfg.CAMERA or cfg.CAMERA.lower() == "off" or (cfg.OFFLINE and "://" in cfg.CAMERA):
        return []
    return [cfg.CAMERA]


async def watchdog():
    logger = logging.getLogger("uvicorn.error")
    eventbus.services.update(camera="off", camera_source="off")
    stop = threading.Event()
    cooldown = Cooldown()
    try:
        while sources := candidates():
            for source in sources:
                logger.info("Trying camera source: %s", source_label(source))
                try:
                    await asyncio.to_thread(process, source, stop, asyncio.get_running_loop(), cooldown)
                except Exception as exc:
                    logger.warning("Camera %s unavailable: %s", source_label(source), type(exc).__name__)
                eventbus.services.update(camera="off", camera_source="off")
            logger.info("Camera off; next check in 30 seconds")
            await asyncio.sleep(30)
    finally:
        stop.set()
        eventbus.services.update(camera="off", camera_source="off")
