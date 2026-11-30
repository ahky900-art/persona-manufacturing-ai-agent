#!/usr/bin/env python3
"""Rebuild 25-35 cohort persona clusters from pinned NVIDIA Nemotron Korean data."""
import argparse,json,re
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np,pandas as pd
from scipy.sparse import csr_matrix
DATASET="nvidia/Nemotron-Personas-Korea"
REVISION="ada0f5b53a38bb5a30cce09358adde883c1ab63a"
MODEL="jhgan/ko-sroberta-multitask"
SEED=42
COLS=["persona","professional_persona","sports_persona","arts_persona","travel_persona","culinary_persona","family_persona","cultural_background","skills_and_expertise","hobbies_and_interests","career_goals_and_ambitions"]
CANDIDATE=re.compile(r"(?<![가-힣])([가-힣]{2,12}(?:적인|스러운|로운|운|한|은|는|인))\s+(?:성격|성품|성향|기질|면모|태도)")
EXCLUDE={"거주하는","근무하는","종사하는","일하는","생활하는","다양한","이러한","그러한","특유의","자신의","본인의","새로운","어떠한","어떤","같은","보이는","지닌","가진","나타나는","드러나는","보여주는","해당하는","관련된","필요한","주어진"}
def stem(s):
 for suf,rep in [("적인","적"),("스러운","스럽"),("로운","롭"),("다운","답"),("러운","럽"),("한",""),("은",""),("는",""),("인","")]:
  if s.endswith(suf) and len(s)>len(suf)+1:return s[:-len(suf)]+rep
 return s
def pattern(term,surfaces=()):
 forms=set(surfaces)|{term}
 if term.endswith("적"):forms.update(term+x for x in ["인","으로","이다","이며","이고","이라는"])
 elif term.endswith(("롭","스럽","럽","답")):
  b=term[:-1];forms.update([b+"운",b+"움",b+"워",b+"워서",term+"게",term+"다"])
 else:forms.update(term+x for x in ["한","하게","함","하다","하고","하며","하여","해서","하나","하지만","하다는","적인","적"])
 return r"(?<![가-힣])(?:"+"|".join(re.escape(x) for x in sorted(forms,key=lambda x:(-len(x),x)))+r")(?![가-힣])"
def rowtexts(df):
 for row in df[COLS].itertuples(index=False,name=None):yield "\n".join(x for x in row if isinstance(x,str))
def load_vocab(df,out):
 counts=Counter();forms=defaultdict(Counter)
 for t in rowtexts(df):
  seen=set()
  for m in CANDIDATE.finditer(t):
   raw=m.group(1)
   if raw in EXCLUDE:continue
   k=stem(raw)
   if len(k)>=2 and k not in EXCLUDE:seen.add(k);forms[k][raw]+=1
  counts.update(seen)
 rows=[]
 for term,n in counts.most_common():
  if n<20:continue
  rows.append({"term":term,"candidate_person_count":n,"pattern":pattern(term,forms[term].keys()),"embedding_text":forms[term].most_common(1)[0][0]+" 성격"})
 cand=pd.DataFrame(rows);cand.to_csv(out/"candidate_vocab_review.csv",index=False,encoding="utf-8-sig")
 if len(cand)<95:raise RuntimeError(f"Only {len(cand)} usable candidates; human review/original 95-word dictionary required.")
 v=cand.iloc[:95].copy();v["term"]=v.term.astype(str);return v
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--out",default="docs/data");p.add_argument("--umap-sample",type=int,default=15000);p.add_argument("--min-terms",type=int,default=1);p.add_argument("--stability",action="store_true")
 a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 import pyarrow.dataset as ds
 from huggingface_hub import snapshot_download
 from sklearn.cluster import KMeans
 from sklearn.feature_extraction.text import TfidfTransformer
 from sklearn.metrics import silhouette_score,adjusted_rand_score
 from sentence_transformers import SentenceTransformer
 import umap
 rng=np.random.default_rng(SEED)
 print("Downloading pinned 9-shard dataset",flush=True)
 folder=snapshot_download(repo_id=DATASET,repo_type="dataset",revision=REVISION,allow_patterns=["data/*.parquet"])
 files=sorted(Path(folder).rglob("*.parquet"));data=ds.dataset([str(x) for x in files],format="parquet")
 n=data.count_rows()
 if n!=1_000_000 or len(files)!=9:raise RuntimeError(f"Expected 9 shards/1M rows, got {len(files)} / {n}")
 df=data.to_table(columns=["uuid","age","occupation"]+COLS,filter=(ds.field("age")>=25)&(ds.field("age")<=35)).to_pandas()
 if len(df)!=168244 or df.uuid.duplicated().any():raise RuntimeError(f"Cohort validation failed: {len(df)} rows")
 df.groupby("age").size().rename("count").to_csv(out/"age_counts.csv")
 vocab=load_vocab(df,out);vocab.to_csv(out/"vocabulary_used.csv",index=False,encoding="utf-8-sig")
 combined=re.compile("|".join("(?P<w%d>%s)"%(j,x) for j,x in enumerate(vocab.pattern)))
 inds=[];ptr=[0]
 for t in rowtexts(df):
  found={int(m.lastgroup[1:]) for m in combined.finditer(t) if m.lastgroup}
  inds.extend(sorted(found));ptr.append(len(inds))
 X=csr_matrix((np.ones(len(inds),dtype=np.float32),np.asarray(inds,dtype=np.int32),np.asarray(ptr,dtype=np.int64)),shape=(len(df),95))
 nt=np.asarray(X.sum(axis=1)).ravel().astype(int);valid=nt>=a.min_terms;idx=np.flatnonzero(valid)
 if len(idx)<100:raise RuntimeError("Too few records with extracted terms")
 tf=TfidfTransformer(norm=None,smooth_idf=True);W=tf.fit_transform(X[valid]).astype(np.float32)
 print("Encoding Korean personality descriptors",flush=True)
 model=SentenceTransformer(MODEL);E=model.encode(vocab.embedding_text.tolist(),convert_to_numpy=True,normalize_embeddings=False).astype(np.float32)
 V=np.asarray((W@E)/np.maximum(np.asarray(W.sum(axis=1)).ravel()[:,None],1e-8),dtype=np.float32)
 del W
 km=KMeans(n_clusters=5,n_init=10,random_state=SEED,algorithm="lloyd").fit(V);raw=km.labels_;sizes=np.bincount(raw,minlength=5)
 order=np.argsort(-sizes,kind="stable");ren=np.empty(5,dtype=int);ren[order]=np.arange(1,6);labels=ren[raw]
 samp=rng.choice(len(V),min(3000,len(V)),replace=False);sil=float(silhouette_score(V[samp],labels[samp]))
 ari=[]
 if a.stability:
  for j in range(3):
   sub=rng.choice(len(V),int(len(V)*.8),replace=False);m=KMeans(n_clusters=5,n_init=10,random_state=SEED+j+1,algorithm="lloyd").fit(V[sub]);ari.append(float(adjusted_rand_score(raw[sub],m.labels_)))
 Xv=X[valid];overall=np.asarray(Xv.mean(axis=0)).ravel();summ=[];rates=[]
 for i in range(1,6):
  mask=labels==i;rr=np.asarray(Xv[mask].mean(axis=0)).ravel();lift=np.divide(rr,overall,out=np.zeros_like(rr),where=overall>0);eligible=np.flatnonzero((rr>=.03)&(rr>overall));rank=eligible[np.argsort(-(rr[eligible]-overall[eligible]))][:8]
  summ.append({"cluster":f"N{i}","count":int(mask.sum()),"pct_valid":100*mask.mean(),"pct_age_cohort":100*mask.sum()/len(df),"top_overrepresented_terms":"; ".join(vocab.term.iloc[rank])})
  for j,t in enumerate(vocab.term):rates.append({"cluster":f"N{i}","term":t,"cluster_rate":float(rr[j]),"cohort_valid_rate":float(overall[j]),"lift":float(lift[j])})
 pd.DataFrame(summ).to_csv(out/"cluster_summary.csv",index=False,encoding="utf-8-sig");pd.DataFrame(rates).to_csv(out/"cluster_term_rates.csv",index=False,encoding="utf-8-sig")
 pidx=rng.choice(len(V),min(a.umap_sample,len(V)),replace=False)
 uv=umap.UMAP(n_components=2,n_neighbors=30,min_dist=.1,metric="euclidean",random_state=SEED).fit_transform(V[pidx])
 pd.DataFrame({"uuid":df.uuid.iloc[idx[pidx]].to_numpy(),"cluster":[f"N{x}" for x in labels[pidx]],"umap_x":uv[:,0],"umap_y":uv[:,1]}).to_csv(out/"umap_points.csv",index=False)
 metrics={"dataset":DATASET,"revision":REVISION,"total_age_cohort":len(df),"assigned":len(V),"unassigned":int((~valid).sum()),"assignment_rate":float(valid.mean()),"k":5,"dimensions":int(V.shape[1]),"vocabulary_mode":"provisional_auto_extraction","min_terms":a.min_terms,"mean_observed_terms":float(nt.mean()),"silhouette_sample_n":len(samp),"silhouette_euclidean":sil,"ari_80pct_repeats":ari,"ari_mean":float(np.mean(ari)) if ari else None,"min_cluster_pct_valid":float(sizes.min()/len(V)*100),"umap_sample_n":len(pidx),"umap_n_neighbors":30,"umap_min_dist":.1,"seed":SEED}
 (out/"metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps(metrics,ensure_ascii=False,indent=2));print(pd.DataFrame(summ).to_string(index=False))
if __name__=="__main__":main()
