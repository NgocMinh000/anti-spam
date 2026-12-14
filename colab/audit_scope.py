"""Descriptive audit of synthetic V2, stored scores and the CLI urgency cue. No fitting."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from antispam.model import urgency_hint, signals
from antispam.context import Context
from antispam.data import load_csv

V2 = ROOT/"artifacts/parallel-v2"
F = ROOT/"artifacts/fusion-t4"

def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def base(s):
    # Remove only known synthetic variants. This is not the live text normalizer.
    s = re.sub(r"(?:!!!| ạ|\.)$", "", s)
    return re.sub(r" tại (?:chợ|khu dân cư|cổng trường|đường số|ngõ|bến xe) [0-9]+$", "", s)

def labels(rows):
    by_text = defaultdict(Counter)
    for r in rows:
        by_text[r["text"]][int(r["label"])] += 1
    return by_text

def coverage(rows):
    counts = labels(rows)
    mixed = {s:dict(c) for s,c in counts.items() if len(c)>1}
    return dict(n=len(rows), positive=sum(r["label"] for r in rows),
        unique=len(counts), approx_templates=len({base(s) for s in counts}),
        users=len({r["userid"] for r in rows}),empty=sum(not r["text"] for r in rows),
        missing_gps=sum(r["longitude"] is None for r in rows),
        max_chars=max(len(s) for s in counts),mixed_n=len(mixed),
        mixed_rows=sum(sum(c.values()) for c in mixed.values()),
        minority_count=sum(min(c.values()) for c in mixed.values()),
        tags={k:dict(n=len(sub),unique=len(labels(sub)),approx_templates=len({base(r["text"]) for r in sub}))
              for k in sorted({r["tag"] for r in rows})
              for sub in [[r for r in rows if r["tag"]==k]]})

def groups(rows,key):
    result={}
    for k in sorted({key(r) for r in rows}):
        sub=[r for r in rows if key(r)==k]
        result[k]=dict(n=len(sub),positive=sum(int(r["y"]) for r in sub),
            unique=len({r["text"] for r in sub}),urgency_cue=sum(urgency_hint(r["text"]) for r in sub))
        for method in ["xlm","stack","no_tf","tree_xlm","dual_review"]:
            flagged=[r for r in sub if r["flag_"+method]=="True"]
            tp=sum(int(r["y"]) for r in flagged)
            result[k][method]=dict(tp=tp,fp=len(flagged)-tp)
    return result

def main():
    assert json.loads((V2/"manifest.json").read_text())["kind"]=="synthetic_demo"
    data=load_csv(V2/"synthetic.csv")
    for r,t in zip(data,json.loads((V2/"tags.json").read_text()),strict=True):
        r["tag"]=t
    scores=read(F/"predictions.csv")
    assert len(data)==2400 and len(scores)==560
    for r,s in zip(data[1920:],scores[:480],strict=True):
        assert (r["text"],r["label"],r["tag"])==(s["text"],int(s["y"]),s["tag"])
    tr=labels(data[:1680])
    test=scores[240:480]
    extra=scores[480:]
    assert all(s["split"]=="V2" for s in test) and all(s["split"]=="fresh" for s in extra)
    summary={name:coverage(part) for name,part in [
        ("train",data[:1680]),("cal",data[1680:1920]),("val",data[1920:2160]),("V2",data[2160:])]}
    summary["mixed_training"]={s:dict(c) for s,c in tr.items() if len(c)>1}
    history=list(signals(data,[0.0]*len(data),Context()))
    # The zero margin is a placeholder. Only deterministic history features are read.
    summary["repetition"]={}
    for name,left,right in [("train",0,1680),("val",1920,2160),("V2",2160,2400)]:
        summary["repetition"][name]={}
        for tag in ("retry","replay"):
            ix=[i for i in range(left,right) if data[i]["tag"]==tag]
            summary["repetition"][name][tag]=dict(n=len(ix),
                users=len({data[i]["userid"] for i in ix}),
                prior_user_exact=sum(history[i]["user_exact_count_24h"]>0 for i in ix),
                near_template=sum(history[i]["nearby_same_template_1h"]>0 for i in ix),
                gps_missing=sum(bool(history[i]["gps_missing"]) for i in ix))
    summary["retry_trace"]=[dict(row=i+1,text=data[i]["text"],
        user_exact_count_24h=history[i]["user_exact_count_24h"],
        nearby_same_template_1h=history[i]["nearby_same_template_1h"],
        gps_missing=bool(history[i]["gps_missing"]),
        **{m:round(float(s[m]),5) for m in ("xlm","stack","no_tf")})
        for i,s in enumerate(test,2160) if s["tag"]=="retry"]
    summary["same_fp_limit"]={}
    for key in ["xlm","stack","no_tf","tree_xlm"]:
        # Purely descriptive ranking, include ties. Do not persist a new threshold.
        order=sorted(test,key=lambda r:-float(r[key]))
        neg=[float(r[key]) for r in order if r["y"]=="0"]
        summary["same_fp_limit"][key]={}
        for budget in (1,3):
            selected=[r for r in order if float(r[key])>neg[budget]]
            summary["same_fp_limit"][key][budget]=dict(tp=sum(int(r["y"]) for r in selected),
                fp=sum(r["y"]=="0" for r in selected),
                new_tp=sum(r["y"]=="1" and r["tag"].startswith("new_") for r in selected))
    summary["by_exact_training_text"]=groups(test,lambda s:
        "unseen" if s["text"] not in tr else "mixed" if len(tr[s["text"]])==2 else "one_label")
    for name,part in [("val",scores[:240]),("V2",test),("fresh",extra)]:
        summary[name+"_slices"]=groups(part,lambda r:r["tag"])
        summary[name+"_flagged_valid"]={}
        for method in ["xlm","stack","no_tf","dual_review"]:
            flagged=Counter(r["text"] for r in part if r["y"]=="0" and r["flag_"+method]=="True")
            summary[name+"_flagged_valid"][method]=dict(flagged)
    summary["fresh_urgent"]=[dict(text=r["text"],cue=urgency_hint(r["text"]),
        flags=[m for m in ["xlm","stack","no_tf","dual_review"] if r["flag_"+m]=="True"])
        for r in extra if r["tag"]=="urgent"]
    for name,part in [("val",scores[:240]),("V2",test),("fresh",extra)]:
        for metric in read(F/"metrics.csv"):
            k=metric["model"]
            if metric["split"]==name and k in ("xlm","stack","no_tf","tree_xlm","dual_review"):
                for col in ("tp","fp"):
                    assert sum(x[k][col] for x in summary[name+"_slices"].values())==int(metric[col])
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
