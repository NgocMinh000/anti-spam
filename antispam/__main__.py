"""CLI: train on labeled CSV, score new reports with sender profiles and alerts."""
import argparse
import json
from pathlib import Path
import sys

import joblib

from .data import load_csv, parse_row
from .model import Session
from .neural import BACKENDS, backend, parse_options
from .training import train


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def train_cli(args):
    if args.out.exists() and any(args.out.iterdir()):
        raise ValueError("Thư mục kết quả đã có dữ liệu. Chọn --out khác.")
    rows = load_csv(args.csv, labels=args.labels)
    fit = backend(args.text, **parse_options(args.text_option))
    model, report = train(rows, kind=args.kind, max_fpr=args.max_fpr, ablate=args.ablate, text_backend=fit)
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.out / "model.joblib", compress=2)
    (args.out / "metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    test = report["models"]["stack"]["test"]
    print(dump({"kind": model.kind, "text": args.text, "out": str(args.out), "split": report["split_counts"],
                "seconds": report["elapsed_seconds"],
                "spam_test": {k: test[k] for k in ("recall", "precision", "fpr", "average_precision")},
                "groups_test": {k: report["groups"]["test"].get(k) for k in ("accuracy", "macro_f1")}}))


def predict_cli(args):
    # Only load a model from a trusted local training run.
    model = joblib.load(args.model)
    if model.kind.startswith("synthetic"):
        print("Mô hình học trên dữ liệu mô phỏng, không dùng xử lý tin thật.", file=sys.stderr)
    history = load_csv(args.history, labeled=False) if args.history else ()
    session = Session(model, history)
    if args.stream:
        for n, line in enumerate(sys.stdin, 1):
            try:
                row = parse_row(json.loads(line), labeled=False)
                print(dump({"line": n, **session.score([row], args.explain)[0]}), flush=True)
            except (ValueError, TypeError):
                print(dump({"line": n, "error": "Kiểm tra định dạng và thứ tự thời gian."}), flush=True)
        return
    rows = ([parse_row(json.loads(args.json), labeled=False)] if args.json
            else load_csv(args.csv, labeled=False))
    for result in session.score(rows, explain=args.explain):
        print(dump(result))


def main():
    parser = argparse.ArgumentParser(description="Lọc tin rác, hồ sơ người gửi và 9 nhóm vi phạm trên CPU.")
    commands = parser.add_subparsers(required=True, dest="cmd")
    p = commands.add_parser("train")
    p.add_argument("--csv", type=Path, required=True, help="CSV tin báo, có hoặc không kèm cột nhãn")
    p.add_argument("--labels", type=Path, help="CSV nhãn cùng thứ tự: is_spam, category, ...")
    p.add_argument("--out", type=Path, required=True, help="Thư mục mới hoặc trống")
    p.add_argument("--max-fpr", type=float, default=.01, help="Trần báo nhầm trên tập chọn ngưỡng")
    p.add_argument("--kind", default="user_csv", help="Nhãn mô hình, vd synthetic_v9")
    p.add_argument("--ablate", action="store_true", help="Thử bỏ từng nhóm tín hiệu")
    p.add_argument("--text", choices=sorted(BACKENDS), default="tfidf",
                   help="Bộ mã hóa văn bản: tfidf (CPU), setfit hoặc phobert (cần nhóm neural, nên có GPU)")
    p.add_argument("--text-option", action="append", metavar="KHÓA=GIÁ_TRỊ",
                   help="Tùy chọn cho setfit/phobert, vd epochs=2, train_layers=2, body=...")
    p.set_defaults(handler=train_cli)
    p = commands.add_parser("predict")
    p.add_argument("--model", type=Path, required=True, help="Chỉ nạp model.joblib tin cậy")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv", type=Path)
    source.add_argument("--json", help="Một bản tin JSON với các trường như CSV")
    source.add_argument("--stream", action="store_true", help="Đọc từng dòng JSON theo thời gian từ stdin")
    p.add_argument("--history", type=Path, help="CSV lịch sử, được chấm lại để có hồ sơ người gửi")
    p.add_argument("--explain", action="store_true", help="In đóng góp của 4 đặc trưng chính")
    p.set_defaults(handler=predict_cli)
    args = parser.parse_args()
    try:
        args.handler(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
