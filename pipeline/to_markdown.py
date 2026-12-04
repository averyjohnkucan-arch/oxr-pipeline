#!/usr/bin/env python3
"""Convert a local PDF or image using the running SoMark OXR all-in-one API."""
import argparse
import mimetypes
import os
from pathlib import Path
import tempfile
import httpx


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("-o","--output", type=Path)
    p.add_argument("--url",default="http://127.0.0.1:8000")
    a = p.parse_args()
    if a.output and a.output.resolve() == a.input.resolve():
        p.error("The output path must differ from the source document")
    with a.input.open("rb") as f, httpx.Client(timeout=httpx.Timeout(900,connect=20),trust_env=False) as client:
        response = client.post(a.url.rstrip("/") + "/v1/parse/sync",
                               files={"file":(a.input.name,f,mimetypes.guess_type(a.input.name)[0] or "application/octet-stream")},
                               data={"api_key":"dummy","output_formats":"markdown"})
        response.raise_for_status()
        result = response.json()
    if result.get("code") != 0 or result.get("data",{}).get("error"):
        raise ValueError(result.get("message","OXR returned a processing error"))
    content = result["data"]["result"]
    if content["file_name"] != a.input.name or not isinstance(content["outputs"].get("markdown"),str):
        raise ValueError("Unmatched OXR response")
    md = content["outputs"]["markdown"]
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=a.output.parent,mode="w",encoding="utf-8",delete=False) as f:
            name = f.name
            f.write(md)
        os.replace(name, a.output)
    else:
        print(md)


if __name__ == "__main__":
    main()
