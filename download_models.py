"""Fetch the two pinned RapidOCR recognition models before first launch."""
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
URL = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5/rec/"
MODELS = {
    "en": "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8",
    "eslav": "08705d6721849b1347d26187f15a5e362c431963a2a62bfff4feac578c489aab",
}


def install(name, expected):
    target = BASE / f"{name}.onnx"
    if target.is_file() and sha256(target.read_bytes()).hexdigest() == expected:
        print(f"Verified {target.name}")
        return
    print(f"Downloading {target.name}...")
    url = f"{URL}{name}_PP-OCRv5_rec_mobile.onnx"
    with urlopen(url, timeout=60) as response:
        data = response.read(16 * 1024 * 1024)
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {target.name}")
    with NamedTemporaryFile(dir=BASE, suffix=".part", delete=False) as tmp:
        temp_path = Path(tmp.name)
        tmp.write(data)
    try:
        temp_path.replace(target)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"Installed {target.name}")


if __name__ == "__main__":
    for model, digest in MODELS.items():
        install(model, digest)
