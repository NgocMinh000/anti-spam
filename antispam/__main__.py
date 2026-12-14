"""CLI for training on labeled CSV and local scoring."""
import argparse
import json
from pathlib import Path
import sys

import joblib

from .data import load_csv, parse_row
from .training import train
from .model import Session


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def train_cli(args):
    if args.out.exists() and any(args.out.iterdir()):
        raise ValueError("Thư mục kết quả đã có dữ liệu. Chọn --out khác.")
    rows = load_csv(args.csv)
    model, report = train(rows, kind="user_csv", max_fpr=args.max_fpr, ablate=args.ablate)
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.out / "model.joblib", compress=2)
    (args.out / "metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(dump({"kind":model.kind, "out":str(args.out), "split":report["split_counts"],
                "seconds":report["elapsed_seconds"],"test":report["models"]["stack"]["test"]}))


def predict_cli(args):
    # Only load a model from a trusted local training run.
    model = joblib.load(args.model)
    if model.kind == "synthetic_demo":
        print("Mô hình mô phỏng, không dùng xử lý tin thật.", file=sys.stderr)
    history = load_csv(args.history, labeled=False) if args.history else ()
    if args.stream:
        session = Session(model, history)
        for n, line in enumerate(sys.stdin, 1):
            try:
                row = parse_row(json.loads(line), labeled=False)
                result = session.score([row], args.explain)[0]
                print(dump({"line": n, "timestamp": row["timestamp"], **result}), flush=True)
            except (ValueError, TypeError):
                print(dump({"line": n, "error":"Kiểm tra định dạng và thứ tự thời gian."}), flush=True)
        return
    if args.json:
        rows = [parse_row(json.loads(args.json), labeled=False)]
    else:
        rows = load_csv(args.csv, labeled=False)
    results = model.score(rows, history, explain=args.explain)
    for n, (row, result) in enumerate(zip(rows, results), 1):
        print(dump({"chronological_index":n, "timestamp":row["timestamp"], **result}))


def main():
    parser = argparse.ArgumentParser(description="Phân loại tin báo tiếng Việt bằng CPU.")
    commands = parser.add_subparsers(required=True, dest="cmd")
    p = commands.add_parser("train")
    p.add_argument("--csv", type=Path, required=True, help="CSV có label 0/1")
    p.add_argument("--ablate", action="store_true", help="Thử bỏ từng nhóm tín hiệu")
    p.add_argument("--out", type=Path, required=True, help="Thư mục mới hoặc trống")
    p.add_argument("--max-fpr", type=float, default=.01, help="Mục tiêu trên tập chọn ngưỡng")
    p.set_defaults(handler=train_cli)
    p = commands.add_parser("predict")
    p.add_argument("--model", type=Path, required=True, help="Chỉ nạp model.joblib tin cậy")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv", type=Path)
    source.add_argument("--json", help="Một bản tin JSON với các trường như CSV")
    source.add_argument("--stream", action="store_true", help="Đọc từng dòng JSON theo thời gian từ stdin")
    p.add_argument("--history", type=Path, help="CSV lịch sử trước lô dự đoán")
    p.add_argument("--explain", action="store_true", help="In đóng góp của 4 đặc trưng chính")
    p.set_defaults(handler=predict_cli)
    args = parser.parse_args()
    try:
        args.handler(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
