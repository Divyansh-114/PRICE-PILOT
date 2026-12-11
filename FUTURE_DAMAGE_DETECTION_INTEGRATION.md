# Deferred vehicle damage detection

Vehicle damage detection is outside the current release. The public application omits the upload screen, the assistant has no image tool, and /api/v1/models/status reports the provider as deferred. Existing integrations still receive a service-unavailable response from POST /api/v1/damage/detect.

- The future upload adapter lives in `backend/app/future_damage.py`. The detection interface and response schemas are in `backend/app/providers.py` and `backend/app/schemas.py`.
- The CPU export adapter is `backend/app/onnx_damage.py`. The original notebook and its lab helpers remain under `notebooks/`, and the technical notes remain in `reports/DAMAGE_DETECTION_REPORT.md`.
- On a local or private development deployment, install Pillow, python-multipart and CPU onnxruntime. Set `PILOT_DAMAGE_ADAPTER=backend.app.onnx_damage:create` using the repository-root entry point. The public configuration leaves this provider deferred. The Vercel function excludes the detector files and uploads.
- Provide an authorized dataset with boxes, surface labels, a stable vehicle group, and intact vehicles. Split by vehicle before any augmentation. Record source and image rights, inclusion rules, split hashes, and intact-car false-positive rates. Train only in hosted Colab.
- For a YOLO-style export, letterbox one RGB float32 NCHW input to the declared square size. Export post-NMS rows `x1,y1,x2,y2,confidence,class_id` in normalized letterbox coordinates, shape `[N,6]` or `[1,N,6]`. Check label ordering and a known detection after mapping back to the original photo.
- Put signed-off `model.onnx` and `manifest.json` in `ml_models/damage/`. Record the version, SHA-256, labels, square input size and confidence threshold. Measure per-class precision/recall, mAP, false alarms on intact vehicles, CPU latency, memory, and license compliance before proposing a future deployment.
- Check existing upload byte, MIME, dimensions, count and EXIF controls. Verify same-origin writes, fixture parity, storage policy and host request limits before exposing upload routes again.

[Model integration guide](docs/ML_INTEGRATION_GUIDE.md) · [Existing Colab notebook](notebooks/damage_detection_training.ipynb) · [ONNX Runtime documentation](https://onnxruntime.ai/docs/) · [Ultralytics export options](https://docs.ultralytics.com/modes/export/)
