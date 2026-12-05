"""Request-scoped figure output for the document API and online demo."""

import base64
from contextvars import ContextVar
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import tempfile
from uuid import uuid4

import cv2
import numpy as np

from oxr.config.settings import settings


def api_image_directory() -> Path:
    return Path(settings.pipeline.image_output_dir) / "api-images"


@dataclass(frozen=True)
class ImageAssets:
    directory: Path
    url_prefix: str
    mode: str = "demo"

    def save(self, image: np.ndarray) -> str:
        if self.mode == "none":
            return ""
        ok, encoded = cv2.imencode(".png", image)
        if not ok:
            raise ValueError("Unable to encode an output image.")
        data = encoded.tobytes()
        if self.mode == "base64":
            return "data:image/png;base64," + base64.b64encode(data).decode("ascii")
        self.directory.mkdir(parents=True, exist_ok=True)
        if self.mode == "demo":
            name = f"block-{uuid4().hex}.png"
            (self.directory / name).write_bytes(data)
        else:
            name = hashlib.sha256(data).hexdigest() + ".png"
            path = self.directory / name
            if not path.is_file():
                with tempfile.NamedTemporaryFile(dir=self.directory, delete=False) as tmp:
                    try:
                        tmp.write(data)
                        tmp.close()
                        os.replace(tmp.name, path)
                    finally:
                        Path(tmp.name).unlink(missing_ok=True)
        return self.url_prefix.rstrip("/") + "/" + name


image_assets: ContextVar[ImageAssets | None] = ContextVar("oxr_image_assets", default=None)
