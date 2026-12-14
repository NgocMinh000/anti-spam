data = json.loads(zlib.decompress(base64.b64decode(PAYLOAD)))
rows = data["rows"]
h = hashlib.sha256()
for r in rows:
    h.update(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()+b"\n")
assert h.hexdigest()==data["data_sha"]
texts = list(dict.fromkeys(r["text"] for r in rows))
text_ids = {s:i for i,s in enumerate(texts)}
take = np.array([text_ids[r["text"]] for r in rows])
(a,b,c,d,e,f),y,tf_margin,folds,names,X,tf_model = prepare_training(rows)
assert (a,b,c,d,e,f)==(600,960,1320,1680,1920,2160)
splits = list(zip((a,b,c,d),(b,c,d,len(rows))))
assert all(rows[i-1]["timestamp"] < rows[i]["timestamp"] for i in [a,b,c,d,e,f])
joblib.dump(tf_model,OUT/"tfidf_lr.joblib")
print(len(rows),"tin |",len(texts),"nội dung |",len(names),"đặc trưng cơ sở")
print("Test:",sum(y[f:]),"spam /",len(y[f:]),"tin")
