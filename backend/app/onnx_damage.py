"""Serve a trusted post-NMS detector with an explicit ONNX bundle contract."""

import importlib.util
from threading import Lock
from typing import Literal

import numpy as np
from fastapi import HTTPException
from PIL import Image
from pydantic import Field

from .config import ROOT
from .pricing import checksum
from .providers import Unavailable
from .schemas import DamageResult, Detection, Schema, Text


class DetectorManifest(Schema):
    schema_version: Literal[1]
    version: Text
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    labels: list[Text] = Field(min_length=1, max_length=100)
    input_size: int = Field(ge=160, le=1280)
    confidence_threshold: float = Field(ge=0, le=1)


class OnnxDamage:
    def __init__(self, artifact, manifest: DetectorManifest):
        self.artifact = artifact
        self.manifest = manifest
        self._session = None
        self._failed = False
        self._lock = Lock()

    def status(self):
        message = "The configured damage model could not be loaded." if self._failed else "Configured local ONNX detector"
        return {"state": "error" if self._failed else "available", "version": self.manifest.version,
                "checksum": self.manifest.sha256, "message": message}

    def _get_session(self):
        with self._lock:
            if self._failed:
                raise HTTPException(503, self.status()["message"])
            if self._session is None:
                try:
                    import onnxruntime as ort

                    if checksum(self.artifact) != self.manifest.sha256:
                        raise ValueError("Damage artifact does not match its manifest.")
                    options = ort.SessionOptions()
                    options.intra_op_num_threads = 1
                    options.inter_op_num_threads = 1
                    session = ort.InferenceSession(str(self.artifact), sess_options=options, providers=["CPUExecutionProvider"])
                    if len(session.get_inputs()) != 1 or len(session.get_outputs()) != 1:
                        raise ValueError("Damage model must have one image input and one detection output.")
                    self._session = session
                except Exception:
                    self._failed = True
                    raise HTTPException(503, self.status()["message"]) from None
            return self._session

    def detect(self, image):
        session = self._get_session()
        width, height = image.size
        size = self.manifest.input_size
        scale = min(size / width, size / height)
        resized_width, resized_height = max(1, round(width * scale)), max(1, round(height * scale))
        left, top = (size - resized_width) // 2, (size - resized_height) // 2
        padded = Image.new("RGB", (size, size), (114, 114, 114))
        padded.paste(image.resize((resized_width, resized_height), Image.Resampling.BILINEAR), (left, top))
        tensor = np.asarray(padded, dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
        boxes = np.asarray(session.run(None, {session.get_inputs()[0].name: tensor})[0])
        if boxes.ndim == 3 and boxes.shape[0] == 1:
            boxes = boxes[0]
        if boxes.ndim != 2 or boxes.shape[1] != 6:
            raise HTTPException(502, "The damage model returned an invalid detection shape.")

        detections = []
        for x1, y1, x2, y2, score, category in boxes:
            if not np.isfinite([x1, y1, x2, y2, score, category]).all() or not self.manifest.confidence_threshold <= score <= 1:
                continue
            index = int(category)
            if category != index or not 0 <= index < len(self.manifest.labels):
                continue
            x1, x2 = np.clip((np.array([x1, x2]) * size - left) * width / resized_width, 0, width)
            y1, y2 = np.clip((np.array([y1, y2]) * size - top) * height / resized_height, 0, height)
            if x1 < x2 and y1 < y2:
                detections.append(Detection(label=self.manifest.labels[index], box=(x1, y1, x2, y2), confidence=score))
        detections.sort(key=lambda detection: detection.confidence, reverse=True)
        return DamageResult(width=width, height=height, model_version=self.manifest.version, detections=detections[:500])


def create(settings):
    bundle = ROOT / "ml_models" / "damage"
    artifact, manifest = bundle / "model.onnx", bundle / "manifest.json"
    if not artifact.is_file() or not manifest.is_file():
        return Unavailable("An approved vehicle-damage ONNX bundle is required.")
    if importlib.util.find_spec("onnxruntime") is None:
        return Unavailable("The ONNX runtime is required for this damage model.", "error")
    return OnnxDamage(artifact, DetectorManifest.model_validate_json(manifest.read_bytes()))
