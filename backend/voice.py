"""CPU-only Uzbek speech recognition and synthesis. No microphone recordings are saved."""
import io
import json
import wave
from functools import lru_cache
from threading import Lock
from typing import Annotated

import numpy as np
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from . import config as cfg

router = APIRouter(prefix="/api")
mutex = Lock()


@lru_cache(maxsize=3)
def session(name):
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    options.inter_op_num_threads = 1
    return ort.InferenceSession(str(cfg.VOICE_DIR / name),options,providers=["CPUExecutionProvider"])


def transcribe(audio):
    tokens = json.loads((cfg.VOICE_DIR/"tokens.json").read_text(encoding="utf-8"))
    with mutex:
        features, length = session("features.onnx").run(None,{"audio":audio[None,:]})
        probs, sizes = session("ctc.int8.onnx").run(None,{"features":features,"feature_lengths":length})
    seq = probs[0,:int(sizes[0])].argmax(axis=-1)
    return "".join(tokens[index] for i,index in enumerate(seq)
                   if index<len(tokens) and (i==0 or seq[i-1]!=index)).strip()


def synthesize(ids, stress):
    with mutex:
        data = {"tokens":np.array([ids],np.int64),"stress":np.array([stress],np.int64),
                "voice":np.array([0],np.int64),"speed":np.array([0.98],np.float32),
                "pitch_shift":np.array([0.0],np.float32),"pitch_range":np.array([1.04],np.float32)}
        audio = session("ovoz-tts-v1.onnx").run(["audio"],data)[0].ravel()
    out = io.BytesIO()
    with wave.open(out,"wb") as w:
        w.setparams((1,2,24000,0,"NONE",""))
        w.writeframes((np.clip(audio,-1,1)*32000).astype("<i2").tobytes())
    return out.getvalue()


class Speech(BaseModel):
    ids: list[Annotated[int,Field(ge=0,le=45)]] = Field(min_length=3,max_length=512)
    stress: list[Annotated[int,Field(ge=0,le=1)]] = Field(min_length=3,max_length=512)


@router.post("/stt")
async def stt(request:Request):
    if not cfg.VOICE:
        raise HTTPException(503,"Ovoz modeli ulanmagan.")
    raw = await request.body()
    if not 6400 <= len(raw) <= 16000*2*20 or len(raw)%2:
        raise HTTPException(422,"16 kHz PCM16, koʻpi bilan 20 soniya.")
    audio = np.frombuffer(raw,dtype="<i2").astype(np.float32)/32768
    return {"text":await run_in_threadpool(transcribe,audio)}


@router.post("/tts")
def tts(body:Speech):
    if not cfg.VOICE:
        raise HTTPException(503,"Ovoz modeli ulanmagan.")
    if len(body.ids)!=len(body.stress) or body.ids[0]!=1 or body.ids[-1]!=2:
        raise HTTPException(422)
    return Response(synthesize(body.ids,body.stress),media_type="audio/wav")
