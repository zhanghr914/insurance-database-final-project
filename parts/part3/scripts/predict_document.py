"""Score one local UTF-8 document using the frozen deployment pipeline.
Usage: python scripts/predict_document.py path/to/text.txt
Outputs suggestions and a mandatory-review flag, never a clinical/insurance decision.
"""
from pathlib import Path
import sys,json,joblib
R=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2:raise SystemExit('Usage: python scripts/predict_document.py /path/to/text.txt')
text=Path(sys.argv[1]).read_text(encoding='utf-8')
model=joblib.load(R/'ml/deployment_pipeline.joblib')
features=model['tfidf'].transform([text]);prob=model.predict_proba([text])[0];ix=int(prob.argmax())
print(json.dumps({'topic_suggestion':str(model.classes_[ix]),'uncalibrated_probability':float(prob[ix]),'review_required':True,'reason':'New documents require domain and quality review; the frozen 0.65 rule only governs the known CDC demonstration snapshot','recognized_features':int(features.nnz),'sparse_features':[{'term_id':int(t),'tfidf':float(v)} for t,v in zip(features.indices,features.data)]},indent=2))
