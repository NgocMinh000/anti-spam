"""CLI: train on labeled CSV; score new reports: content verdict, behaviour risk, advisory, alerts."""
import argparse
import json
from pathlib import Path
import sys

import joblib

from .data import load_csv, parse_row
from .model import Session
from .neural import BACKENDS, PHOBERT_OPEN, backend, parse_options
from .training import train


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def text_fits(names, pairs):
    """--text visobert --text-option visobert:epochs=3. An option without "name:" goes to every
    non-TF-IDF backend, as in older commands."""
    names = names or ["tfidf"]
    if len(set(names)) != len(names):
        raise ValueError("Mỗi --text chỉ ghi một lần; đổi tiền tố bằng --text-option TÊN:prefix=...")
    per = {n: [] for n in names}
    for pair in pairs or ():
        head, sep, rest = pair.partition(":")
        if sep and head in BACKENDS and "=" not in head:
            if head not in per:
                raise ValueError(f"Tùy chọn cho {head} nhưng thiếu --text {head}.")
            per[head].append(rest)
        else:
            for n in names:
                if n != "tfidf":
                    per[n].append(pair)
    return [backend(n, **parse_options(per[n])) for n in names]


def train_cli(args):
    if args.out.exists() and any(args.out.iterdir()):
        raise ValueError("Thư mục kết quả đã có dữ liệu. Chọn --out khác.")
    rows = load_csv(args.csv, labels=args.labels)
    fits = text_fits(args.text, args.text_option)
    semantic = None
    if args.semantic:
        from functools import partial

        from .neural import fit_semantic
        semantic = partial(fit_semantic, body=args.semantic)
    standardize = [f.prefix for f in fits if f.prefix != "tfidf"] if args.standardize else ()
    rounds = args.tree_rounds if args.tree_rounds == "early" else int(args.tree_rounds)
    model, report = train(rows, kind=args.kind, max_fpr=args.max_fpr, ablate=args.ablate, text_backends=fits,
                          semantic=semantic, standardize=standardize, tree_rounds=rounds,
                          style_stats=args.style_stats, behavior_fpr=args.behavior_fpr)
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.out / "model.joblib", compress=2)
    (args.out / "metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    keys = ("recall", "precision", "fpr", "average_precision")

    def pick(name):
        return {k: report["models"][name]["test"][k] for k in keys}

    print(dump({"kind": model.kind, "text": [f.prefix for f in fits], "semantic": bool(semantic),
                "out": str(args.out), "split": report["split_counts"], "seconds": report["elapsed_seconds"],
                "trees": {"content": report["best_iteration"], "behavior": report["behavior_trees"]},
                "content_test": pick("content"), "behavior_test": pick("behavior"),
                "advisory_test": report["advisory"]["test"],
                "text_only_test": {name[10:]: {k: m["test"][k] for k in keys}
                                   for name, m in report["models"].items() if name.startswith("text_only_")},
                "groups_test": {k: report["groups"]["test"].get(k) for k in ("accuracy", "macro_f1")},
                "group_source": report["groups"]["source"]}))


def diagnose_cli(args):
    from .diagnose import diagnose

    model = load_model(args)
    rows = load_csv(args.csv, labels=args.labels)
    history = []
    if args.history:
        start = min(r["timestamp"] for r in rows)
        history = [r for r in load_csv(args.history, labeled=False)
                   if start - args.history_hours * 3600 <= r["timestamp"] < start]
    result = diagnose(model, rows, repeats=args.repeats, n_boot=args.bootstrap, seed=args.seed, history=history)
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(dump({"metrics": result["metrics"], "intervals": result["intervals"], "advisory": result["advisory"],
                "delta_fpr": {k: v.get("delta_fpr", {}).get("mean") for k, v in result["permutation"].items()}}))


def load_model(args):
    """Only load a model from a trusted local training run. Neural parts go to --device (CPU)."""
    import os
    os.environ["ANTISPAM_DEVICE"] = args.device
    return joblib.load(args.model)


def predict_cli(args):
    model = load_model(args)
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
    p.add_argument("--max-fpr", type=float, default=.01, help="Trần báo nhầm của kết luận nội dung trên tập chọn ngưỡng")
    p.add_argument("--behavior-fpr", type=float, default=.01,
                   help="Trần khuyến cáo nhầm của điểm hành vi trên tập chọn ngưỡng (mặc định %(default)s)")
    p.add_argument("--kind", default="user_csv", help="Nhãn mô hình, vd synthetic_v9")
    p.add_argument("--ablate", action="store_true", help="Thử bỏ từng nhóm tín hiệu")
    p.add_argument("--text", choices=sorted(BACKENDS), action="append",
                   help="Bộ mã hóa văn bản, ghi nhiều lần để ghép (mặc định tfidf). "
                        "visobert/phobert/xlmr/setfit cần nhóm neural và nên có GPU")
    p.add_argument("--text-option", action="append", metavar="[TÊN:]KHÓA=GIÁ_TRỊ",
                   help="Tùy chọn cho một bộ mã hóa, vd visobert:max_epochs=3, phobert:prefix=pho")
    p.add_argument("--semantic", nargs="?", const=PHOBERT_OPEN, metavar="MÔ_HÌNH",
                   help="Bật B3: đặc trưng gần trùng theo nghĩa sem_* (mặc định %(const)s)")
    p.add_argument("--standardize", action="store_true",
                   help="Chuẩn hóa logit rác của các bộ mã hóa không phải TF-IDF theo từng lát")
    p.add_argument("--style-stats", action="store_true",
                   help="Thêm upper_ratio và accent_ratio vào cây (tắt mặc định: làm giảm AP holdout)")
    p.add_argument("--tree-rounds", default="early",
                   help="Số cây LightGBM, hoặc early: dừng sớm trên nửa đầu lát hiệu chỉnh (mặc định)")
    p.set_defaults(handler=train_cli)
    p = commands.add_parser("predict")
    p.add_argument("--model", type=Path, required=True, help="Chỉ nạp model.joblib tin cậy")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv", type=Path)
    source.add_argument("--json", help="Một bản tin JSON với các trường như CSV")
    source.add_argument("--stream", action="store_true", help="Đọc từng dòng JSON theo thời gian từ stdin")
    p.add_argument("--history", type=Path, help="CSV lịch sử, được chấm lại để có hồ sơ người gửi")
    p.add_argument("--explain", action="store_true", help="In đóng góp của 4 đặc trưng chính")
    p.add_argument("--device", default="cpu", help="Thiết bị cho phần neural khi chấm (mặc định cpu)")
    p.set_defaults(handler=predict_cli)
    p = commands.add_parser("diagnose", help="Chẩn đoán trên holdout có nhãn: hoán vị theo họ, bootstrap")
    p.add_argument("--model", type=Path, required=True, help="Chỉ nạp model.joblib tin cậy")
    p.add_argument("--csv", type=Path, required=True)
    p.add_argument("--labels", type=Path)
    p.add_argument("--out", type=Path, help="Ghi kết quả đầy đủ ra tệp JSON")
    p.add_argument("--history", type=Path, help="CSV tin trước holdout (vd data/v2/inputs.csv), phát lại trước khi đo")
    p.add_argument("--history-hours", type=float, default=24,
                   help="Chỉ phát lại các tin trong chừng ấy giờ trước tin holdout đầu tiên (kho giữ 24 giờ)")
    p.add_argument("--repeats", type=int, default=20)
    p.add_argument("--bootstrap", type=int, default=1000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--device", default="cpu", help="Thiết bị cho phần neural khi chấm (mặc định cpu)")
    p.set_defaults(handler=diagnose_cli)
    args = parser.parse_args()
    try:
        args.handler(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
