"""Only download pinned public config, tokenizer and safetensors. No custom code."""
import hashlib
import json
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "artifacts" / "pretrained"
MODELS = {
    "nli": ("MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli", "0a71e92a985b6e1ad1828cf67ce9c459639c1dca",
            ["config.json","special_tokens_map.json","sentencepiece.bpe.model",
             "tokenizer_config.json","tokenizer.json","model.safetensors"]),
    "pho": ("visolex/phobert-v2-spam-binary", "c7f4e6ba424ed8ddd15876803cdbaff187f09e13",
            ["config.json", "bpe.codes", "vocab.txt", "special_tokens_map.json",
             "tokenizer_config.json", "added_tokens.json", "model.safetensors"]),
    "sms": ("bangta/Scam-detection", "d1cffe625ecdfdcaf208cd2b6ee8fe769a16fd0c",
            ["config.json", "threshold.json", "tokenizer_config.json", "tokenizer.json",
             "model.safetensors"]),
}


def fetch(key):
    name, revision, files = MODELS[key]
    root = BASE / key
    root.mkdir(exist_ok=True, parents=True)
    url = f"https://huggingface.co/api/models/{name}/revision/{revision}?blobs=true"
    with urllib.request.urlopen(url, timeout=30) as r:
        meta = json.load(r)
    if meta['sha'] != revision:
        raise ValueError("revision mismatch")
    info = {i["rfilename"]: i for i in meta["siblings"]}
    for file in files:
        path = root / file
        f = info[file]
        lfs = f.get("lfs")
        expected = lfs["sha256"] if lfs else f["blobId"]
        digest = hashlib.sha256() if lfs else hashlib.sha1(f"blob {f['size']}\0".encode())
        temp = path.with_suffix(path.suffix + ".part")
        if not path.exists():
            print(name, file, f['size'],flush=True)
            with urllib.request.urlopen(f"https://huggingface.co/{name}/resolve/{revision}/{file}",timeout=70) as response, temp.open("wb") as out:
                while block := response.read(1024*1024):
                    out.write(block)
        source = path if path.exists() else temp
        with source.open('rb') as fh:
            while block := fh.read(1024*1024):
                digest.update(block)
        if digest.hexdigest() != expected or source.stat().st_size != f["size"]:
            raise ValueError(f"invalid digest for {file}")
        if source == temp:
            temp.replace(path)
    print(name,"verified",flush=True)


if __name__ == "__main__":
    for key in MODELS:
        fetch(key)
