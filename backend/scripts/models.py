"""Retrieve versioned Google MediaPipe task bundles after review of terms."""

from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
import sys

assets = {
    "face": (
        "face_landmarker/face_landmarker/float16/1/face_landmarker.task",
        "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff",
    ),
    "pose": (
        "pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
        "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a",
    ),
}
if __name__ == "__main__":
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "../models")
    dest.mkdir(parents=True, exist_ok=True)
    for key, (path, digest) in assets.items():
        target = dest / (key + ".task")
        if target.exists():
            data = target.read_bytes()
        else:
            with urlopen(
                "https://storage.googleapis.com/mediapipe-models/" + path, timeout=45
            ) as response:
                data = response.read(10000000)
        if sha256(data).hexdigest() != digest:
            raise SystemExit(f"Unexpected checksum for {key}. No overwrite.")
        if not target.exists():
            with target.open("xb") as f:
                f.write(data)
        print(key, digest)
