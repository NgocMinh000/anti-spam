# Only after all variants are locked
(OUT/'config.json').write_text(json.dumps(configs,indent=2))
np.savez_compressed(OUT/'raw.npz',**raws)
df=pd.DataFrame(pred)
df.to_csv(OUT/'scores.csv',index=False)
result=[]
for name,prob in pred.items():
    th=configs[name]['thresholds']
    threshold=th['all'] if 'all' in th else np.where(warm,th['warm'],th['cold'])
    hits=prob>=threshold
    for tag,mask in [('validation',val),('test',~(val|cal))]:
        yy=y[d:][mask]
        pp=prob[mask]
        hh=hits[mask]
        tp=int(yy[hh].sum());fp=int(hh.sum()-tp)
        logits=margins[d:,int(name[1:])-1][mask].astype(float)
        result.append(dict(neural_ap=float(average_precision_score(yy,logits)),
            neural_ce=float(np.logaddexp(0,(1-2*yy)*logits).mean()),model=name,split=tag,tp=tp,fp=fp,recall=float(tp/yy.sum()),precision=tp/max(1,tp+fp),
            fpr=float(fp/(1-yy).sum()),ap=float(average_precision_score(yy,pp)),brier=float(((pp-yy)**2).mean())))
pd.DataFrame(result).to_csv(OUT/'metrics.csv',index=False)
print(pd.DataFrame(result).query("split=='test'").round(5).to_string(index=False),flush=True)
manifest=dict(id=run_id,inputs=EXPECTED,base=REFS['sms'],device=torch.cuda.get_device_name(0),seed=913,
    versions=[str(torch.__version__),sklearn.__version__,lgb.__version__],peak_gb=torch.cuda.max_memory_allocated()/1e9,
    hashes={q.name:digest(q) for q in OUT.iterdir() if q.is_file() and q.name!='manifest.json'})
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
dest=OUT.with_suffix('.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    for q in OUT.iterdir():z.write(q,q.name)
print('V7 COMPLETE',dest.name,digest(dest),flush=True)
files.download(str(dest))