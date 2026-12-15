"""Build AntiSpam_V9_P4_T4.ipynb: the GPU part of P4 (SetFit study and full runs), Colab T4.

    python -m v9.build_notebook

The repository is private, so the notebook carries the antispam/ and v9/ sources inside it.
Rebuild after changing either package.
"""
import base64
import json
from pathlib import Path
import re
import textwrap
import zlib

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "AntiSpam_V9_P4_T4.ipynb"
SOURCES = sorted([*ROOT.glob("antispam/*.py"), *ROOT.glob("v9/*.py"), *ROOT.glob("v9/data/*.py")])


def packed(obj):
    blob = base64.b64encode(zlib.compress(json.dumps(obj, ensure_ascii=False).encode(), 9)).decode()
    return "json.loads(zlib.decompress(base64.b64decode(\n" + "\n".join(
        repr(part) for part in textwrap.wrap(blob, 112)) + "\n)).decode())"


cells = []


def add(kind, body, fill=None, **meta):
    body = textwrap.dedent(body).strip() + "\n"
    if fill is not None:
        body = body.replace("__FILL__", fill)
    if kind == "code":
        # IPython shell lines (!cmd, %magic) become no-ops for the syntax check.
        compile(re.sub(r"(?m)^(\s*)[!%].*$", r"\1pass", body), "cell", "exec")
    cells.append(dict(cell_type=kind, metadata=dict(id="v9p4%03d" % len(cells), **meta),
                      source=body.splitlines(True),
                      **(dict(execution_count=None, outputs=[]) if kind == "code" else {})))


def md(body):
    add("markdown", body)


def code(body, fill=None, **meta):
    add("code", body, fill, **meta)


def build():
    files = {str(p.relative_to(ROOT)): p.read_text(encoding="utf-8") for p in SOURCES
             if p.name != "build_notebook.py"}
    md("""
    # V9 · P4 — SetFit cho phần văn bản (Colab T4)
    Notebook này làm phần cần GPU của P4: **học tương phản SetFit** với ngân sách lớn, trên cùng luồng V9.

    | Bước | Chạy gì | Ở đâu ghi |
    |---|---|---|
    | 1 | Nghiên cứu văn bản thuần trên 20k tin: TF-IDF, thân đóng băng, SetFit tinh chỉnh (MiniLM và PhoBERT-v2 bkai), đơn và lai với TF-IDF; phần B giấu 1/3 cách diễn đạt | `artifacts/v9-mid/study/study.json` |
    | 2 | Toàn hệ thống trên 120k tin: TF-IDF, lai bkai đóng băng, lai bkai có học tương phản | `artifacts/v9/<tên>/` |
    | 3 | (tắt sẵn) PhoBERT tinh chỉnh đa nhiệm | `artifacts/v9/phobert/` |

    Mọi thứ khác giữ nguyên: 4 lần khớp văn bản ngoài mẫu theo thời gian, LightGBM 41 đặc trưng, hiệu chỉnh, ngưỡng
    FPR ≤ 1%, kiểm thử trên 10% cuối, phát lại toàn luồng.

    **Cần:** Runtime → Change runtime type → **T4 GPU**, rồi Runtime → Run all. Khoảng 1,5–2 giờ. Xong, ô cuối tải về
    `antispam_v9_p4_results.zip` (chỉ JSON và log, vài trăm KB): gửi tệp đó lại cho Claude để phân tích.

    Dữ liệu là mô phỏng: con số dùng để so các bộ mã hóa với nhau, không phải độ chính xác trên tin thật.
    """)
    code("""
    !nvidia-smi --query-gpu=name,memory.total --format=csv
    !pip -q install setfit==1.2.0 pyvi==0.1.1 lightgbm
    import torch, transformers, sentence_transformers, setfit
    print("torch", torch.__version__, "cuda", torch.cuda.is_available(),
          "| transformers", transformers.__version__, "| sentence-transformers", sentence_transformers.__version__,
          "| setfit", setfit.__version__)
    assert torch.cuda.is_available(), "Chọn runtime T4 GPU trước khi chạy."
    """)
    md("## 0 · Mã nguồn antispam/ và v9/ (nhúng sẵn, nhánh multi-labels)")
    code("""
    import base64, json, os, sys, zlib
    from pathlib import Path
    WORK = Path("/content/antispam-v9")
    FILES = __FILL__
    for name, body in FILES.items():
        path = WORK / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    os.chdir(WORK)
    sys.path.insert(0, str(WORK))
    os.environ["TQDM_DISABLE"] = "1"
    os.environ["PYTHONWARNINGS"] = "ignore"
    OPEN = "bkai-foundation-models/vietnamese-bi-encoder"
    print(len(FILES), "tệp →", WORK)
    """, fill=packed(files), cellView="form")
    md("""
    ## 1 · Nghiên cứu văn bản thuần (20k tin)
    Phần A: học trên 70% đầu, chọn C trên 70–80%, đo trên 20% cuối. Phần B: mỗi nhóm giấu một trên ba cách mô tả hành vi
    khỏi tập học, rồi đo trên các tin viết bằng cách đó. `--budget gpu`: 64 tin mỗi đích, 20 vòng ghép cặp.
    """)
    code("""
    !python -m v9.data.prepare --n 20000 --days 60 --out artifacts/v9-mid
    !python -m v9.setfit_study --data artifacts/v9-mid --budget gpu 2>&1 | grep -E '"name"|Traceback|Error' | tail -n 60
    """)
    code("""
    study = json.loads(Path("artifacts/v9-mid/study/study.json").read_text())
    for r in study["a"]["results"]:
        if r["name"] == "tfidf" or r.get("chosen_c"):
            s, g = r["spam"], r["groups"]
            print(f'{r["name"]:30s} AP {s["ap"]:.4f}  nhóm {g["accuracy"]:.4f}  không dấu {g["accuracy_accentless"]}')
    print()
    for r in study["b"]["results"]:
        print(f'{r["name"]:30s} đã gặp {r["seen"]["accuracy"]:.4f}  chưa gặp {r["unseen"]["accuracy"]:.4f}')
    """)
    md("## 2 · Toàn hệ thống trên 120k tin")
    code("""
    !python -m v9.data.prepare
    !python -m v9.evaluate --out artifacts/v9/tfidf > artifacts/v9/tfidf.log 2>&1; tail -n 3 artifacts/v9/tfidf.log
    """)
    code("""
    HYB = ["body=" + OPEN, "hybrid=true", "head_c=1"]
    opts = " ".join("--text-option " + o for o in HYB + ["num_iterations=0"])
    !python -m v9.evaluate --out artifacts/v9/setfit-frozen --text setfit $opts > artifacts/v9/setfit-frozen.log 2>&1; tail -n 3 artifacts/v9/setfit-frozen.log
    """)
    code("""
    opts = " ".join("--text-option " + o for o in HYB + ["num_iterations=20", "samples_per_label=64", "batch_size=32"])
    !python -m v9.evaluate --out artifacts/v9/setfit-tuned --text setfit $opts > artifacts/v9/setfit-tuned.log 2>&1; tail -n 3 artifacts/v9/setfit-tuned.log
    """)
    md("""
    ## 3 · (Tùy chọn) PhoBERT tinh chỉnh
    Tắt sẵn. Đặt `RUN_PHOBERT = True` để chạy. Checkpoint `vinai/phobert-base-v2` cần chấp nhận điều khoản trên Hugging Face
    và Colab Secret `HF_TOKEN`; không có thì dùng bản mở bkai.
    """)
    code("""
    RUN_PHOBERT = False
    if RUN_PHOBERT:
        PHOBERT = "vinai/phobert-base-v2"
        try:
            from google.colab import userdata
            os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")
            from huggingface_hub import auth_check
            auth_check(PHOBERT)
        except Exception as exc:
            print(f"Không dùng được {PHOBERT} ({type(exc).__name__}); dùng {OPEN}.")
            PHOBERT = OPEN
        opts = " ".join("--text-option " + o for o in ["model_name=" + PHOBERT, "epochs=2", "max_length=96"])
        !python -m v9.evaluate --out artifacts/v9/phobert --text phobert $opts > artifacts/v9/phobert.log 2>&1; tail -n 3 artifacts/v9/phobert.log
    """)
    md("## 4 · So sánh trên tập kiểm thử (10% cuối theo thời gian)")
    code("""
    rows = []
    for name in ("tfidf", "setfit-frozen", "setfit-tuned", "phobert"):
        d = Path("artifacts/v9") / name
        if not (d / "metrics.json").exists():
            continue
        m = json.loads((d / "metrics.json").read_text())
        e = json.loads((d / "evaluation.json").read_text())
        t, s, g = m["models"]["text_only"]["test"], m["models"]["stack"]["test"], m["groups"]["test"]
        rows.append(dict(
            backend=name, fit_minutes=round(sum(f["seconds"] for f in m["folds"]) / 60, 1),
            text_recall=t["recall"], text_fpr=t["fpr"], text_ap=t["average_precision"],
            stack_tp=s["tp"], stack_fp=s["fp"], stack_fn=s["fn"], stack_ap=s["average_precision"],
            group_acc=g["accuracy"], group_macro_f1=g["macro_f1"], group_top2=g["top2_accuracy"],
            flood_recall=e["recall_by_spam_type"].get("FLOOD", {}).get("recall")))
    import pandas as pd
    table = pd.DataFrame(rows).set_index("backend")
    Path("artifacts/v9/p4_comparison.json").write_text(table.to_json(orient="index", indent=1, force_ascii=False))
    table.T
    """)
    md("""
    ## 5 · Tải kết quả
    Chỉ JSON và log. Đặt `WITH_MODELS = True` nếu cần cả `model.joblib` (≈0,5 GB mỗi mô hình SetFit; chỉ nạp từ nguồn tin cậy).
    """)
    code("""
    WITH_MODELS = False
    import zipfile
    out = Path("/content/antispam_v9_p4_results.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(Path("artifacts").rglob("*")):
            if p.suffix in (".json", ".log") or (WITH_MODELS and p.suffix == ".joblib"):
                z.write(p, p.relative_to("artifacts"))
    print(out, round(out.stat().st_size / 1e6, 2), "MB")
    from google.colab import files
    files.download(str(out))
    """)
    notebook = dict(nbformat=4, nbformat_minor=0, cells=cells, metadata=dict(
        kernelspec=dict(name="python3", display_name="Python 3"), accelerator="GPU",
        colab=dict(gpuType="T4", provenance=[])))
    DEST.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(DEST, DEST.stat().st_size, "bytes,", len(cells), "cells,", len(files), "source files")


if __name__ == "__main__":
    build()
