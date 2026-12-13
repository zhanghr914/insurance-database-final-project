# Part IV integration support (11 runtime inputs)

The three original submissions are unchanged under `parts/` (3, 17 and 5 files). This directory is Part IV integration support, not an additional original Part II or III submission.

- `sql/`: seven sections extracted unchanged from `parts/part3/Physical_Model/physical_model.sql`. They initialize the insurance/lake baseline, frozen analytical inputs and model-scoring routines required by the Part IV installer. The complete original SQL remains under Parts III.
- `model/documents.json`: the exact 53-text `FROZEN_DOCUMENTS_JSON` value embedded in the original Part III `train_models.py`.
- `model/deployment_pipeline.joblib`: the deployment pipeline extracted from the original `machine_learning_models.joblib` bundle. Vocabulary, IDF, classifier coefficients and intercepts match the original deployment component.
- `model/metrics.json`: evaluation results from the same original model bundle.
- `model/split_manifest.csv`: the fixed training/holdout grouping used by the original training script, retained for the Part IV regression gate.

Only these inputs are required at runtime. Earlier expanded reports, duplicate HTML/text trees, development scripts and screenshots are not represented as original submissions. Historical execution evidence and the frozen demo snapshot in `evidence/` and `demo_snapshot/` remain evidence of the Part IV implementation.
