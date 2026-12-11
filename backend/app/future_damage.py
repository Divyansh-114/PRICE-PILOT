"""Deferred upload contract. Load only in a local detector integration."""
from io import BytesIO
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from . import schemas
from .providers import require

router = APIRouter()
MAX_IMAGE = 6 * 1024 * 1024
MAX_PIXELS = 22_000_000


def decode_image(contents: bytes, content_type: str):
    formats = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
    if content_type not in formats:
        raise HTTPException(415, "Upload JPEG, PNG or WebP photos.")
    if not 0 < len(contents) <= MAX_IMAGE:
        raise HTTPException(413, "Each photo must be no larger than 6 MiB.")
    try:
        with Image.open(BytesIO(contents), formats=[formats[content_type]]) as source:
            width, height = source.size
            if max(width, height) > 8000 or width * height > MAX_PIXELS:
                raise HTTPException(413, "Photos must be at most 8,000 pixels per edge and 22 megapixels.")
            if getattr(source, "is_animated", False):
                raise HTTPException(415, "Upload a still photo.")
            source.verify()
        with Image.open(BytesIO(contents), formats=[formats[content_type]]) as source:
            return ImageOps.exif_transpose(source).convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as error:
        raise HTTPException(422, "The uploaded file is not a supported, readable photo.") from error


def detect_one(model, raw, mime):
    with decode_image(raw, mime) as image:
        result = schemas.DamageResult.model_validate(model.detect(image))
        if (result.width, result.height) != image.size:
            raise ValueError("Damage provider returned dimensions that do not match the image")
        return result


@router.post("/damage/detect", response_model=list[schemas.DamageResult])
async def damage(request: Request, files: Annotated[list[UploadFile], File(min_length=1, max_length=4)]):
    from .api import rate

    rate(request, "damage", 8)
    model = require(request.app.state.damage)
    results = []
    for file in files:
        content = await file.read(MAX_IMAGE + 1)
        results.append(await run_in_threadpool(detect_one, model, content, file.content_type or ""))
    return results
