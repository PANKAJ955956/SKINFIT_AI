"""Exercise native dependencies directly to diagnose CI image failures."""

import sys
from matplotlib.cbook import get_sample_data
from app.ai.vision.registry import load
from app.ai.skin.analyzer import skin_analyzer

if __name__ == "__main__":
    for kind in ("face", "pose"):
        print(kind, load(kind)[1], flush=True)
    with get_sample_data("grace_hopper.jpg") as image:
        report = skin_analyzer.analyze_skin(image.read(), "fixture")
    if not report["annotated_image_url"]:
        raise RuntimeError("Missing report annotation")
    assert "sounddevice" not in sys.modules, "Vision should not initialize audio"
    print("Portrait fixture passed")
