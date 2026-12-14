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
run_id = datetime.now(timezone.utc).strftime("AntiSpam_T4_%Y%m%d_%H%M%S")
OUT = Path("/content")/run_id
OUT.mkdir(exist_ok=False)
print(run_id, "CUDA", torch.version.cuda, "LightGBM",lgb.__version__)
