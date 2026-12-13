"""Reproducible document routing and exploratory clustering; no patient inference."""
from pathlib import Path
import json,re,hashlib,platform,sys
import numpy as np,pandas as pd,joblib,sklearn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import GroupShuffleSplit,StratifiedGroupKFold,cross_validate
from sklearn.metrics import classification_report,confusion_matrix,ConfusionMatrixDisplay,accuracy_score,f1_score,silhouette_score,adjusted_rand_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans

ROOT=Path(__file__).resolve().parents[1]
SEED=2433
all_docs=json.loads((ROOT/'lake/curated/documents.json').read_text())
docs=[d for d in all_docs if d['document_id'].startswith('CDC')]
texts=np.array([d['text'] for d in docs]); y=np.array([d['topic_label'] for d in docs]);ids=np.array([d['document_id'] for d in docs])
# Near-duplicate components use unlabeled text only to keep close copies on the same side.
v=TfidfVectorizer(stop_words='english',ngram_range=(1,2),min_df=1)
sim=cosine_similarity(v.fit_transform(texts));parent=list(range(len(docs)))
def find(i):
 while parent[i]!=i:
  parent[i]=parent[parent[i]];i=parent[i]
 return i
pairs=[]
for i in range(len(docs)):
 for j in range(i):
  if sim[i,j]>=.80:
   parent[find(i)]=find(j);pairs.append({'a':ids[i],'b':ids[j],'cosine':float(sim[i,j])})
groups=np.array([find(i) for i in range(len(docs))])
# First deterministic grouped split satisfying class coverage; labels used only for stratification.
for tr,te in GroupShuffleSplit(n_splits=100,test_size=.30,random_state=SEED).split(texts,y,groups):
 if set(y[tr])==set(y) and set(y[te])==set(y) and min(np.sum(y[tr]==c) for c in set(y))>=4:
  break
assert not set(groups[tr])&set(groups[te])
def vectorizer():return TfidfVectorizer(stop_words='english',ngram_range=(1,2),min_df=1,max_df=.95,sublinear_tf=True)
candidates={'majority':DummyClassifier(strategy='most_frequent'),'naive_bayes':MultinomialNB(alpha=1.0),'logistic_regression':LogisticRegression(C=1.0,max_iter=2000,random_state=SEED)}
cv=StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=SEED)
results={}
for name,est in candidates.items():
 pipe=Pipeline([('tfidf',vectorizer()),('classifier',est)])
 scores=cross_validate(pipe,texts[tr],y[tr],groups=groups[tr],cv=cv,scoring=['accuracy','f1_macro'],error_score='raise')
 results[name]={'cv_accuracy':scores['test_accuracy'].tolist(),'cv_macro_f1':scores['test_f1_macro'].tolist(),'cv_macro_f1_mean':float(scores['test_f1_macro'].mean())}
# Preselected portable linear classifier: no test-set model/threshold selection.
model=Pipeline([('tfidf',vectorizer()),('classifier',candidates['logistic_regression'])]);model.fit(texts[tr],y[tr]);pred=model.predict(texts[te]);prob=model.predict_proba(texts[te])
classes=model.classes_.tolist(); report=classification_report(y[te],pred,labels=classes,output_dict=True,zero_division=0)
baseline=Pipeline([('tfidf',vectorizer()),('classifier',DummyClassifier(strategy='most_frequent'))]);baseline.fit(texts[tr],y[tr]);basepred=baseline.predict(texts[te])
metrics={'seed':SEED,'task':'Public document editorial topic routing; not disease or insurance risk prediction','label_basis':'Weak labels from CDC publisher URL families; not independent expert clinical annotations','corpus_documents':len(docs),'train_documents':len(tr),'test_documents':len(te),'train_class_counts':{c:int(sum(y[tr]==c)) for c in classes},'test_class_counts':{c:int(sum(y[te]==c)) for c in classes},'near_duplicate_cosine_threshold':.80,'near_duplicate_pairs':pairs,'train_test_group_overlap':0,'cv':results,'selected_model':'logistic_regression','selection_reason':'Preselected interpretable linear model with portable SQL inference; CV compares alternatives, test untouched until final evaluation','test_accuracy':float(accuracy_score(y[te],pred)),'test_macro_f1':float(f1_score(y[te],pred,average='macro')),'majority_test_accuracy':float(accuracy_score(y[te],basepred)),'majority_test_macro_f1':float(f1_score(y[te],basepred,average='macro')),'classification_report':report,'confusion_matrix':confusion_matrix(y[te],pred,labels=classes).tolist(),'classes':classes,'limitations':['Small single-publisher convenience corpus','Weak URL-family labels and editorial vocabulary make task easier than independent insurance documents','No clinical prediction or actuarial validity','Confidence values are uncalibrated','No inference of medical status from document topic']}
# Bootstrap over held-out document groups (not individual sentences).
rng=np.random.default_rng(SEED); unique=np.unique(groups[te]);boots=[]
for _ in range(2000):
 chosen=rng.choice(unique,len(unique),replace=True);ix=np.concatenate([np.flatnonzero(groups[te]==g) for g in chosen]);boots.append(accuracy_score(y[te][ix],pred[ix]))
metrics['test_accuracy_group_bootstrap_95pct']=np.quantile(boots,[.025,.975]).tolist()
n=len(te);ph=metrics['test_accuracy'];z=1.959963984540054
center=(ph+z*z/(2*n))/(1+z*z/n);half=z*((ph*(1-ph)/n+z*z/(4*n*n))**.5)/(1+z*z/n)
metrics['test_accuracy_wilson_95pct']=[center-half,min(1,center+half)]
metrics['bootstrap_caveat']='All held-out documents correct, so empirical bootstrap is degenerate; it does not prove certain generalization. Wilson interval assumes independent representative documents, also imperfect for this convenience sample.'
(ROOT/'ml/metrics.json').write_text(json.dumps(metrics,indent=2))
joblib.dump(model,ROOT/'ml/evaluation_pipeline.joblib')
pd.DataFrame([{'document_id':d['document_id'],'split':'train' if i in tr else 'test','group':int(groups[i]),'weak_label':y[i],'url':d['url']} for i,d in enumerate(docs)]).to_csv(ROOT/'ml/split_manifest.csv',index=False)
pd.DataFrame([{'document_id':ids[i],'true_label':y[i],'predicted_label':pred[j],'max_uncalibrated_probability':float(prob[j].max()),'correct':bool(y[i]==pred[j])} for j,i in enumerate(te)]).to_csv(ROOT/'ml/test_predictions.csv',index=False)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(6.3,4.3));ConfusionMatrixDisplay.from_predictions(y[te],pred,labels=classes,ax=ax,cmap='Blues',colorbar=False);ax.set_title('Held-out CDC documents: topic routing');fig.tight_layout();fig.savefig(ROOT/'ml/confusion_matrix.png',dpi=170);plt.close(fig)
fig,ax=plt.subplots(figsize=(6.3,3.6));names=list(results);ax.bar(['Majority','Naive Bayes','Logistic'],[results[n]['cv_macro_f1_mean'] for n in names],color=['#9aa6b2','#80a8c6','#24567a']);ax.set(ylim=(0,1.05),ylabel='Mean macro F1',title='Three-fold grouped CV on training documents only');fig.tight_layout();fig.savefig(ROOT/'ml/cv_comparison.png',dpi=170);plt.close(fig)
# Freeze a separate deployment fit after evaluation; its fitted parameters are not test metrics.
production=Pipeline([('tfidf',vectorizer()),('classifier',LogisticRegression(C=1,max_iter=2000,random_state=SEED))]);production.fit(texts,y);joblib.dump(production,ROOT/'ml/deployment_pipeline.joblib')
features=production['tfidf'].get_feature_names_out();clf=production['classifier'];weights=[]
for c,w,b in zip(clf.classes_,clf.coef_,clf.intercept_):
 weights.append({'class_label':c,'intercept':float(b),'top_terms':[features[i] for i in np.argsort(w)[-12:][::-1]]})
(ROOT/'ml/top_terms.json').write_text(json.dumps(weights,indent=2))
# All input documents including the actual Part II PDF are scored, with OOD pages always review-only.
X=production['tfidf'].transform([d['text'] for d in all_docs]);P=production.predict_proba([d['text'] for d in all_docs]);scores=X@clf.coef_.T+clf.intercept_
scoring=[];sparse=[]
for i,d in enumerate(all_docs):
 best=int(np.argmax(P[i])); ood=not d['document_id'].startswith('CDC');review=ood or float(P[i,best])<.65
 scoring.append({'document_id':d['document_id'],'predicted_label':clf.classes_[best],'probability':float(P[i,best]),'review_required':review,'is_out_of_domain':ood,'split':'deployment_refit' if not ood else 'part2_methodology_ood'})
 row=X.getrow(i)
 for term,val in zip(row.indices,row.data):sparse.append({'document_id':d['document_id'],'term_id':int(term),'tfidf':float(val)})
(ROOT/'ml/document_scores.json').write_text(json.dumps(scoring,indent=2))
pd.DataFrame(sparse).to_csv(ROOT/'ml/document_features.csv',index=False)
# Portable model with complete vocabulary, IDF and coefficients; independent of pickle.
portable={'model_id':'cdc-topic-lr-v1','classes':clf.classes_.tolist(),'intercepts':clf.intercept_.tolist(),'coefficients':clf.coef_.tolist(),'vocabulary':production['tfidf'].vocabulary_,'idf':production['tfidf'].idf_.tolist(),'preprocessing':{'stop_words':'sklearn english','ngram_range':[1,2],'sublinear_tf':True,'norm':'l2','max_df':.95},'fit_scope':'all CDC documents after frozen holdout evaluation','training_document_ids':ids.tolist()}
portable['vocabulary']={k:int(v) for k,v in portable['vocabulary'].items()};(ROOT/'ml/portable_model.json').write_text(json.dumps(portable))
# Unsupervised exploration includes Part II PDF pages; descriptive, not out-of-sample validation.
cvect=TfidfVectorizer(stop_words='english',ngram_range=(1,2),min_df=2,max_df=.95,sublinear_tf=True);CX=cvect.fit_transform([d['text'] for d in all_docs]);experiments=[]
for k in range(2,7):
 km=KMeans(n_clusters=k,n_init=20,random_state=SEED);lab=km.fit_predict(CX);experiments.append({'k':k,'silhouette_cosine':float(silhouette_score(CX,lab,metric='cosine'))})
k=max(experiments,key=lambda r:r['silhouette_cosine'])['k'];km=KMeans(n_clusters=k,n_init=30,random_state=SEED);labels=km.fit_predict(CX);terms=cvect.get_feature_names_out();clusters=[]
for c in range(k):
 ix=np.flatnonzero(labels==c);dist=km.transform(CX[ix])[:,c];rep=ix[np.argsort(dist)[:3]]
 clusters.append({'cluster':c,'document_count':len(ix),'top_terms':[terms[j] for j in np.argsort(km.cluster_centers_[c])[-10:][::-1]],'representative_documents':[all_docs[j]['document_id'] for j in rep],'part2_pdf_pages':int(sum(not all_docs[j]['document_id'].startswith('CDC') for j in ix))})
stability=[float(adjusted_rand_score(labels,KMeans(n_clusters=k,n_init=20,random_state=s).fit_predict(CX))) for s in [1,17,42,99,2434]]
(ROOT/'ml/clustering.json').write_text(json.dumps({'candidates':experiments,'selected_k':k,'selection':'maximum in-sample cosine silhouette; exploratory only','stability_ARI':stability,'clusters':clusters},indent=2));pd.DataFrame({'document_id':[d['document_id'] for d in all_docs],'cluster':labels}).to_csv(ROOT/'ml/cluster_assignments.csv',index=False);joblib.dump(Pipeline([('tfidf',cvect),('cluster',km)]),ROOT/'ml/clustering_pipeline.joblib')
fig,ax=plt.subplots(figsize=(6.3,3.5));ax.bar([str(c['cluster']) for c in clusters],[c['document_count'] for c in clusters],color='#24567a');ax.set(xlabel='Exploratory cluster',ylabel='Documents / PDF pages',title='Document organization, including Part II SVI methodology');fig.tight_layout();fig.savefig(ROOT/'ml/cluster_sizes.png',dpi=170);plt.close(fig)
(ROOT/'ml/environment.json').write_text(json.dumps({'python':sys.version,'sklearn':sklearn.__version__,'numpy':np.__version__,'platform':platform.platform()},indent=2))
print(json.dumps({k:metrics[k] for k in ['train_documents','test_documents','test_accuracy','test_macro_f1','majority_test_accuracy']},indent=2));print('Clustering',k,clusters)
