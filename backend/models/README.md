# Local weights

The camera worker checks the SHA-256 digest of each checkpoint against its allowlist before loading. The files are bundled to avoid runtime downloads.

* [Ultralytics YOLOv8n, release v8.3.0](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt) supplies people boxes. See [Ultralytics licensing](https://www.ultralytics.com/license).
* [Tanishjain9 YOLOv8n PPE, revision a2c1a976](https://huggingface.co/Tanishjain9/yolov8n-ppe-detection-6classes/tree/a2c1a97646ade96e48adda74781dd455d0456c40) supplies helmet and vest detections from best.pt. Model card declares MIT.

PPE absence is inferred from object locations. Treat these as demo observations requiring human review. Evaluate local conditions and distribution rights before commercial use.
