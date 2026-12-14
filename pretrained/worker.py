"""One frozen transformer process, offline. JSON over pipes, no source rows on disk."""
import json
import os
import sys
from time import perf_counter

from probe import load, sms_text, torch, MODELS


@torch.inference_mode()
def main(key):
    tok, net = load(key)
    print(json.dumps(dict(repo=MODELS[key][0], revision=MODELS[key][1],
                          threads=torch.get_num_threads(), nice=os.nice(0),
                          allowed_cpus=sorted(os.sched_getaffinity(0)), pid=os.getpid())),
          flush=True)
    for line in sys.stdin:
        texts = json.loads(line)
        scores = []
        started = perf_counter()
        for text in texts:
            x = tok(sms_text(text) if key == 'sms' else text, return_tensors="pt",
                    max_length=128 if key == "sms" else 256, truncation=True)
            raw = net(**x)
            logits = raw.logits if key == "sms" else raw
            scores.append(float(logits[0, 1] - logits[0, 0]))
        print(json.dumps([scores, perf_counter()-started], allow_nan=False), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
