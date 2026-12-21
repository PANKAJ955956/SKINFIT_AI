import sys
from threading import Lock
from functools import lru_cache
from pathlib import Path
import hashlib
import cv2
import numpy as np
from app.core.config import settings


_import_lock = Lock()


def vision_runtime():
    """Import only the vision runtime on hosts without an audio session.

    MediaPipe eagerly imports audio_record, which treats an absent sounddevice
    module as optional but fails on a disconnected PulseAudio server.
    """
    with _import_lock:
        if "mediapipe" in sys.modules or "sounddevice" in sys.modules:
            import mediapipe

            return mediapipe
        sys.modules["sounddevice"] = None
        try:
            import mediapipe

            return mediapipe
        finally:
            if sys.modules.get("sounddevice") is None:
                sys.modules.pop("sounddevice", None)


@lru_cache(maxsize=4)
def load(kind):
    path = (
        Path(settings.MODEL_DIR)
        / {"face": "face.task", "pose": "pose.task", "onnx": "model.onnx"}[kind]
    )
    if not path.is_file():
        raise RuntimeError(f"{kind} model unavailable")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if kind == "onnx":
        import onnxruntime as ort

        return ort.InferenceSession(
            str(path), providers=["CPUExecutionProvider"]
        ), digest
    mp = vision_runtime()

    vision = mp.tasks.vision
    base = mp.tasks.BaseOptions(
        model_asset_path=str(path.resolve()), delegate=mp.tasks.BaseOptions.Delegate.CPU
    )
    if kind == "face":
        model = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(base_options=base, num_faces=2)
        )
    else:
        model = vision.PoseLandmarker.create_from_options(
            vision.PoseLandmarkerOptions(base_options=base, num_poses=2)
        )
    return model, digest


def landmarks(kind, image):
    model, _ = load(kind)
    mp = vision_runtime()

    result = model.detect(
        mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=cv2.cvtColor(image, cv2.COLOR_BGR2RGB),
        )
    )
    groups = getattr(result, kind + "_landmarks")
    if len(groups) != 1:
        raise ValueError("Frame exactly one person in even light.")
    h, w = image.shape[:2]
    return np.array(
        [
            (p.x * w, p.y * h, p.visibility if p.visibility is not None else 1)
            for p in groups[0]
        ]
    )


def infer_onnx(inputs):
    session, digest = load("onnx")
    if set(inputs) != {x.name for x in session.get_inputs()}:
        raise ValueError("Input names must match the ONNX model")
    return {
        "version": digest,
        "outputs": dict(
            zip([x.name for x in session.get_outputs()], session.run(None, inputs))
        ),
    }


def health():
    result = {}
    for kind in ("face", "pose", "onnx"):
        try:
            result[kind] = load(kind)[1]
        except Exception:
            result[kind] = "unavailable"
    return result
