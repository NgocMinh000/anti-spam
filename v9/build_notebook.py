"""Build AntiSpam_V9_P4_T4.ipynb: TF-IDF vs SetFit vs PhoBERT on the full V9 stream, Colab T4.

    python -m v9.build_notebook

The repository is private, so the notebook carries the antispam/ and v9/ sources inside it.
Rebuild after changing either package.
"""
import base64
import json
from pathlib import Path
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
        compile(("\n" + body).replace("\n!", "\n#").replace("\n%", "\n#"), "cell", "exec")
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
    # V9 · P4 — SetFit và PhoBERT thay TF-IDF cho phần văn bản
    So sánh ba bộ mã hóa văn bản trên **cùng** luồng V9 (≈120k tin mô phỏng, 9 nhóm, hành vi người gửi):

    | | Bộ mã hóa | Học thế nào |
    |---|---|---|
    | A | TF-IDF ký tự + từ, hồi quy logistic | như bản CPU hiện tại |
    | B | SetFit, thân `bkai-foundation-models/vietnamese-bi-encoder` | học tương phản trên mẫu ít, rồi đầu logistic trên embedding mọi tin |
    | C | PhoBERT-base-v2 tinh chỉnh đa nhiệm | 1 logit spam + 9 logit nhóm, BCE có mặt nạ |

    Mọi thứ còn lại giữ nguyên: 4 lần khớp văn bản ngoài mẫu theo thời gian, LightGBM trên 41 đặc trưng, hiệu chỉnh
    sigmoid, ngưỡng FPR ≤ 1% trên tập chọn ngưỡng, kiểm thử trên 10% cuối, phát lại toàn luồng như khi triển khai.

    **Cần:** Runtime → Change runtime type → **T4 GPU**. Thời gian ước tính 60–90 phút cho cả ba.

    **PhoBERT gốc của VinAI bị khóa (gated):** vào https://huggingface.co/vinai/phobert-base-v2, bấm chấp nhận
    điều khoản, tạo token đọc rồi lưu vào Colab Secrets tên `HF_TOKEN`. Nếu không có, notebook tự dùng
    `bkai-foundation-models/vietnamese-bi-encoder` (cũng là PhoBERT-base-v2, đã tinh chỉnh, mở công khai) và ghi rõ
    trong kết quả.

    Dữ liệu là mô phỏng: con số kiểm tra cơ chế, không phải độ chính xác trên tin thật.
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
    md("## 1 · Mã nguồn antispam/ và v9/ (nhúng sẵn, nhánh multi-labels)")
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
    print(len(FILES), "tệp →", WORK)
    """, fill=packed(files), cellView="form")
    md("## 2 · Chọn checkpoint PhoBERT")
    code("""
    PHOBERT = "vinai/phobert-base-v2"
    OPEN = "bkai-foundation-models/vietnamese-bi-encoder"
    try:
        from google.colab import userdata
        os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")
    except Exception as exc:
        print("Không đọc được HF_TOKEN:", type(exc).__name__)
    from huggingface_hub import auth_check
    try:
        auth_check(PHOBERT)
    except Exception as exc:
        print(f"Không truy cập được {PHOBERT} ({type(exc).__name__}); dùng {OPEN}.")
        PHOBERT = OPEN
    print("PhoBERT dùng:", PHOBERT)
    """)
    md("## 3 · Sinh dữ liệu V9 (120k tin, 90 ngày, seed cố định)")
    code("""
    !python -m v9.data.prepare
    print(json.dumps(json.loads(Path("artifacts/v9/dataset.json").read_text()), ensure_ascii=False)[:600])
    """)
    md("""
    ## 4 · Ba lần chạy
    Mỗi lần ghi `artifacts/v9/<tên>/{model.joblib, metrics.json, evaluation.json}`. Có thể giảm thời gian PhoBERT bằng
    `max_rows=40000` (chỉ học trên 40k tin gần nhất trước mỗi mốc) hoặc `epochs=1`.
    """)
    code("""
    !python -m v9.evaluate --out artifacts/v9/tfidf > artifacts/v9/tfidf.log 2>&1; tail -n 3 artifacts/v9/tfidf.log
    """)
    code("""
    SETFIT = ["body=" + OPEN, "samples_per_label=64", "num_iterations=20", "epochs=1", "batch_size=32",
              "max_length=96"]
    opts = " ".join("--text-option " + o for o in SETFIT)
    !python -m v9.evaluate --out artifacts/v9/setfit --text setfit $opts 2>&1 | grep -v "it/s]" | tail -n 25
    """)
    code("""
    PHO = ["model_name=" + PHOBERT, "epochs=2", "batch_size=32", "max_length=96", "learning_rate=3e-5"]
    opts = " ".join("--text-option " + o for o in PHO)
    !python -m v9.evaluate --out artifacts/v9/phobert --text phobert $opts 2>&1 | grep -v "it/s]" | tail -n 25
    """)
    md("## 5 · So sánh trên tập kiểm thử (10% cuối theo thời gian)")
    code("""
    rows = []
    for name in ("tfidf", "setfit", "phobert"):
        d = Path("artifacts/v9") / name
        if not (d / "metrics.json").exists():
            print("thiếu", name); continue
        m = json.loads((d / "metrics.json").read_text())
        e = json.loads((d / "evaluation.json").read_text())
        t, s, g = m["models"]["text_only"]["test"], m["models"]["stack"]["test"], m["groups"]["test"]
        rows.append(dict(
            backend=name, fit_minutes=round(sum(f["seconds"] for f in m["folds"]) / 60, 1),
            text_recall=t["recall"], text_fpr=t["fpr"], text_ap=t["average_precision"],
            stack_recall=s["recall"], stack_precision=s["precision"], stack_fpr=s["fpr"],
            stack_ap=s["average_precision"], group_acc=g["accuracy"], group_macro_f1=g["macro_f1"],
            group_top2=g["top2_accuracy"], latency_ms=e["latency_ms_per_report"],
            flood_recall=e["recall_by_spam_type"].get("FLOOD", {}).get("recall"),
            model=m["text_backend"]["info"].get("model") or m["text_backend"]["info"].get("body")))
    import pandas as pd
    table = pd.DataFrame(rows).set_index("backend")
    Path("artifacts/v9/p4_comparison.json").write_text(table.to_json(orient="index", indent=1, force_ascii=False))
    table.T
    """)
    md("""
    ## 6 · Tải kết quả
    Mặc định chỉ tải JSON và log (nhỏ). Đặt `WITH_MODELS = True` để kèm `model.joblib` (≈0,5 GB mỗi mô hình
    neural; trọng số nằm trong pickle nên nạp lại được khi không có mạng). Chỉ nạp mô hình từ nguồn tin cậy.
    """)
    code("""
    WITH_MODELS = False
    import zipfile
    out = Path("/content/antispam_v9_p4_results.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(Path("artifacts/v9").rglob("*")):
            if p.suffix in (".json", ".log") or (WITH_MODELS and p.suffix == ".joblib"):
                z.write(p, p.relative_to("artifacts"))
    print(out, round(out.stat().st_size / 1e6, 1), "MB")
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
