"""Compare frozen heads on a fixed, hand-written diagnostic set. Local only."""
import csv
import gc
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from transformers import (RobertaConfig, RobertaModel, PhobertTokenizer,
                          XLMRobertaConfig, XLMRobertaForSequenceClassification,
                          XLMRobertaTokenizerFast)
from fetch import BASE, MODELS

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
HERE = Path(__file__).resolve().parent
HYPOTHESES = [
    "Người viết đang báo một sự việc cần được xử lý hoặc yêu cầu giúp đỡ.",
    "Người viết đang quảng cáo, bán hàng hoặc mời chào người đọc.",
    "Đây chỉ là tin nhắn thử nghiệm hoặc văn bản vô nghĩa.",
]


class PhoSpam(torch.nn.Module):
    """ViSoLex TransformerForSpamDetection, dropout inactive for evaluation."""
    def __init__(self, config):
        super().__init__()
        self.encoder = RobertaModel(config)
        self.classifier = torch.nn.Linear(config.hidden_size, 2)

    def forward(self, **tokens):
        return self.classifier(self.encoder(**tokens).last_hidden_state[:, 0])


def load(key):
    folder = BASE / key
    with torch.device("meta"):
        if key == "pho":
            net = PhoSpam(RobertaConfig.from_json_file(str(folder / "config.json")))
        else:
            cfg = XLMRobertaConfig.from_json_file(str(folder / "config.json"))
            net = XLMRobertaForSequenceClassification(cfg)
    # Construct on CPU without initializing random weights. Nonpersistent
    # buffers must live on CPU too, including token_type_ids and position_ids.
    for module in net.modules():
        if hasattr(module, "position_ids") and module.position_ids.is_meta:
            module.position_ids = torch.arange(module.position_ids.numel()).unsqueeze(0)
        if hasattr(module, "token_type_ids") and module.token_type_ids.is_meta:
            module.token_type_ids = torch.zeros_like(module.token_type_ids, device="cpu")
    weights = load_file(folder / "model.safetensors")
    # Older Transformers exported this deterministic buffer with the NLI weights.
    if key == "nli" and "roberta.embeddings.position_ids" in weights:
        if not torch.equal(weights.pop("roberta.embeddings.position_ids"),
                           net.roberta.embeddings.position_ids):
            raise ValueError("Unexpected position IDs")
    net.load_state_dict(weights, strict=True, assign=True)
    net.float().eval()
    tk = PhobertTokenizer if key == "pho" else XLMRobertaTokenizerFast
    tok = tk.from_pretrained(str(folder), local_files_only=True)
    return tok, net


def sms_text(text):
    def url(m):
        return "[url] " + re.sub(r"[^\w]+", " ", m.group(1)).strip()
    return re.sub(r"https?://(\S+)", url, text.replace("_", " "), flags=re.I)


@torch.inference_mode()
def score(key, rows):
    tok, net = load(key)
    threshold = json.loads((BASE/key/"threshold.json").read_text())["threshold"] if key == "sms" else .5
    def infer(s):
        if key == "nli":
            inputs = tok([s] * len(HYPOTHESES), HYPOTHESES, truncation="only_first",
                         padding=True, max_length=256, return_tensors="pt")
            entail = net(**inputs).logits[:, 0]
            return float(torch.sigmoid(entail[1:].max() - entail[0]))
        if key == "sms":
            s = sms_text(s)
        x = tok(s, max_length=256 if key=="pho" else 128, truncation=True, return_tensors="pt")
        out = net(**x)
        logits = out if key == "pho" else out.logits
        return float(logits.softmax(-1)[0, 1])

    infer("Kiểm tra mô hình.")
    elapsed = []
    for r in rows:
        t = time.perf_counter_ns()
        p = infer(r["text"])
        elapsed.append((time.perf_counter_ns()-t)/1e6)
        r[key] = p
        r[key+"_flag"] = int(p >= threshold)
    groups = {}
    for group in sorted({r["group"] for r in rows}):
        subset = [r for r in rows if r["group"] == group]
        groups[group] = dict(n=len(subset), flagged=sum(r[key+"_flag"] for r in subset))
    return dict(repo=MODELS[key][0], revision=MODELS[key][1], threshold=threshold,
                tp=sum(r[key+"_flag"] for r in rows if r["label"]=="1"),
                fp=sum(r[key+"_flag"] for r in rows if r["label"]=="0"),
                p50_ms=round(float(np.percentile(elapsed,50)),2),
                p95_ms=round(float(np.percentile(elapsed,95)),2),groups=groups)


if __name__ == "__main__":
    with (HERE / "cases.tsv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    summary = dict(threads=torch.get_num_threads(), cpus=sorted(os.sched_getaffinity(0)),
                   nice=os.nice(0), dataset="handwritten_diagnostic_only")
    for key in MODELS:
        summary[key] = score(key, rows)
        print(key, summary[key], flush=True)
        gc.collect()
    with (HERE / "results.tsv").open("w", encoding="utf8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2,allow_nan=False)+"\n")
