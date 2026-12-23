from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Student Grade Predictor", page_icon="🎓")
st.title("Student Grade Predictor")
st.write("Estimate a final mathematics grade using study time and previous grades.")

@st.cache_resource
def load_model():
    return joblib.load(Path(__file__).parent / "model.joblib")

model = load_model()

categories = {
    1: "Less than 2 hours per week",
    2: "2–5 hours per week",
    3: "5–10 hours per week",
    4: "More than 10 hours per week",
}

with st.form("prediction"):
    studytime = st.selectbox(
        "Weekly study time", list(categories), format_func=categories.get
    )
    g1 = st.number_input("First-period grade (out of 20)", 0, 20, 12)
    g2 = st.number_input("Second-period grade (out of 20)", 0, 20, 13)
    submitted = st.form_submit_button("Predict grade")

if submitted:
    student = pd.DataFrame({"studytime": [studytime], "G1": [g1], "G2": [g2]})
    prediction = model.predict(student)[0]
    st.metric("Estimated final grade", f"{prediction:.2f} / 20")
    st.caption("This is a model estimate, not a guaranteed grade.")
