"""
Flask REST API — Employee Salary Predictor
==========================================
Endpoints:
  GET  /                   → serves frontend/index.html
  POST /api/predict        → salary prediction
  GET  /api/stats          → pre-computed dashboard analytics
  GET  /api/skill-impact   → per-skill salary impact + future-proof scores
  GET  /api/health         → health check
"""

import os, json, math
import pandas as pd
import numpy as np
import joblib
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
MODEL_PATH   = os.path.join(BASE_DIR, "salary_predictor.joblib")
META_PATH    = os.path.join(BASE_DIR, "model_meta.joblib")
CSV_PATH     = os.path.join(BASE_DIR, "..", "salaries.csv")

# ─────────────────────────────────────────────
# Load Model + Meta
# ─────────────────────────────────────────────
print("[*] Loading model ...")
pipeline = joblib.load(MODEL_PATH)
meta     = joblib.load(META_PATH)

ALL_SKILLS      = meta["ALL_SKILLS"]
FEATURES        = meta["FEATURES"]
loc_multiplier  = meta["loc_multiplier"]
exp_ord_map     = meta["exp_ord"]

print(f"[OK] Model loaded  |  R2={meta['r2']}  RMSE=${meta['rmse']:,.0f}")

# ─────────────────────────────────────────────
# Pre-compute Dashboard Stats
# ─────────────────────────────────────────────
df = pd.read_csv(CSV_PATH)

def build_stats():
    stats = {}

    # Avg salary by job title
    stats["by_job_title"] = (
        df.groupby("job_title")["salary_in_usd"]
        .mean().round(0).sort_values(ascending=False)
        .to_dict()
    )

    # Avg salary by experience level (ordered EN→EX)
    exp_order = ["EN", "MI", "SE", "EX"]
    exp_avg = df.groupby("experience_level")["salary_in_usd"].mean().round(0)
    stats["by_experience"] = {k: int(exp_avg.get(k, 0)) for k in exp_order}

    # Avg salary by industry
    stats["by_industry"] = (
        df.groupby("company_industry")["salary_in_usd"]
        .mean().round(0).sort_values(ascending=False)
        .to_dict()
    )

    # Avg salary by company size
    stats["by_company_size"] = (
        df.groupby("company_size")["salary_in_usd"]
        .mean().round(0).to_dict()
    )

    # Avg salary by job level
    level_order = ["Junior", "Mid", "Senior", "Lead"]
    level_avg = df.groupby("job_level")["salary_in_usd"].mean().round(0)
    stats["by_job_level"] = {k: int(level_avg.get(k, 0)) for k in level_order if k in level_avg}

    # Salary bucket distribution
    def bucket(s):
        if s < 80000:  return "Low (<$80k)"
        if s < 150000: return "Mid ($80k-$150k)"
        return "High (>$150k)"
    df["bucket"] = df["salary_in_usd"].apply(bucket)
    stats["bucket_dist"] = df["bucket"].value_counts().to_dict()

    # Top locations avg salary
    stats["by_location"] = (
        df.groupby("company_location")["salary_in_usd"]
        .mean().round(0).sort_values(ascending=False)
        .head(8).to_dict()
    )

    # Overall stats
    stats["overall"] = {
        "total_records": int(len(df)),
        "avg_salary": int(df["salary_in_usd"].mean()),
        "median_salary": int(df["salary_in_usd"].median()),
        "max_salary": int(df["salary_in_usd"].max()),
        "min_salary": int(df["salary_in_usd"].min()),
        "model_r2": meta["r2"],
        "model_rmse": meta["rmse"],
    }

    # Salary trend by experience (scatter-friendly data — mean + std)
    for_trend = df.groupby("experience_level")["salary_in_usd"].agg(["mean", "std"]).round(0)
    stats["trend"] = {
        k: {"mean": int(v["mean"]), "std": int(v["std"] if not math.isnan(v["std"]) else 0)}
        for k, v in for_trend.iterrows()
    }

    return stats

STATS = build_stats()
print("[*] Dashboard stats pre-computed")

# ─────────────────────────────────────────────
# Pre-compute Skill Impact
# ─────────────────────────────────────────────

# Future-proof scores (curated from AI/ML industry reports 2024-25)
FUTURE_PROOF_SCORES = {
    "python":       96,
    "sql":          88,
    "aws":          91,
    "gcp":          87,
    "tensorflow":   84,
    "scikit-learn": 79,
    "spark":        82,
    "pandas":       80,
    "nlp":          94,
    "excel":        55,
    "docker":       89,
    "pytorch":      93,
    "tableau":      68,
    "powerbi":      70,
    "airflow":      85,
    "r":            58,
}

def fp_trend(score):
    if score >= 90: return "explosive"
    if score >= 80: return "strong"
    if score >= 70: return "growing"
    if score >= 60: return "stable"
    return "declining"

SKILL_CATEGORIES = {
    "python": "Language", "sql": "Language", "r": "Language",
    "aws": "Cloud", "gcp": "Cloud", "docker": "DevOps", "airflow": "DevOps",
    "tensorflow": "AI/ML", "pytorch": "AI/ML", "scikit-learn": "AI/ML",
    "nlp": "AI/ML", "spark": "Big Data", "pandas": "Data",
    "excel": "Productivity", "tableau": "Viz", "powerbi": "Viz",
}

def build_baseline_row(**overrides):
    base = {
        "years_of_experience": 5.0,
        "remote_ratio":        50.0,
        "skill_count":         0.0,
        "exp_ord":             1.0,
        "loc_mult":            1.0,
        "certified_flag":      0.0,
        "job_title":           "Data Scientist",
        "job_level":           "Mid",
        "experience_level":    "MI",
        "education_level":     "Masters",
        "company_industry":    "Tech",
        "company_size":        "M",
        "company_location":    "US",
        "employee_residence":  "US",
        "remote_bucket":       "hybrid",
    }
    for s in ALL_SKILLS:
        base[s] = 0.0
    base.update(overrides)
    return base

def compute_skill_impact():
    baseline_row = build_baseline_row()
    baseline_df  = pd.DataFrame([baseline_row])[FEATURES]
    baseline_sal = float(pipeline.predict(baseline_df)[0])

    results = []
    for skill in ALL_SKILLS:
        row    = build_baseline_row(**{skill: 1.0, "skill_count": 1.0})
        row_df = pd.DataFrame([row])[FEATURES]
        sal_with = float(pipeline.predict(row_df)[0])
        delta    = sal_with - baseline_sal

        fp  = FUTURE_PROOF_SCORES.get(skill, 70)
        cat = SKILL_CATEGORIES.get(skill, "Other")

        skill_str   = skill.replace("-", " ")
        mask        = df["skills"].str.lower().str.contains(skill_str, na=False, regex=False)
        avg_with    = int(df.loc[mask,  "salary_in_usd"].mean()) if mask.sum() > 5 else 0
        avg_without = int(df.loc[~mask, "salary_in_usd"].mean()) if (~mask).sum() > 5 else 0
        count       = int(mask.sum())

        results.append({
            "skill":               skill,
            "label":               skill.upper().replace("-", "-"),
            "category":            cat,
            "salary_delta":        round(delta, 0),
            "baseline_salary":     round(baseline_sal, 0),
            "salary_with":         round(sal_with, 0),
            "dataset_avg_with":    avg_with,
            "dataset_avg_without": avg_without,
            "dataset_count":       count,
            "future_proof":        fp,
            "fp_trend":            fp_trend(fp),
        })

    results.sort(key=lambda x: x["salary_delta"], reverse=True)
    return {
        "baseline_salary": round(baseline_sal, 0),
        "skills": results,
        "note": "Baseline: Mid-level Data Scientist, Tech industry, US, 5 yrs exp, no skills"
    }

SKILL_IMPACT = compute_skill_impact()
print("[*] Skill impact pre-computed")

# ─────────────────────────────────────────────
# Flask App
# ─────────────────────────────────────────────
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
CORS(app)

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(FRONTEND_DIR, path)

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "model": "salary_predictor", "r2": meta["r2"]})

@app.route("/api/stats")
def stats():
    return jsonify(STATS)

@app.route("/api/skill-impact")
def skill_impact():
    return jsonify(SKILL_IMPACT)

@app.route("/api/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json(force=True)

        raw_skills   = data.get("skills", "")
        lower_skills = raw_skills.lower() if isinstance(raw_skills, str) else ""
        skill_flags  = {s: int(s in lower_skills) for s in ALL_SKILLS}
        skill_count  = sum(skill_flags.values())

        exp_level    = data.get("experience_level", "MI")
        exp_ord_val  = exp_ord_map.get(exp_level, 1)
        comp_loc     = data.get("company_location", "US")
        loc_mult     = loc_multiplier.get(comp_loc, 0.75)
        certified    = 1 if str(data.get("certified", "No")).lower() == "yes" else 0
        remote_ratio = int(data.get("remote_ratio", 50))

        if remote_ratio == 0:    remote_bucket = "onsite"
        elif remote_ratio == 100: remote_bucket = "remote"
        else:                    remote_bucket = "hybrid"

        row = {
            "years_of_experience": float(data.get("years_of_experience", 3)),
            "remote_ratio":        float(remote_ratio),
            "skill_count":         float(skill_count),
            "exp_ord":             float(exp_ord_val),
            "loc_mult":            float(loc_mult),
            "certified_flag":      float(certified),
            **{s: float(v) for s, v in skill_flags.items()},
            "job_title":           data.get("job_title", "Data Scientist"),
            "job_level":           data.get("job_level", "Mid"),
            "experience_level":    exp_level,
            "education_level":     data.get("education_level", "Masters"),
            "company_industry":    data.get("company_industry", "Tech"),
            "company_size":        data.get("company_size", "M"),
            "company_location":    comp_loc,
            "employee_residence":  data.get("employee_residence", "US"),
            "remote_bucket":       remote_bucket,
        }

        input_df = pd.DataFrame([row])[FEATURES]
        salary   = float(pipeline.predict(input_df)[0])
        salary   = max(30000, salary)

        low  = salary * 0.88
        high = salary * 1.12

        if salary < 80000:
            bucket = "Low";  bucket_color = "#f59e0b"
        elif salary < 150000:
            bucket = "Mid";  bucket_color = "#06b6d4"
        else:
            bucket = "High"; bucket_color = "#10b981"

        # Percentile (simple lookup vs dataset)
        percentile = int(round((df["salary_in_usd"] < salary).mean() * 100))

        return jsonify({
            "salary": round(salary, 2),
            "salary_fmt": f"${salary:,.0f}",
            "range_low": round(low, 2),
            "range_high": round(high, 2),
            "range_fmt": f"${low:,.0f} – ${high:,.0f}",
            "bucket": bucket,
            "bucket_color": bucket_color,
            "percentile": percentile,
            "input_echo": data,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    print("[*] Starting Flask on http://localhost:5000")
    app.run(debug=True, port=5000, use_reloader=False)
