rows,meta=generate(DATA)
info=audit(rows,meta)
assert info['inputs']==EXPECTED and info['audit']==AUDIT
(OUT/'dataset.json').write_text(json.dumps(info,indent=2))
y=np.array([r['target'] for r in meta],dtype=np.int64)
del meta
assert all(list(r)==KEYS for r in rows)
print('DATA OK',info['stats']['all'],flush=True)
X=np.column_stack([np.zeros(len(rows),dtype=np.float32),np.asarray(list(stream(rows)),dtype=np.float32)])
assert X.shape==(100000,33) and np.isfinite(X).all()
print('FEATURES OK',X.shape,flush=True)
