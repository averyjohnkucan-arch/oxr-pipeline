import base64
import hashlib
import importlib.util
from pathlib import Path
import shutil
from urllib.parse import unquote

import cv2
import httpx
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient

from oxr.config.settings import settings
from oxr.pipeline.image_assets import ImageAssets, api_image_directory
from oxr.server.routes import router

client_path = Path(__file__).resolve().parents[2] / "pipeline" / "to_markdown.py"
spec = importlib.util.spec_from_file_location("oxr_markdown_export", client_path)
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


def test_figure_formats_and_relocatable_export(tmp_path, monkeypatch):
    monkeypatch.setattr(settings.pipeline, "image_output_dir", str(tmp_path / "private-server"))
    image = np.arange(12 * 9 * 3, dtype=np.uint8).reshape(12, 9, 3)
    directory = api_image_directory()
    assert ImageAssets(directory, "/v1/images", "none").save(image) == ""
    inline = ImageAssets(directory, "/v1/images", "base64").save(image)
    original = base64.b64decode(inline.removeprefix("data:image/png;base64,"), validate=True)
    assert not directory.exists()
    ref = ImageAssets(directory, "/v1/images", "url").save(image)
    digest = hashlib.sha256(original).hexdigest()
    assert ref == f"/v1/images/{digest}.png"
    app = FastAPI()
    app.include_router(router, prefix="/v1")
    with TestClient(app) as api:
        response = api.get(ref)
        assert response.status_code == 200 and response.content == original
    input_text = f'![Plot]({ref})\n<table><tr><td><img src="{ref}"></td></tr></table>'
    calls = []

    def load(request):
        calls.append(request.url.path)
        return httpx.Response(200, content=original)

    output = tmp_path / "exports" / "new chart.md"
    with httpx.Client(transport=httpx.MockTransport(load)) as client:
        text = export.export_figures(input_text, client, "http://localhost", output)
    export.write_atomic(output, text.encode())
    assert calls == [ref] and ref not in text
    assert text.count("new%20chart.assets/" + digest + ".png") == 2
    moved = tmp_path / "moved"
    shutil.move(output.parent, moved)
    asset = moved / unquote("new%20chart.assets/" + digest + ".png")
    assert np.array_equal(cv2.imread(str(asset)), image)


def test_export_preserves_code_and_downloads_only_actual_figures(tmp_path):
    png = cv2.imencode(".png", np.zeros((2, 3, 3), dtype=np.uint8))[1].tobytes()
    digest = hashlib.sha256(png).hexdigest()
    path = f"/v1/images/{digest}.png"
    real = f"![chart]({path})"
    missing = f'![](/v1/images/{"0" * 64}.png)'
    fenced = f"> ~~~~markdown\r\n> {missing}\r\n> ~~~\r\n> {real}\r\n> ~~~~\r\n\r\n"
    indented = f"    {missing}\r\n\r\n"
    mixed = f"`{real}` and "
    unclosed = f"\r\n\r\n```markdown\r\n{missing}"
    source = fenced + indented + mixed + real + unclosed
    calls = []

    def get_image(request):
        calls.append(request.url.path)
        assert request.url.path == path
        return httpx.Response(200, content=png)

    with httpx.Client(transport=httpx.MockTransport(get_image)) as client:
        result = export.export_figures(source, client, "http://localhost", tmp_path / "scan.md")
    assert result == fenced + indented + mixed + f"![chart](scan.assets/{digest}.png)" + unclosed
    assert calls == [path]
