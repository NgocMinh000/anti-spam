manifest=dict(run=run_id,device=torch.cuda.get_device_name(),data_sha256=data["data_sha"],
              synthetic=True,seed=SEED,history=histories,models=REFS,folds=folds,
              torch=torch.__version__,sklearn=sklearn.__version__,lightgbm=lgb.__version__,
              hashes={file.name:digest(file) for file in OUT.iterdir() if file.name!="manifest.json"})
(OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
archive=OUT.with_suffix(".zip")
with zipfile.ZipFile(archive,"w") as z:
    for file in sorted(OUT.iterdir()):
        z.write(file,file.name)
print("CHECKPOINTS READY",archive.name,archive.stat().st_size,digest(archive))
files.download(str(archive))
