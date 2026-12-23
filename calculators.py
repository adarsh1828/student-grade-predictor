import pandas as pd
import streamlit as st


def _numeric_table(frame, columns):
    result = frame.copy()
    for column in columns:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return result


def render_marks_and_gpa():
    st.subheader("Marks tally and semester GPA")
    st.write("Edit the subject rows below. Add or remove rows to match your semester.")
    scale = st.number_input(
        "Maximum grade points", min_value=1.0, max_value=100.0,
        value=10.0, step=1.0, key="point_scale",
    )
    mode = st.radio(
        "Grade points are",
        ["Calculated from marks", "Entered directly"],
        horizontal=True,
        key="points_mode",
    )

    if mode == "Calculated from marks":
        with st.expander("Edit your college's grading rules"):
            st.caption(
                "These are example thresholds. Replace them with your institution's rules. "
                "Each row applies from its minimum percentage upward."
            )
            bands = pd.DataFrame({
                "Minimum %": [90.0, 80.0, 70.0, 60.0, 50.0, 40.0, 0.0],
                "Grade points": [scale * p / 10 for p in [10, 9, 8, 7, 6, 5, 0]],
            })
            bands = st.data_editor(
                bands, hide_index=True, num_rows="dynamic",
                key=f"bands_{scale}",
                column_config={
                    "Minimum %": st.column_config.NumberColumn(min_value=0, max_value=100),
                    "Grade points": st.column_config.NumberColumn(min_value=0, max_value=scale),
                },
            )

        subjects = pd.DataFrame({
            "Subject": ["Mathematics", "Physics", "Programming"],
            "Marks": [78.0, 85.0, 69.0],
            "Out of": [100.0, 100.0, 100.0],
            "Credits": [4.0, 3.0, 4.0],
        })
        subjects = st.data_editor(
            subjects, hide_index=True, num_rows="dynamic", key="marks_subjects",
            column_config={
                "Marks": st.column_config.NumberColumn(min_value=0),
                "Out of": st.column_config.NumberColumn(min_value=0),
                "Credits": st.column_config.NumberColumn(min_value=0),
            },
        )
        subjects = _numeric_table(subjects, ["Marks", "Out of", "Credits"])
        if (
            subjects.empty or subjects[["Marks", "Out of"]].isna().any().any()
            or (subjects["Out of"] <= 0).any() or (subjects["Marks"] < 0).any()
            or (subjects["Marks"] > subjects["Out of"]).any()
        ):
            st.error("Enter valid marks and a positive maximum for every subject.")
            return
        total = subjects["Marks"].sum()
        maximum = subjects["Out of"].sum()
        a, b = st.columns(2)
        a.metric("Marks obtained", f"{total:g} / {maximum:g}")
        b.metric("Overall percentage", f"{total / maximum * 100:.2f}%")
        bands = _numeric_table(bands, ["Minimum %", "Grade points"])
        if (
            bands.empty or bands[["Minimum %", "Grade points"]].isna().any().any()
            or not bands["Minimum %"].between(0, 100).all()
            or not bands["Grade points"].between(0, scale).all()
            or bands["Minimum %"].duplicated().any()
            or not (bands["Minimum %"] == 0).any()
        ):
            st.error("Enter unique thresholds from 0 to 100, including 0, and valid grade points.")
            return
        if subjects["Credits"].isna().any() or (subjects["Credits"] <= 0).any():
            st.error("Enter positive credits for every subject to calculate GPA.")
            return
        subjects["Percentage"] = subjects["Marks"] / subjects["Out of"] * 100
        ordered = bands.sort_values("Minimum %", ascending=False)
        subjects["Grade points"] = [
            ordered.loc[ordered["Minimum %"] <= percent, "Grade points"].iloc[0]
            for percent in subjects["Percentage"]
        ]
        st.metric("Total credits", f"{subjects['Credits'].sum():g}")
    else:
        subjects = pd.DataFrame({
            "Subject": ["Mathematics", "Physics", "Programming"],
            "Grade points": [scale * 0.8, scale * 0.9, scale * 0.7],
            "Credits": [4.0, 3.0, 4.0],
        })
        subjects = st.data_editor(
            subjects, hide_index=True, num_rows="dynamic", key=f"point_subjects_{scale}",
            column_config={
                "Grade points": st.column_config.NumberColumn(min_value=0, max_value=scale),
                "Credits": st.column_config.NumberColumn(min_value=0),
            },
        )
        subjects = _numeric_table(subjects, ["Grade points", "Credits"])
        if (
            subjects.empty or subjects[["Grade points", "Credits"]].isna().any().any()
            or not subjects["Grade points"].between(0, scale).all()
            or (subjects["Credits"] <= 0).any()
        ):
            st.error("Enter grade points within the scale and positive credits for every subject.")
            return
        st.metric("Total credits", f"{subjects['Credits'].sum():g}")

    sgpa = (subjects["Grade points"] * subjects["Credits"]).sum() / subjects["Credits"].sum()
    st.metric("SGPA / GPA", f"{sgpa:.2f} / {scale:g}")
    st.caption("Credit-weighted average of subject grade points for this group of courses.")
    st.dataframe(subjects.round(2), hide_index=True, use_container_width=True)


def render_cgpa():
    st.subheader("Cumulative GPA")
    scale = float(st.session_state.get("point_scale", 10.0))
    st.write("Enter each semester's SGPA and total credits on the same grade-point scale.")
    st.caption(f"Current scale is 0–{scale:g}. Change it in Marks & GPA.")
    semesters = pd.DataFrame({
        "Semester": ["Semester 1", "Semester 2"],
        "SGPA": [scale * 0.75, scale * 0.8],
        "Credits": [20.0, 22.0],
    })
    semesters = st.data_editor(
        semesters, hide_index=True, num_rows="dynamic", key=f"semester_table_{scale}",
        column_config={
            "SGPA": st.column_config.NumberColumn(min_value=0, max_value=scale),
            "Credits": st.column_config.NumberColumn(min_value=0),
        },
    )
    semesters = _numeric_table(semesters, ["SGPA", "Credits"])
    if (
        semesters.empty or semesters[["SGPA", "Credits"]].isna().any().any()
        or not semesters["SGPA"].between(0, scale).all()
        or (semesters["Credits"] <= 0).any()
    ):
        st.error("Enter valid SGPA values and positive credits for every semester.")
        return
    credits = semesters["Credits"].sum()
    cgpa = (semesters["SGPA"] * semesters["Credits"]).sum() / credits
    a, b = st.columns(2)
    a.metric("CGPA", f"{cgpa:.2f} / {scale:g}")
    b.metric("Total credits", f"{credits:g}")
    st.caption("CGPA is weighted by semester credits. Use your institution's inclusion rules.")
