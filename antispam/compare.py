"""Paired experiment. No training, tuning or selection on the last time block."""
import csv
import json
from time import perf_counter
import joblib
import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression

from .evaluation import choose_threshold, metrics, subgroup_metrics
from .training import prepare_training
from .model import Model, fit_tree, tree_scores, urgency_hint
from .prepare import prepare, read_cache

BRANCH_SETS = {"baseline": (), "phobert": ("pho_margin",),
               "xlm": ("xlm_margin",), "both": ("pho_margin","xlm_margin")}


def run_comparison(folder, csv_path=None, cached=False, max_fpr=.01, mixed=True):
    if not 0 <= max_fpr <= 1:
        raise ValueError("max-fpr phải nằm trong [0,1].")
    if (folder/"fit").exists():
        raise ValueError("Đã có kết quả huấn luyện. Chọn --out mới để giữ nguyên lần chạy cũ.")
    if cached:
        rows, values, manifest = read_cache(folder, csv_path)
    else:
        rows, values, manifest = prepare(folder, csv_path, mixed)
    start = perf_counter()
    (a,b,c,d,e,f), y, margins, folds, names, base, text = prepare_training(rows)
    tags = None if csv_path else np.array(json.loads((folder/"tags.json").read_text())[f:])
    results = dict(kind=manifest["kind"], count=len(rows), folds=folds,
                   input_sha256=manifest["input_sha256"], max_fpr=max_fpr,
                   splits=dict(warmup=a, stack=d-a, calibration=e-d, validation=f-e,
                               test=len(rows)-f), models={}, standalone={})
    output = folder/"fit"
    output.mkdir()
    cases = [{"index":i+1, "label":int(y[i]), "tag":str(tags[i-f]) if tags is not None else ""}
             for i in range(f,len(rows))]
    if tags is not None:
        for case,row in zip(cases,rows[f:]):
            case["text"] = row["text"]
    urgent = np.array([urgency_hint(r["text"]) for r in rows[f:]])
    for key, threshold in [("pho_margin",.5),("xlm_margin",.69)]:
        p = expit(values[f:,manifest["columns"].index(key)].astype(float))
        results["standalone"][key] = metrics(y[f:],p,threshold)
        for case, prob in zip(cases,p):
            case[key+"_raw_p"] = float(prob)

    for title, extra in BRANCH_SETS.items():
        columns = names + extra
        idx = [manifest["columns"].index(k) for k in extra]
        X = np.column_stack([base, values[:,idx]])
        tree = fit_tree(X[a:d], y[a:d], columns)
        scores = tree_scores(tree, X[d:])[:,None]
        sigmoid = LogisticRegression(max_iter=200).fit(scores[:e-d], y[d:e])
        probs = sigmoid.predict_proba(scores[e-d:])[:,1]
        valid, test = probs[:f-e], probs[f-e:]
        high = choose_threshold(y[e:f],valid,max_fpr)
        low = min(.2,high/2)
        model = Model(text,tree,sigmoid,columns,high,low,manifest["kind"],extra,
                      tuple(manifest["workers"][k]["revision"] for k in extra))
        joblib.dump(model,output/(title+".joblib"),compress=2)
        slices = subgroup_metrics(rows[:d],rows[f:],test,high)
        if tags is not None:
            reserved = np.char.startswith(tags, "new_")
            groups = np.char.replace(tags,"new_","")
            masks = {name:groups==name for name in sorted(set(groups.tolist()))}
            masks["held_out_templates"] = reserved
            for name,mask in masks.items():
                slices[name] = metrics(y[f:][mask],test[mask],high)
        report = dict(feature_count=len(columns), validation=metrics(y[e:f],valid,high),
                      test=metrics(y[f:],test,high), slices=slices,
                      urgent_hint_hits=int(urgent.sum()),
                      flagged_with_urgency=int(((test>=high)&urgent).sum()),
                      gain=dict(zip(columns, tree.feature_importance(importance_type="gain").tolist())))
        results["models"][title] = report
        for case, p in zip(cases, test):
            case[title+"_p"] = float(p)
            case[title+"_flag"] = int(p>=high)
        print(title, report["test"])
    results["fit_seconds"] = perf_counter()-start
    with (output/"test_scores.csv").open("x",encoding="utf8",newline="") as fp:
        writer = csv.DictWriter(fp,fieldnames=list(cases[0]))
        writer.writeheader()
        writer.writerows(cases)
    (output/"metrics.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")
    return results
