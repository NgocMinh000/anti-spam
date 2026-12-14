from google.colab import files
import torch
if not torch.cuda.is_available() or "T4" not in torch.cuda.get_device_name(0):
    raise RuntimeError("Chọn T4 GPU trong Runtime rồi chạy lại từ đầu. Không dùng CPU thay thế.")
print("COLAB GPU:", torch.cuda.get_device_name(0), torch.__version__, flush=True)
import base64, copy, csv, gc, hashlib, io, json, os, random, sys, time, zipfile, zlib
from datetime import datetime, timezone
from pathlib import Path
from itertools import groupby
from bisect import bisect_left
import requests, joblib, sklearn
import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from safetensors.torch import load_file, save_file
import torch.nn.functional as F
SEED = 913
torch.manual_seed(SEED)
np.random.seed(SEED)
run_id = datetime.now(timezone.utc).strftime("AntiSpam_V7_T4_%Y%m%d_%H%M%S")
OUT = Path("/content")/run_id
OUT.mkdir(exist_ok=False)
print(run_id, "CUDA", torch.version.cuda, "LightGBM",lgb.__version__)

REFS={'sms': ['bangta/Scam-detection', 'd1cffe625ecdfdcaf208cd2b6ee8fe769a16fd0c', '0a9bdf90a5b434f1c8dace55f4578862bdc6aff46adb4a2926e448cb81d6d8e3']}
EXPECTED='bec9bc09f62b67d68bf9f503b6eb384460f2cb37934c403f778ae7fb05b57186'
AUDIT='5067abd8e893a597997524be967c4fe0f0ff8c9d036d413ada599740b8284b45'
TOKEN_SHA='b7c3dd928f1e48cb67c2af5f9f7754e20704ed2ea20e7cb0b30ada3a4140532b'
