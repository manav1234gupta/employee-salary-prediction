import streamlit as st
import pandas as pd
import joblib

# ============================
# Load Full Pipeline (IMPORTANT)
# ============================
model = joblib.load("salary_predictor.joblib")

st.set_page_config(page_title="Salary Predictor", layout="centered")
st.title("💼 Salary Predictor (Regression)")
st.markdown("Enter employee features to predict the **Salary & Bucket**.")

# ============================
# Input Fields
# ============================
years_of_experience = st.number_input("Years of Experience", min_value=0, max_value=50, value=3)
remote_ratio = st.number_input("Remote Ratio (0–100)", min_value=0, max_value=100, value=50)

skills = st.text_input("Skills (comma-separated)", value="Python, SQL")

job_title = st.selectbox("Job Title", ["Data Scientist", "ML Engineer", "Software Engineer", "Analyst"])

job_level = st.selectbox("Job Level", ["Junior", "Mid", "Senior", "Lead"])

experience_level = st.selectbox("Experience Level", ["EN", "MI", "SE", "EX"])

education_level = st.selectbox("Education Level", ["High School", "Bachelors", "Masters", "PhD"])

company_industry = st.selectbox("Company Industry", ["Tech", "Finance", "Healthcare", "Retail"])

company_size = st.selectbox("Company Size", ["S", "M", "L"])

company_location = st.selectbox("Company Location", ["US", "IN", "UK", "CA"])

employee_residence = st.selectbox("Employee Residence", ["US", "IN", "UK", "CA"])

certified = st.selectbox("Certified", ["Yes", "No"])

# ============================
# Predict Button
# ============================
if st.button("🔍 Predict Salary"):
    
    # Create dataframe exactly like training
    input_df = pd.DataFrame({
        "years_of_experience": [years_of_experience],
        "remote_ratio": [remote_ratio],
        "skills": [skills],
        "job_title": [job_title],
        "job_level": [job_level],
        "experience_level": [experience_level],
        "education_level": [education_level],
        "company_industry": [company_industry],
        "company_size": [company_size],
        "company_location": [company_location],
        "employee_residence": [employee_residence],
        "certified": [certified]
    })

    # Predict directly using the pipeline
    salary = model.predict(input_df)[0]

    # Bucket classification
    if salary < 50000:
        bucket = "Low"
    elif salary < 100000:
        bucket = "Mid"
    else:
        bucket = "High"

    # Output
    st.success(f"💰 Predicted Salary: **${salary:,.2f} USD**")
    st.info(f"🧠 Salary Bucket: **{bucket}** 🎉")
