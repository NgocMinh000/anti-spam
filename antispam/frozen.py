"""Offline inference workers, each using the separate CPU-only transformer env."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / "artifacts/pretrained/env/bin/python"
BRANCHES = {"pho_margin": "pho", "xlm_margin": "sms"}


class Experts:
    def __init__(self, names):
        self.keys = tuple(names)
        if not self.keys or any(k not in BRANCHES for k in self.keys):
            raise ValueError("Nhánh transformer không hợp lệ.")
        self.processes = {}
        self.info = {}

    def __enter__(self):
        env = dict(os.environ, HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                   CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", PYTHONUTF8="1")
        try:
            for key in self.keys:
                self.processes[key] = subprocess.Popen(
                    [str(PYTHON), str(ROOT / "pretrained/worker.py"), BRANCHES[key]],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                    encoding="utf8", env=env)
            for k, p in self.processes.items():
                self.info[k] = self.receive(p)
                self.info[k].update(unique_scored=0, wall_scoring_seconds=0.)
        except BaseException:
            self.__exit__(None,None,None)
            raise
        return self

    @staticmethod
    def receive(p):
        line = p.stdout.readline()
        if not line:
            raise RuntimeError("Worker dừng bất thường. Kiểm tra môi trường và trọng số cục bộ.")
        return json.loads(line)

    def __exit__(self, *exc):
        for p in self.processes.values():
            if exc and exc[0] and p.poll() is None:
                p.terminate()
            p.stdin.close()
            p.stdout.close()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()

    def _column(self, key, unique):
        process = self.processes[key]
        values = []
        for pos in range(0, len(unique), 64):
            chunk = unique[pos:pos+64]
            process.stdin.write(json.dumps(chunk,ensure_ascii=False)+"\n")
            process.stdin.flush()
            part, dt = self.receive(process)
            if len(part)!=len(chunk) or not np.isfinite(part).all():
                raise ValueError("Điểm transformer không hợp lệ.")
            values.extend(part)
            self.info[key]["unique_scored"] += len(part)
            self.info[key]["wall_scoring_seconds"] += dt
        return values

    def transform(self, texts):
        # Exact string memoization is local to one request, no data fitting.
        unique = list(dict.fromkeys(texts))
        idx = {s:i for i,s in enumerate(unique)}
        with ThreadPoolExecutor(max_workers=len(self.keys)) as pool:
            futures = [pool.submit(self._column, k, unique) for k in self.keys]
            raw = np.asarray([f.result() for f in futures], dtype=np.float32).T
        return raw[[idx[s] for s in texts]]
