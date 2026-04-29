import streamlit as st
import pandas as pd
import joblib
from datetime import datetime
import os
from fpdf import FPDF

# === Load trained pipeline ===
model = joblib.load("salary_predictor.joblib")   # Full pipeline

# === Page Setup ===
st.set_page_config(page_title="Salary Predictor", layout="centered")
st.title("💼 AI-Based Salary Prediction")
st.markdown("Enter employee information to predict **annual salary in USD**.")

# === Input Form ===
years_of_experience = st.slider("Years of Experience", 0, 30, 5)
remote_ratio = st.slider("Remote Work Ratio (%)", 0, 100, 50)

skills_list = ['python', 'sql', 'excel', 'aws', 'gcp', 'scikit', 'spark', 'tensorflow', 'pandas', 'learn', 'nlp']
selected_skills = st.multiselect("Technical Skills", skills_list)

job_title = st.selectbox("Job Title", ['Data Scientist', 'Data Engineer', 'ML Engineer', 'Product Manager'])
job_level = st.selectbox("Job Level", ['Mid', 'Senior', 'Lead'])
experience_level = st.selectbox("Experience Level", ['MI', 'SE', 'EX'])
education_level = st.selectbox("Education", ['Masters', 'PhD'])

company_industry = st.selectbox("Industry", ['Tech', 'Finance', 'Healthcare', 'Retail'])
company_size = st.selectbox("Company Size", ['S', 'M'])
company_location = st.selectbox("Company Location", ['US', 'IN', 'DE', 'GB'])
employee_residence = st.selectbox("Employee Residence", ['US', 'IN', 'DE', 'GB'])
certified = st.radio("Has Certifications?", ['Yes', 'No'])

# === Predict Button ===
if st.button("🔍 Predict Salary"):

    # Build a dataframe with raw columns ONLY
    df_input = pd.DataFrame([{
        "years_of_experience": years_of_experience,
        "remote_ratio": remote_ratio,
        "skills": ",".join(selected_skills),
        "job_title": job_title,
        "job_level": job_level,
        "experience_level": experience_level,
        "education_level": education_level,
        "company_industry": company_industry,
        "company_size": company_size,
        "company_location": company_location,
        "employee_residence": employee_residence,
        "certified": certified,
    }])

    # Predict using full pipeline
    predicted_salary = model.predict(df_input)[0]

    if predicted_salary < 50000:
        bucket = "Low"
    elif predicted_salary <= 100000:
        bucket = "Mid"
    else:
        bucket = "High"

    st.success(f"💰 Estimated Salary: **${predicted_salary:,.2f} USD**")
    st.info(f"📊 Salary Bucket: **{bucket}**")

    # === Save PDF report ===
    report_folder = "salary_reports"
    os.makedirs(report_folder, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = os.path.join(report_folder, f"salary_report_{timestamp}.pdf")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=14)
    pdf.set_title("AI Salary Prediction Report")

    pdf.cell(200, 10, "Salary Prediction Report", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", size=12)

    for key, value in df_input.iloc[0].items():
        pdf.cell(200, 10, f"{key}: {value}", ln=True)

    pdf.cell(200, 10, f"Predicted Salary: ${predicted_salary:,.2f}", ln=True)
    pdf.cell(200, 10, f"Salary Bucket: {bucket}", ln=True)

    pdf.output(pdf_path)

    st.success(f"📄 PDF report saved to: `{pdf_path}`")
    with open(pdf_path, "rb") as f:
        st.download_button("📥 Download PDF Report", data=f, file_name=os.path.basename(pdf_path), mime="application/pdf")
