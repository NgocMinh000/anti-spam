"""CLI for synthetic experiments, training on labeled CSV and local scoring."""
import argparse
from contextlib import nullcontext
import csv
import json
from pathlib import Path
import sys

import joblib

from .data import FIELDS, demo_rows, load_csv, parse_row
from .training import train
from .model import Session
from .frozen import Experts


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def train_cli(args):
    demo = args.cmd == "demo"
    if args.out.exists() and any(args.out.iterdir()):
        raise ValueError("Thư mục kết quả đã có dữ liệu. Chọn --out khác.")
    if demo:
        raw = demo_rows()
        rows = sorted(map(parse_row, raw), key=lambda x: x["timestamp"])
    else:
        rows = load_csv(args.csv)
    model, report = train(rows, kind="synthetic_demo" if demo else "user_csv",
                          max_fpr=args.max_fpr, ablate=demo or args.ablate)
    args.out.mkdir(parents=True, exist_ok=True)
    if demo:
        with (args.out / "synthetic.csv").open("x", encoding="utf-8", newline="") as fp:
            writer = csv.DictWriter(fp, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(raw)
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
        with (Experts(model.expert_keys) if model.expert_keys else nullcontext()) as enc:
            session = Session(model, history, experts=enc)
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
    p = commands.add_parser("compare", help="Đối chứng hai Transformer và LightGBM")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--csv", type=Path, help="Nếu bỏ trống, tạo tập mô phỏng 2.400 tin.")
    p.add_argument("--max-fpr", type=float, default=.01)
    p.add_argument("--cached", action="store_true", help="Tiếp tục từ manifest và frozen.npy chưa huấn luyện")
    p.add_argument("--simple", action="store_true", help="Bộ mô phỏng dễ, không chèn chiến dịch phát tán lại")
    def compare_cli(args):
        from .compare import run_comparison
        run_comparison(args.out, args.csv, args.cached, args.max_fpr, not args.simple)
    p.set_defaults(handler=compare_cli)
    for command in ("demo", "train"):
        p = commands.add_parser(command)
        if command == "train":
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
