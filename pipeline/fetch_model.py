#!/usr/bin/env python3
"""Fetch the original pinned SoMark model and layout weights, or verify an existing file link."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import os
import shutil
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

MODEL = json.loads(Path(__file__).with_name("model.json").read_bytes())


def hashes(path):
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            sha.update(chunk)
            md5.update(chunk)
    return sha.hexdigest(), md5.hexdigest()


def check(path, spec):
    return path.is_file() and path.stat().st_size == spec["bytes"] and hashes(path) == (spec["sha256"], spec["md5"])


def fetch(path, spec):
    partial = path.with_name(path.name + ".download")
    url = f"https://huggingface.co/{MODEL['repository']}/resolve/{MODEL['revision']}/{quote(spec['path'])}"
    for attempt in range(4):
        offset = partial.stat().st_size if partial.exists() else 0
        if offset == spec["bytes"] and check(partial, spec):
            break
        if offset >= spec["bytes"]:
            partial.unlink()
            offset = 0
        headers = {"Range":f"bytes={offset}-"} if offset else {}
        try:
            with urlopen(Request(url + f"?download=true&attempt={attempt}",headers=headers),timeout=120) as response:
                append = offset and response.status == 206
                if append and response.headers.get("Content-Range") != f'bytes {offset}-{spec["bytes"]-1}/{spec["bytes"]}':
                    raise ValueError("Unexpected range for " + spec["path"])
                with partial.open("ab" if append else "wb") as tgt:
                    chunk = response.read(65536)
                    if chunk:
                        tgt.write(chunk)
                        tgt.flush()
                        print("Received payload bytes for", spec["path"], flush=True)
                    shutil.copyfileobj(response, tgt, length=512*1024)
            if not check(partial, spec):
                raise ValueError("Downloaded bytes fail the registered checksums")
            break
        except (OSError, ValueError, EOFError):
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    partial.replace(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--link-from", type=Path, help="reuse files from a verified existing model directory")
    p.add_argument("--verify", action="store_true", help="check every file without downloading")
    args = p.parse_args()
    root = args.directory.expanduser().resolve()
    if args.verify:
        for row in MODEL["files"]:
            if not check(root / row["path"], row):
                raise ValueError(f"Missing or mismatched registered file: {row['path']}")
        print(f"Verified all {len(MODEL['files'])} pinned model files", flush=True)
        return
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".oxr-install.lock").open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for row in MODEL["files"]:
            path = root / row["path"]
            if check(path,row):
                path.with_name(path.name + ".download").unlink(missing_ok=True)
                print("Verified existing",row["path"],flush=True)
                continue
            if path.exists():
                raise ValueError(f"Missing or mismatched registered file: {path}")
            path.parent.mkdir(parents=True,exist_ok=True)
            if args.link_from:
                original = (args.link_from / row["path"]).resolve()
                if not check(original,row):
                    raise ValueError(f"Source does not match the manifest: {original}")
                path.symlink_to(original)
                path.with_name(path.name + ".download").unlink(missing_ok=True)
                print("Linked verified",row["path"],flush=True)
            else:
                fetch(path,row)
        print(f"Verified all {len(MODEL['files'])} pinned model files",flush=True)


if __name__ == "__main__":
    main()
