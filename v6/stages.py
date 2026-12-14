# 6.2
binary=trained(False)
cols2=['margin']+base_cols
v2=tree('binary_tree',join(binary),cols2)
stage('V6.2',v2,cols2)
stage('V6.2_global',v2,cols2,False)
# 6.3
z32=trained(True)
cols3=cols2+['z%02d'%j for j in range(32)]
M3=join(z32)
stage('V6.3_margin',tree('margin_only',M3[:,:29],cols2),cols2)
v3=tree('vector_tree',M3,cols3)
stage('V6.3',v3,cols3)
# 6.4
emb=frozen_embeddings()
Z=additional(rows,emb)
del emb
M4=np.column_stack((M3,Z))
cols4=cols3+EXTRA
v4=tree('similarity',M4,cols4)
stage('V6.4',v4,cols4)
# 6.5
bi=list(range(3,29))+list(range(61,len(cols4)))
behavior=tree('behavior',M4[:,bi],[cols4[k] for k in bi])
fusion=np.column_stack([z32[d:,0],behavior,v4])
stage('V6.5',fusion,['text_32_margin','behavior_margin','similarity_margin'],True,True)
np.savez_compressed(OUT/'features.npz',M=M4[d:],binary=binary[d:,0])
print('FIT COMPLETE',len(logs),round(torch.cuda.max_memory_allocated()/1e9,3),flush=True)
