"""Install Apache-2.0 MiniLM encoder and matching tokenizer."""

from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
import sys

revision = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
base = (
    f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{revision}/"
)
files = {
    "minilm.onnx": (
        "onnx/model_quint8_avx2.onnx",
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    ),
    "tokenizer.json": (
        "tokenizer.json",
        "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    ),
}
if __name__ == "__main__":
    directory = Path(sys.argv[1] if len(sys.argv) > 1 else "../models")
    directory.mkdir(exist_ok=True, parents=True)
    for name, (src, digest) in files.items():
        target = directory / name
        if target.exists():
            data = target.read_bytes()
        else:
            with urlopen(base + src, timeout=90) as stream:
                data = stream.read(24000000)
        if sha256(data).hexdigest() != digest:
            raise SystemExit("Checksum mismatch for " + name)
        if not target.exists():
            with target.open("xb") as handle:
                handle.write(data)
        print(name, digest)
