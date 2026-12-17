"""Optional real YOLO test using only the image bundled with Ultralytics in a temporary video."""

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def run(folder):
    os.environ.update(
        KLYRA_STATE=folder,
        YOLO_CONFIG_DIR=str(Path(folder) / "yolo"),
        MPLCONFIGDIR=str(Path(folder) / "mpl"),
        YOLO_OFFLINE="true",
        YOLO_AUTOINSTALL="false",
        KLYRA_DATA=folder,
        DEMO_MODE="true",
        KLYRA_NO_CAMERA="0",
        TG_TOKEN="",
        KLYRA_NO_LLM="1",
        DASHBOARD_PASSWORD="test",
    )
    import cv2
    import numpy as np
    from fastapi.testclient import TestClient
    from ultralytics.utils import ASSETS

    from backend.api import app

    frame = cv2.imread(str(ASSETS / "bus.jpg"))
    h, w = frame.shape[:2]
    out = cv2.VideoWriter(
        str(Path(folder) / "demo_camera.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 10, (w, h)
    )
    assert out.isOpened()
    for _ in range(5):
        out.write(frame)
    out.release()
    with TestClient(app) as client:
        client.post("/api/login", json={"password": "test"})
        start = time.monotonic()
        while time.monotonic() - start < 75:
            rows = client.get("/api/alerts").json()
            if any(r["type"] == "no_helmet" for r in rows):
                break
            time.sleep(0.25)
        row = next(r for r in rows if r["type"] == "no_helmet")
        assert client.get("/api/health").json()["camera"] == "ok"
        photo = client.get(row["snapshot_url"]).content
        masked = cv2.imdecode(np.frombuffer(photo, np.uint8), cv2.IMREAD_COLOR)
        assert (
            masked.shape == frame.shape
            and cv2.Laplacian(masked, cv2.CV_64F).var() < cv2.Laplacian(frame, cv2.CV_64F).var()
        )
        print(
            "PASS real YOLO + PPE, video, event bus, private blurred JPEG",
            round(time.monotonic() - start, 2),
            "s",
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(folder)
