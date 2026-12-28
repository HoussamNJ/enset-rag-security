"""Fetch only the tokenizer and ONNX weights of the pinned MiniLM release."""

import hashlib
from pathlib import Path

import requests

REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
TARGET = Path(__file__).resolve().parents[1] / "models" / "minilm"
EXPECTED = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
}


def download():
    TARGET.mkdir(parents=True, exist_ok=True)
    for remote in ["tokenizer.json", "onnx/model.onnx"]:
        dest = TARGET / Path(remote).name
        tmp = dest.with_suffix(".part")
        url = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REVISION}/{remote}"
        with requests.get(url, stream=True, timeout=(10, 120)) as r:
            r.raise_for_status()
            with tmp.open("wb") as output:
                for chunk in r.iter_content(1024 * 1024):
                    output.write(chunk)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != EXPECTED[dest.name]:
            raise ValueError(f"Empreinte incorrecte pour {dest.name}")
        print(dest.name, "OK", flush=True)
        tmp.replace(dest)


if __name__ == "__main__":
    download()
