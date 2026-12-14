"""Check the Colab ZIP and metrics without model execution or training."""
import csv, io, hashlib, json, math, sys, zipfile
from pathlib import Path

def audit(archive,expected):
    with archive.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==expected
    with zipfile.ZipFile(archive) as z:
        m=json.loads(z.read("manifest.json"))
        assert m["run"]==archive.stem and m['device']=="Tesla T4" and m["synthetic"]
        assert m['data_sha256']=='e8390b710cf3250e1ae1948ed7b7f865caa3ad836c38b6d3fd683cfcfc1b9117'
        content=m["hashes"]
        assert len(z.namelist())==len(content)+1 and set(z.namelist())==set(content)|{"manifest.json"}
        for name,sha in content.items():
            assert Path(name).name==name and hashlib.sha256(z.read(name)).hexdigest()==sha
        def read(name):
            return list(csv.DictReader(io.StringIO(z.read(name).decode())))
        rows=read("predictions.csv")
        metrics=read("metrics.csv")
        cases=read("cases27.csv")
        assert len(rows)==560 and len(cases)==27 and sum(r['lost']=="True" for r in cases)==16
        prev=list(csv.DictReader((archive.parent.parent/'colab-t4'/'test_scores.csv').open()))
        for row,r in zip(rows[240:480],prev,strict=True):
            assert row["row"]==r["row"] and row["y"]==r["y"] and row["tag"]==r["tag"]
            assert abs(float(row["stack"])-float(r["tuned_sms"]))<1e-5
            assert abs(float(row["xlm"])-float(r["tuned_sms_only"]))<1e-5
        for r in rows:
            assert math.isclose(sum(float(r[k]) for k in ("bias","phi_tf","phi_xlm","phi_other")),float(r["logit_stack"]),abs_tol=1e-6)
            assert (r['flag_dual_review']=='True') == (r['flag_gate_xlm']=='True' or r['flag_gate_baseline']=='True')
        for metric in metrics:
            key='flag_'+metric['model']
            selected=[r for r in rows if r["split"]==metric["split"] and r[key]=="True"]
            assert sum(int(r["y"]) for r in selected)==int(metric["tp"])
            assert len(selected)==int(metric["alerts"])==int(metric["tp"])+int(metric["fp"])
            if metric["split"]=='V2':
                assert sum(int(r["y"]) for r in selected if r["tag"].startswith("new_"))==int(float(metric["new_tp"]))
        for name in z.namelist():
            if name.endswith((".json",".csv")):
                path=archive.parent/name
                if not path.exists(): path.write_bytes(z.read(name))
                assert path.read_bytes()==z.read(name)
        print("Verified",m["run"],len(content),"hashes",len(metrics),"metrics",len(rows),"predictions")

if __name__=="__main__":audit(Path(sys.argv[1]),sys.argv[2])
