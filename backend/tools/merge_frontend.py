"""Import exactly three frontend directories, with validation and rollback."""

import os
import shlex
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

NAMES = ("static", "pitch", "data")


def extract(archive, folder):
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist()) > 25000 or sum(i.file_size for i in z.infolist()) > 3 * 1024**3:
            raise ValueError("Archive too large")
        for entry in z.infolist():
            path = PurePosixPath(entry.filename.replace("\\", "/"))
            if path.is_absolute() or ".." in path.parts or any(":" in p for p in path.parts):
                raise ValueError("Invalid archive path")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("Symlink in archive")
            if not path.parts or path.parts[0] == "__MACOSX":
                continue
            target = folder.joinpath(*path.parts)
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(entry) as src, target.open("xb") as dest:
                    shutil.copyfileobj(src, dest)


def validate(folder):
    for name in NAMES:
        if not (folder / name).is_dir() or (folder / name).is_symlink():
            raise ValueError("Missing or unsafe " + name + " directory")
    for name in ("static", "pitch"):
        if not (folder / name / "index.html").is_file():
            raise ValueError("Missing " + name + "/index.html")


def merge(source: Path, root: Path):
    source = source.expanduser().resolve(strict=True)
    root = root.resolve(strict=True)
    if source == root or source in root.parents:
        raise ValueError("Choose a separate frontend export")
    with tempfile.TemporaryDirectory(dir=root / "backend", prefix=".merge-") as tmp:
        tmp = Path(tmp)
        if source.is_file():
            unpack = tmp / "export"
            unpack.mkdir()
            extract(source, unpack)
            source = unpack
        if not (source / "static").is_dir():
            matches = [
                d.parent for d in source.rglob("static") if d.is_dir() and (d.parent / "pitch").is_dir()
            ]
            if len(matches) != 1:
                raise ValueError("Expected one frontend project")
            source = matches[0]
        validate(source)
        staged = tmp / "staged"
        old = tmp / "previous"
        old.mkdir()
        for name in NAMES:
            src = source / name
            target = root / name
            if target.is_symlink() or (target.exists() and not target.is_dir()):
                raise ValueError("Unsafe destination " + name)
            if src.resolve() != src or any(p.is_symlink() for p in src.rglob("*")):
                raise ValueError("Symbolic links are not supported")
            shutil.copytree(src, staged / name, symlinks=True)
        validate(staged)
        moved = []
        try:
            for name in NAMES:
                target = root / name
                if target.exists():
                    os.replace(target, old / name)
                moved.append(name)
                os.replace(staged / name, target)
            validate(root)
        except BaseException:
            for name in reversed(moved):
                if (root / name).exists():
                    os.replace(root / name, staged / name)
                if (old / name).exists():
                    os.replace(old / name, root / name)
            raise


def input_path(value):
    literal = Path(value.strip()).expanduser()
    if literal.exists():
        return literal
    parts = shlex.split(value)
    if len(parts) != 1:
        raise ValueError("Choose one folder or zip")
    return Path(parts[0])
