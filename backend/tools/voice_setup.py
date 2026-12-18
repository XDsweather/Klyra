"""Fetch pinned, checksum-verified OvozAI ONNX weights for offline use."""
from hashlib import sha256
from urllib.request import urlopen
from backend.config import VOICE_DIR

STT = "ovoz-stt-v1-220m/resolve/2296a867195b541cb369fcd71593b19cf5879f29/onnx/"
TTS = "ovoz-tts-v1/resolve/6db443b3c1984bcdf5a8f026af08c02c19206851/"
MODELS = {
    "ctc.int8.onnx": (STT,"5B655FBEA48B2BD7179BAA28CCA8BFF76572D347D38B2EA194E595FDA5D537F4"),
    "features.onnx": (STT,"FE71AE019464C489959362ABD8212CB99B2F4FB64FD013C25CE01C1AC56BEC45"),
    "ovoz-tts-v1.onnx": (TTS,"5DDA4E4D24A0079C1C0FC4A0800E7EE87BFFDFEB1CBB394A75830224F7806574"),
}
if __name__=="__main__":
    for name,(src,checksum) in MODELS.items():
        dst=VOICE_DIR/name
        if dst.exists() and sha256(dst.read_bytes()).hexdigest().upper()==checksum:
            continue
        print(name,flush=True)
        tmp=dst.with_suffix(".part")
        with urlopen("https://huggingface.co/ali10x/"+src+name,timeout=90) as inp,tmp.open("wb") as out:
            while chunk:=inp.read(1024*1024):
                out.write(chunk)
        if sha256(tmp.read_bytes()).hexdigest().upper()!=checksum:
            raise ValueError("Checksum mismatch")
        tmp.replace(dst)
