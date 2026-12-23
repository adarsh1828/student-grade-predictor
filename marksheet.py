from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
import streamlit as st
import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle,
)


def _register_fonts():
    if "MarksheetVera" not in pdfmetrics.getRegisteredFontNames():
        font_dir = Path(reportlab.__file__).parent / "fonts"
        pdfmetrics.registerFont(TTFont("MarksheetVera", str(font_dir / "Vera.ttf")))
        pdfmetrics.registerFont(TTFont("MarksheetVeraBold", str(font_dir / "VeraBd.ttf")))


def _supported_text(text):
    _register_fonts()
    glyphs = pdfmetrics.getFont("MarksheetVera").face.charToGlyph
    return all(char in "\n\r\t" or ord(char) in glyphs for char in str(text))


def calculate_summary(rows):
    data = rows.copy()
    data["Percentage"] = data["Marks"] / data["Out of"] * 100
    data["Weighted points"] = data["Grade points"] * data["Credits"]
    summaries = []
    for semester, group in data.groupby("Semester", sort=False):
        credits = group["Credits"].sum()
        summaries.append({
            "Semester": semester,
            "Marks": group["Marks"].sum(),
            "Out of": group["Out of"].sum(),
            "Credits": credits,
            "SGPA": group["Weighted points"].sum() / credits,
        })
    summary = pd.DataFrame(summaries)
    cgpa = data["Weighted points"].sum() / data["Credits"].sum()
    return data, summary, cgpa


def make_marksheet_pdf(name, institution, roll, data, summary, cgpa, scale, rule_text):
    _register_fonts()
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="Student Marksheet", author="Student Grade Toolkit",
    )
    ink = colors.HexColor("#17332f")
    green = colors.HexColor("#08796b")
    pale = colors.HexColor("#e7f2eb")
    line = colors.HexColor("#d5e2da")
    styles = getSampleStyleSheet()
    body = ParagraphStyle("MarkBody", parent=styles["Normal"], fontName="MarksheetVera",
                          fontSize=9, leading=13, textColor=ink)
    title = ParagraphStyle("MarkTitle", parent=body, fontName="MarksheetVeraBold",
                           fontSize=23, leading=28, textColor=green, spaceAfter=9)
    heading = ParagraphStyle("MarkHeading", parent=body, fontName="MarksheetVeraBold",
                             fontSize=13, leading=17, spaceBefore=12, spaceAfter=6)
    small = ParagraphStyle("MarkSmall", parent=body, fontSize=8, leading=11,
                           textColor=colors.HexColor("#536b66"))
    cell = ParagraphStyle("MarkCell", parent=body, fontSize=8, leading=11)
    header = ParagraphStyle("MarkHeader", parent=cell, fontName="MarksheetVeraBold",
                            textColor=colors.white)

    def para(value, style=body):
        return Paragraph(escape(str(value)).replace("\n", "<br/>"), style)

    story = [para("Student Marksheet", title), para("Academic results summary", small),
             Spacer(1, 10)]
    for label, value in [("Student", name), ("Institution", institution), ("Roll number", roll)]:
        if value:
            story.append(para(f"{label}: {value}"))
    story.extend([Spacer(1, 8), para("Overall results", heading)])
    total = data["Marks"].sum()
    maximum = data["Out of"].sum()
    story.append(para(
        f"Marks: {total:g} / {maximum:g}    Percentage: {total / maximum * 100:.2f}%"
    ))
    story.append(para(f"CGPA: {cgpa:.2f} / {scale:g}    Credits: {data['Credits'].sum():g}"))
    story.append(Spacer(1, 5))

    widths = [150, 55, 55, 60, 60, 66]
    for _, term in summary.iterrows():
        semester = term["Semester"]
        story.append(para(semester, heading))
        table_rows = [[para(x, header) for x in
                       ["Subject", "Marks", "Max", "Credits", "%", "Points"]]]
        for _, row in data[data["Semester"] == semester].iterrows():
            table_rows.append([
                para(row["Subject"], cell), para(f"{row['Marks']:g}", cell),
                para(f"{row['Out of']:g}", cell), para(f"{row['Credits']:g}", cell),
                para(f"{row['Percentage']:.2f}", cell), para(f"{row['Grade points']:.2f}", cell),
            ])
        table = LongTable(table_rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), green),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, pale]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, 0), 0.5, green),
            ("BOX", (0, 0), (-1, -1), 0.5, line),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(table)
        story.append(Spacer(1, 5))
        story.append(para(
            f"Semester total: {term['Marks']:g} / {term['Out of']:g}   "
            f"Credits: {term['Credits']:g}   SGPA: {term['SGPA']:.2f} / {scale:g}", small
        ))
    story.extend([Spacer(1, 10), para(rule_text, small)])

    def footer(canvas, document):
        canvas.setStrokeColor(line)
        canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
        canvas.setFont("MarksheetVera", 8)
        canvas.setFillColor(colors.HexColor("#536b66"))
        canvas.drawString(18 * mm, 9 * mm, "Unofficial academic summary")
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Page {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def render_marksheet():
    st.subheader("Marksheet generator")
    st.write("Enter subjects from one or more semesters, then download a PDF summary.")
    a, b = st.columns(2)
    name = a.text_input("Student name", max_chars=80, key="ms_name")
    institution = b.text_input("College / institution (optional)", max_chars=100, key="ms_college")
    roll = st.text_input("Roll number (optional)", max_chars=40, key="ms_roll")
    scale = st.number_input("Maximum grade points", min_value=1.0, max_value=100.0,
                            value=10.0, step=1.0, key="ms_scale")
    mode = st.radio("Grade points", ["Calculate from marks", "Enter grade points"],
                    horizontal=True, key="ms_mode")
    if mode == "Calculate from marks":
        with st.expander("Marksheet grading rules"):
            st.caption("Example rules. Edit these to match your college before generating a PDF.")
            bands = pd.DataFrame({
                "Minimum %": [90.0, 80.0, 70.0, 60.0, 50.0, 40.0, 0.0],
                "Grade points": [scale * p / 10 for p in [10, 9, 8, 7, 6, 5, 0]],
            })
            bands = st.data_editor(
                bands, hide_index=True, num_rows="dynamic", key=f"ms_bands_{scale}",
                column_config={
                    "Minimum %": st.column_config.NumberColumn(min_value=0, max_value=100),
                    "Grade points": st.column_config.NumberColumn(min_value=0, max_value=scale),
                },
            )
        bands = bands.apply(pd.to_numeric, errors="coerce")
        if (
            bands.empty or bands.isna().any().any()
            or not bands["Minimum %"].between(0, 100).all()
            or not bands["Grade points"].between(0, scale).all()
            or bands["Minimum %"].duplicated().any()
            or not (bands["Minimum %"] == 0).any()
        ):
            st.error("Use unique thresholds including 0%, and valid grade points.")
            return
    st.caption("Edit the sample rows. Add rows for more subjects or semesters.")
    rows = pd.DataFrame({
        "Semester": ["Semester 1", "Semester 1", "Semester 2", "Semester 2"],
        "Subject": ["Mathematics", "Physics", "Programming", "Statistics"],
        "Marks": [78.0, 85.0, 69.0, 74.0],
        "Out of": [100.0, 100.0, 100.0, 100.0],
        "Credits": [4.0, 3.0, 4.0, 3.0],
    })
    if mode == "Enter grade points":
        rows["Grade points"] = [scale * p / 10 for p in [8, 9, 7, 8]]
    rows = st.data_editor(
        rows, hide_index=True, num_rows="dynamic", key=f"ms_rows_{mode}_{scale}",
        column_config={
            "Marks": st.column_config.NumberColumn(min_value=0),
            "Out of": st.column_config.NumberColumn(min_value=0),
            "Credits": st.column_config.NumberColumn(min_value=0),
            "Grade points": st.column_config.NumberColumn(min_value=0, max_value=scale),
        },
    )
    for col in ["Semester", "Subject"]:
        rows[col] = rows[col].fillna("").astype(str).str.strip()
    numeric = ["Marks", "Out of", "Credits"]
    if mode == "Enter grade points":
        numeric.append("Grade points")
    for col in numeric:
        rows[col] = pd.to_numeric(rows[col], errors="coerce")
    if (
        rows.empty or rows[numeric].isna().any().any()
        or (rows["Semester"] == "").any() or (rows["Subject"] == "").any()
        or (rows["Out of"] <= 0).any() or (rows["Credits"] <= 0).any()
        or (rows["Marks"] < 0).any() or (rows["Marks"] > rows["Out of"]).any()
        or rows[numeric].isin([float("inf"), float("-inf")]).any().any()
    ):
        st.error("Fill every row with a semester, subject, valid marks, maximum and positive credits.")
        return
    if mode == "Calculate from marks":
        ordered = bands.sort_values("Minimum %", ascending=False)
        rows["Grade points"] = [
            ordered.loc[ordered["Minimum %"] <= percent, "Grade points"].iloc[0]
            for percent in rows["Marks"] / rows["Out of"] * 100
        ]
        rule_text = "Grade points calculated from the configured percentage thresholds."
    else:
        if not rows["Grade points"].between(0, scale).all():
            st.error("Grade points must be within the selected scale.")
            return
        rule_text = "Grade points entered by the user."

    data, summary, cgpa = calculate_summary(rows)
    a, b, c = st.columns(3)
    a.metric("Total marks", f"{data['Marks'].sum():g} / {data['Out of'].sum():g}")
    b.metric("Percentage", f"{data['Marks'].sum() / data['Out of'].sum() * 100:.2f}%")
    c.metric("CGPA", f"{cgpa:.2f} / {scale:g}")
    st.dataframe(summary.round(2), hide_index=True, use_container_width=True)
    st.caption("SGPA and CGPA use credit-weighted grade points. This is an unofficial summary.")
    if not name.strip():
        st.info("Enter the student name to enable the PDF download.")
        return
    texts = [name, institution, roll, *data["Semester"], *data["Subject"]]
    if not all(_supported_text(value) for value in texts):
        st.warning("The PDF font cannot display some characters. Use a Latin-script spelling for the PDF.")
        return
    pdf = make_marksheet_pdf(name.strip(), institution.strip(), roll.strip(),
                             data, summary, cgpa, scale, rule_text)
    st.download_button("Download marksheet PDF", pdf, file_name="student-marksheet.pdf",
                       mime="application/pdf", key="download_marksheet")
