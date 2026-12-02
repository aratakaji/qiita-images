"""Copy reviewed images from the private article repo into this public repo.

Usage: sync_images.py <source images dir> <destination repo root>

Only real image files are copied. Existing files are never overwritten or
deleted, so an image that a published article already shows cannot change.
"""
import re
import shutil
import sys
from pathlib import Path

MAX_BYTES = 5 * 1024 * 1024
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
RESERVED_TOP = {"scripts"}
MAGIC = {
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"),
}


def looks_like_image(path: Path) -> bool:
    suffix = path.suffix.lower()
    with path.open("rb") as handle:
        head = handle.read(16)
    if suffix == ".webp":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    return any(head.startswith(magic) for magic in MAGIC.get(suffix, ()))


def reject_reason(source: Path, relative: Path) -> str:
    parts = relative.parts
    if len(parts) < 2:
        return "must be inside a folder"
    if parts[0] in RESERVED_TOP or not all(NAME.match(part) for part in parts):
        return "path has a reserved or unsafe name"
    if source.is_symlink() or not source.is_file():
        return "not a regular file"
    if source.suffix.lower() not in MAGIC and source.suffix.lower() != ".webp":
        return "not an allowed image type"
    if source.stat().st_size > MAX_BYTES:
        return "larger than 5 MB"
    if not looks_like_image(source):
        return "content is not an image"
    return ""


def sync(source_root: Path, dest_root: Path) -> int:
    copied = 0
    if not source_root.is_dir():
        print("no images directory in the source; nothing to do")
        return copied
    for source in sorted(source_root.rglob("*")):
        if source.is_dir() and not source.is_symlink():
            continue
        relative = source.relative_to(source_root)
        reason = reject_reason(source, relative)
        if reason:
            print(f"skip   {relative}: {reason}")
            continue
        dest = dest_root / relative
        if dest.exists():
            if dest.read_bytes() != source.read_bytes():
                print(f"skip   {relative}: already published with different content (use a new file name)")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        copied += 1
        print(f"copied {relative}")
    print(f"copied {copied} file(s)")
    return copied


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sync(Path(sys.argv[1]), Path(sys.argv[2]))
