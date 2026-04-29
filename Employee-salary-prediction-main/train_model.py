"""
Improved Salary Prediction Model Training Script
=================================================
- Uses XGBoost with better hyperparameters
- Encodes skills as multi-hot features
- Adds location-level salary adjustment
- Outputs R², RMSE, MAE metrics
- Saves model pipeline to backend/salary_predictor.joblib
"""

import os
import sys
import pandas as pd
import numpy as np
import joblib
import warnings
warnings.filterwarnings("ignore")

from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import OneHotEncoder, LabelEncoder, MinMaxScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, root_mean_squared_error
from xgboost import XGBRegressor

# ─────────────────────────────────────────────
# 1. Load Dataset
# ─────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH  = os.path.join(BASE_DIR, "salaries.csv")
OUT_DIR   = os.path.join(BASE_DIR, "backend")
os.makedirs(OUT_DIR, exist_ok=True)

print("[*] Loading dataset ...")
df = pd.read_csv(CSV_PATH)
print(f"    Rows: {len(df)}  |  Columns: {list(df.columns)}")

# ─────────────────────────────────────────────
# 2. Feature Engineering
# ─────────────────────────────────────────────
# --- Skills → multi-hot columns ---
ALL_SKILLS = [
    "python", "sql", "excel", "aws", "gcp", "scikit-learn",
    "spark", "tensorflow", "pandas", "nlp", "r", "powerbi",
    "tableau", "docker", "kubernetes", "pytorch", "airflow"
]

def encode_skills(skills_str):
    if not isinstance(skills_str, str):
        return {s: 0 for s in ALL_SKILLS}
    lower = skills_str.lower()
    return {s: int(s in lower) for s in ALL_SKILLS}

skill_df = df["skills"].apply(encode_skills).apply(pd.Series)
df = pd.concat([df, skill_df], axis=1)
df["skill_count"] = skill_df.sum(axis=1)

# --- Map experience level to ordinal ---
exp_ord = {"EN": 0, "MI": 1, "SE": 2, "EX": 3}
df["exp_ord"] = df["experience_level"].map(exp_ord).fillna(1)

# --- Remote ratio bucket ---
df["remote_bucket"] = pd.cut(
    df["remote_ratio"], bins=[-1, 0, 49, 100],
    labels=["onsite", "hybrid", "remote"]
)

# --- Location salary multiplier (based on known cost-of-living) ---
loc_multiplier = {
    "US": 1.0, "CA": 0.92, "GB": 0.85,
    "DE": 0.80, "IN": 0.45, "AU": 0.88,
    "FR": 0.78, "SG": 0.90
}
df["loc_mult"] = df["company_location"].map(loc_multiplier).fillna(0.75)

# --- certified binary ---
df["certified_flag"] = (df["certified"].str.strip().str.lower() == "yes").astype(int)

# ─────────────────────────────────────────────
# 3. Define Feature Sets
# ─────────────────────────────────────────────
NUMERIC = [
    "years_of_experience",
    "remote_ratio",
    "skill_count",
    "exp_ord",
    "loc_mult",
    "certified_flag",
] + ALL_SKILLS

CATEGORICAL = [
    "job_title",
    "job_level",
    "experience_level",
    "education_level",
    "company_industry",
    "company_size",
    "company_location",
    "employee_residence",
    "remote_bucket",
]

FEATURES = NUMERIC + CATEGORICAL
TARGET   = "salary_in_usd"

# Drop rows with any NaN in features or target
df_clean = df[FEATURES + [TARGET]].dropna()
print(f"    Clean rows after NaN drop: {len(df_clean)}")

X = df_clean[FEATURES]
y = df_clean[TARGET]

# ─────────────────────────────────────────────
# 4. Preprocessing Pipeline
# ─────────────────────────────────────────────
preprocessor = ColumnTransformer(
    transformers=[
        ("num", MinMaxScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
    ],
    remainder="drop"
)

# ─────────────────────────────────────────────
# 5. XGBoost Model (well-tuned hyperparameters)
# ─────────────────────────────────────────────
xgb = XGBRegressor(
    n_estimators=600,
    learning_rate=0.04,
    max_depth=7,
    min_child_weight=3,
    subsample=0.8,
    colsample_bytree=0.75,
    reg_alpha=0.1,
    reg_lambda=1.5,
    gamma=0.05,
    random_state=42,
    verbosity=0,
    n_jobs=-1
)

pipeline = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("regressor", xgb),
])

# ─────────────────────────────────────────────
# 6. Train / Test Split
# ─────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.18, random_state=42
)

print(f"\n[*] Training on {len(X_train)} samples, testing on {len(X_test)} ...")
pipeline.fit(X_train, y_train)

# ─────────────────────────────────────────────
# 7. Evaluate
# ─────────────────────────────────────────────
preds = pipeline.predict(X_test)
r2   = r2_score(y_test, preds)
rmse = root_mean_squared_error(y_test, preds)
mae  = mean_absolute_error(y_test, preds)

print("\n[*] Test Set Metrics:")
print(f"    R2   : {r2:.4f}")
print(f"    RMSE : ${rmse:,.0f}")
print(f"    MAE  : ${mae:,.0f}")

# 5-fold CV on full dataset
cv_scores = cross_val_score(pipeline, X, y, cv=5, scoring="r2", n_jobs=-1)
print(f"\n[*] 5-Fold CV R2: {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")

# ─────────────────────────────────────────────
# 8. Save everything the backend needs
# ─────────────────────────────────────────────
MODEL_PATH = os.path.join(OUT_DIR, "salary_predictor.joblib")
META_PATH  = os.path.join(OUT_DIR, "model_meta.joblib")

joblib.dump(pipeline, MODEL_PATH)

# Save metadata (feature lists, skill list, multipliers) so the API can use them
meta = {
    "NUMERIC": NUMERIC,
    "CATEGORICAL": CATEGORICAL,
    "FEATURES": FEATURES,
    "ALL_SKILLS": ALL_SKILLS,
    "loc_multiplier": loc_multiplier,
    "exp_ord": exp_ord,
    "r2": round(r2, 4),
    "rmse": round(rmse, 2),
    "mae": round(mae, 2),
}
joblib.dump(meta, META_PATH)

print(f"\n[OK] Model saved -> {MODEL_PATH}")
print(f"[OK] Meta  saved -> {META_PATH}")

# ─────────────────────────────────────────────
# 9. Also save top feature importances (nice to show in UI)
# ─────────────────────────────────────────────
ohe       = pipeline.named_steps["preprocessor"].named_transformers_["cat"]
cat_names = ohe.get_feature_names_out(CATEGORICAL).tolist()
all_names = NUMERIC + cat_names
importances = pipeline.named_steps["regressor"].feature_importances_

feat_imp = pd.Series(importances, index=all_names).sort_values(ascending=False)
print("\n[*] Top-15 Most Important Features:")
print(feat_imp.head(15).to_string())
