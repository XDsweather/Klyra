"""Build an isolated x64 ZIP from a verified Python embeddable distribution and a clean venv."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

root = Path(__file__).resolve().parents[1]
def stage(embed, dest):
    if sys.version_info[:2] != (3, 12) or sys.prefix == sys.base_prefix:
        raise SystemExit("Run with the clean Python 3.12 project virtualenv.")
    if dest.exists():
        raise SystemExit("Use an empty staging location.")
    dest.mkdir(parents=True)
    compiler = Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([compiler,"/nologo","/target:winexe","/platform:x64","/optimize+",
                    "/out:"+str(dest/"Klyra.exe"),root/"desktop/Klyra.cs"],check=True)
    runtime = dest/"python"
    shutil.copytree(embed, runtime)
    (runtime/"python312._pth").write_text("python312.zip\n.\nLib/site-packages\n../app\n",encoding="ascii")
    exclude=shutil.ignore_patterns("pip","pip-*","pygments*","_pytest","pytest*","__pycache__",
        "*.pyc","direct_url.json","*.log","*.pem.key",".env*","tests","test","RECORD")
    shutil.copytree(Path(sys.prefix)/"Lib/site-packages",runtime/"Lib/site-packages",ignore=exclude)
    sync(dest)


def sync(dest):
    app = dest/"app"
    for pattern in ["backend/*.py","backend/*.sql","backend/*.yaml","backend/agents/*.py",
                    "backend/tools/*.py","backend/models/voice/*.onnx","backend/models/voice/LICENSE*",
                    "backend/models/voice/tokens.json","static/**/*","pitch/**/*","data/demo/*.zip",
                    "data/*.xlsx","data/archive/*","LICENSE","THIRD_PARTY.md"]:
        for source in root.glob(pattern):
            if not source.is_file() or source.name.startswith(".") or source.is_symlink():
                continue
            target = app / source.relative_to(root)
            target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(source,target)
    shutil.copyfile(root/"desktop/Qollanma.txt",dest/"Qollanma.txt")
    for name in ("ctc.int8.onnx", "features.onnx", "ovoz-tts-v1.onnx"):
        assert (app/"backend/models/voice"/name).is_file()


def package(dest, output):
    sync(dest)
    tmp = output.with_suffix(".tmp")
    with ZipFile(tmp,"w",compression=ZIP_DEFLATED,compresslevel=4) as archive:
        for path in sorted(dest.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            name = path.relative_to(dest)
            if (path.name.startswith(".env") or path.suffix.lower() in {".sqlite",".db",".key",".log"}
                or set(name.parts) & {"runtime","snapshots",".git","browser"} or path.is_symlink()):
                raise ValueError(name)
            archive.write(path,Path("Klyra-Windows")/name,
                          compress_type=ZIP_STORED if path.suffix in (".zip",".onnx") else ZIP_DEFLATED)
    with ZipFile(tmp) as z:
        assert z.testzip() is None
    tmp.replace(output)
    print(output.name,output.stat().st_size,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("dest",type=Path)
    parser.add_argument("--embed",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.embed:
        stage(args.embed,args.dest)
    if args.output:
        package(args.dest,args.output)
