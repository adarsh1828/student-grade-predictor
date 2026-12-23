from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from calculators import render_marks_and_gpa, render_cgpa
from marksheet import render_marksheet

st.set_page_config(
    page_title="Student Grade Predictor",
    page_icon="🎓",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #17332f;
        --muted: #536b66;
        --accent: #08796b;
        --paper: #f5f7f3;
    }
    [data-testid="stAppViewContainer"] { background: var(--paper); color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1180px; padding-top: 2.5rem; padding-bottom: 3rem;
    }
    h1, h2, h3, p, label { color: var(--ink); }
    .hero {
        display: flex; align-items: center; justify-content: space-between;
        gap: 24px; padding: 38px 40px; margin-bottom: 12px;
        border-radius: 25px; overflow: hidden;
        background: radial-gradient(ellipse at 90% 10%, #21695c 0%, transparent 43%),
                    linear-gradient(120deg, #102e2c, #16463d);
        box-shadow: 0 14px 32px #163e3220;
    }
    .hero-copy { max-width: 680px; }
    .eyebrow {
        color: #d4f49b; font-size: .73rem; font-weight: 750;
        letter-spacing: .16em; text-transform: uppercase;
    }
    .hero h1 {
        color: #fff; font-size: clamp(2rem, 4vw, 3.3rem);
        line-height: 1.08; letter-spacing: -.055em; margin: 12px 0;
    }
    .hero p { color: #d4e7df; font-size: 1.04rem; line-height: 1.55; margin: 0; }
    .hero-art {
        position: relative; flex: 0 0 165px; height: 116px;
        display: flex; align-items: end; justify-content: center; gap: 9px;
        padding: 15px 15px 13px; border: 1px solid #ffffff36;
        border-radius: 18px; background: #ffffff0b;
    }
    .hero-art i { display: block; width: 20px; border-radius: 5px 5px 2px 2px;
        background: linear-gradient(#d8f49c, #72c89a); }
    .facts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 2px 0 16px; }
    .fact {
        background: #fff; border: 1px solid #dce5db; border-radius: 16px;
        padding: 16px 18px;
    }
    .fact b { display: block; color: var(--ink); font-size: 1.45rem; letter-spacing: -.04em; }
    .fact span { color: var(--muted); font-size: .8rem; }
    .section-label {
        color: var(--accent); font-size: .72rem; font-weight: 750;
        text-transform: uppercase; letter-spacing: .13em; margin-bottom: 5px;
    }
    [data-testid="stForm"] {
        background: white; border: 1px solid #dce5db;
        border-radius: 21px; padding: 23px; box-shadow: 0 5px 18px #17332f08;
    }
    [data-testid="stForm"] button {
        background: var(--accent); color: white; border: 0;
        border-radius: 11px; font-weight: 650; min-height: 44px;
    }
    [data-testid="stForm"] button:hover { background: #056357; color: white; }
    [data-testid="stForm"] button p { color: white; }
    [data-baseweb="select"] > div, [data-testid="stNumberInputContainer"] {
        border-radius: 11px;
    }
    .result {
        border: 1px solid #c7dfd2; border-radius: 21px;
        background: linear-gradient(145deg, #e5f3e8, #f9fcf5);
        padding: 24px; min-height: 255px;
    }
    .result h2 { margin: 7px 0 8px; font-size: 1.5rem; letter-spacing: -.035em; }
    .result p { color: var(--muted); line-height: 1.5; font-size: .92rem; }
    .score { font-size: 3.3rem; font-weight: 750; line-height: 1.15;
        color: var(--accent); letter-spacing: -.07em; }
    .score small { font-size: 1.1rem; color: var(--muted); letter-spacing: 0; }
    .track { height: 12px; border-radius: 20px; background: #d1e3d6; overflow: hidden; margin: 16px 0 5px; }
    .fill { height: 100%; border-radius: inherit; background: linear-gradient(90deg, #08796b, #65ae7a); }
    .ticks { display: flex; justify-content: space-between; color: var(--muted); font-size: .75rem; }
    .note { border-left: 3px solid #7cae8c; padding: 4px 0 4px 13px; color: var(--muted); font-size: .88rem; }
    @media (max-width: 650px) {
        .hero { padding: 25px 22px; }
        .hero-art { display: none; }
        .facts { gap: 6px; }
        .fact { padding: 11px 8px; border-radius: 11px; }
        .fact b { font-size: 1.1rem; }
        .fact span { font-size: .68rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_model():
    return joblib.load(Path(__file__).parent / "model.joblib")


model = load_model()

st.markdown(
    """
    <div class="hero">
      <div class="hero-copy">
        <div class="eyebrow">Machine learning project</div>
        <h1>Student Grade Predictor</h1>
        <p>Predict a final grade, tally marks, and calculate semester or cumulative GPA.</p>
      </div>
      <div class="hero-art" aria-hidden="true">
        <i style="height:28%"></i><i style="height:42%"></i>
        <i style="height:57%"></i><i style="height:73%"></i><i style="height:92%"></i>
      </div>
    </div>
    <div class="facts">
      <div class="fact"><b>395</b><span>Student records</span></div>
      <div class="fact"><b>0–20</b><span>Grade scale</span></div>
      <div class="fact"><b>1.27</b><span>Test average error</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

prediction_tab, marks_tab, cgpa_tab, marksheet_tab = st.tabs(
    ["Predict grade", "Marks & GPA", "CGPA", "Marksheet PDF"]
)

with prediction_tab:
    categories = {
        1: "Less than 2 hours per week",
        2: "2–5 hours per week",
        3: "5–10 hours per week",
        4: "More than 10 hours per week",
    }

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        st.markdown('<div class="section-label">Student information</div>', unsafe_allow_html=True)
        with st.form("prediction"):
            st.subheader("Enter your details")
            studytime = st.selectbox(
                "Weekly study time",
                list(categories),
                index=3,
                format_func=categories.get,
            )
            grade_col1, grade_col2 = st.columns(2)
            with grade_col1:
                g1 = st.number_input("Winter Semester grade", min_value=0, max_value=20, value=12)
            with grade_col2:
                g2 = st.number_input("Summer Semester grade", min_value=0, max_value=20, value=13)
            st.caption("Enter grades on a 0–20 scale.")
            submitted = st.form_submit_button("Predict grade", use_container_width=True)

        if submitted:
            student = pd.DataFrame({"studytime": [studytime], "G1": [g1], "G2": [g2]})
            raw_grade = float(model.predict(student)[0])
            st.session_state["predicted_grade"] = max(0.0, min(20.0, raw_grade))
            st.session_state["grade_capped"] = not 0 <= raw_grade <= 20

    with right:
        st.markdown('<div class="section-label">Prediction result</div>', unsafe_allow_html=True)
        if "predicted_grade" in st.session_state:
            grade = st.session_state["predicted_grade"]
            st.markdown(
                f"""
                <div class="result">
                  <div class="section-label">Estimated final grade</div>
                  <div class="score">{grade:.2f} <small>/ 20</small></div>
                  <div class="track"><div class="fill" style="width:{grade * 5:.2f}%"></div></div>
                  <div class="ticks"><span>0</span><span>10</span><span>20</span></div>
                  <p>Update the details and select Predict grade to calculate another estimate.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.session_state.get("grade_capped"):
                st.caption("The model estimate was outside the grade scale and was limited to 0–20.")
        else:
            st.markdown(
                """
                <div class="result">
                  <div class="section-label">Ready when you are</div>
                  <h2>Your estimated grade</h2>
                  <p>Enter the student information and select <b>Predict grade</b> to see the result here.</p>
                  <div class="track"></div>
                  <div class="ticks"><span>0</span><span>10</span><span>20</span></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown(
            '<div class="note">This estimate uses a trained model. Actual grades can differ.</div>',
            unsafe_allow_html=True,
        )

    with st.expander("About the model and dataset"):
        st.write(
            "Linear regression uses study-time category and the first two period grades "
            "to estimate the final grade. On the held-out test split, the average absolute "
            "error was 1.27 grade points."
        )
        st.markdown(
            "Dataset: [UCI Student Performance](https://doi.org/10.24432/C5TG7T), "
            "Paulo Cortez, CC BY 4.0."
        )

with marks_tab:
    render_marks_and_gpa()

with cgpa_tab:
    render_cgpa()

with marksheet_tab:
    render_marksheet()
