
import io
import hashlib
import zipfile
import html

import streamlit as st
import plotly.express as px
import cv2
import easyocr
import numpy as np
import pandas as pd

from PIL import Image
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as PDFImage
)

from agentic_workflow import run_accessibility_workflow
from image_improvement_agent import generate_improved_image
from accessibility_score_agent import calculate_accessibility_score
from issue_summary_agent import generate_issue_summary
from chatbot_agent import ask_accessibility_assistant
from audit_database import (
    save_audit,
    get_audit_history
)

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="VisionAccess AI",
    page_icon="👁️",
    layout="wide"
)
st.markdown("""
<style>

/* Main headings */
h1, h2, h3 {
    color: #1F2937 !important;
    font-weight: 700 !important;
}

/* Normal text */
p, label, span, div {
    color: #374151;
}

/* Buttons */
.stButton > button {
    background-color: #2563EB !important;
    color: white !important;
    font-weight: 600 !important;
    border: none !important;
}

/* Metric labels and values */

[data-testid="stMetricLabel"] {
    color: #374151 !important;
}

[data-testid="stMetricValue"] {
    color: #111827 !important;
}
/* Fix text visibility inside green success boxes */
div[data-testid="stAlert"][data-baseweb="notification"] {
    color: #14532d !important;
}

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] strong {
    color: #14532d !important;
    font-weight: 600 !important;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. PROFESSIONAL UI STYLING
# ==========================================

st.markdown("""
<style>

/* Main application background */
.stApp {
    background-color: #f4f7fb;
}

/* Main content spacing */
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* Main headings */
h1, h2, h3 {
    color: #172554 !important;
    font-weight: 800 !important;
}

/* Paragraph and general text */
p, label {
    color: #334155;
}

/* Custom gradient header */
div[style*="linear-gradient"] {
    color: #ffffff !important;
}

div[style*="linear-gradient"] h1,
div[style*="linear-gradient"] h2,
div[style*="linear-gradient"] h3,
div[style*="linear-gradient"] p {
    color: #ffffff !important;
}

/* Dark summary and disclaimer panels */
div[style*="#1e293b"],
div[style*="#1E293B"],
div[style*="#1f2937"],
div[style*="#1F2937"] {
    color: #ffffff !important;
}

div[style*="#1e293b"] *,
div[style*="#1E293B"] *,
div[style*="#1f2937"] *,
div[style*="#1F2937"] * {
    color: #ffffff !important;
}

/* Accessible information, success, warning and error messages */
div[data-testid="stAlert"] {
    color: #172554 !important;
}

div[data-testid="stAlert"] * {
    color: #172554 !important;
}

/* Keep alert text readable against Streamlit's light alert backgrounds */
div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] li {
    color: #172554 !important;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
    color: #172554 !important;
}

/* Buttons */
.stButton > button {
    background-color: #2563eb !important;
    color: white !important;
    border-radius: 8px;
    border: none;
    padding: 8px 18px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #1d4ed8 !important;
    color: white !important;
}

/* Download buttons: keep labels readable on dark/light themes */
div[data-testid="stDownloadButton"] button {
    background-color: #2563eb !important;
    color: #ffffff !important;
    border: 1px solid #1d4ed8 !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
div[data-testid="stDownloadButton"] button *,
div[data-testid="stDownloadButton"] button p,
div[data-testid="stDownloadButton"] button span {
    color: #ffffff !important;
    opacity: 1 !important;
}
div[data-testid="stDownloadButton"] button:hover {
    background-color: #1d4ed8 !important;
    color: #ffffff !important;
}
div[data-testid="stDownloadButton"] button:focus {
    outline: 3px solid #f59e0b !important;
    outline-offset: 2px !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    font-weight: 600;
    color: #334155 !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #eaf0f8;
}

/* Dividers */
hr {
    border-color: #dbe3ef;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 2. SESSION STATE
# ==========================================

if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None

if "resized_image" not in st.session_state:
    st.session_state.resized_image = None

if "uploaded_image_hash" not in st.session_state:
    st.session_state.uploaded_image_hash = None

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

if "audit_history" not in st.session_state:
    st.session_state.audit_history = []

if "pending_chat_question" not in st.session_state:
    st.session_state.pending_chat_question = None
if "current_audit_id" not in st.session_state:
    st.session_state.current_audit_id = None

# ==========================================
# 3. DASHBOARD HEADER
# ==========================================

st.html("""
<div style="
    background: linear-gradient(120deg, #172554, #2563eb);
    padding: 30px;
    border-radius: 16px;
    margin-bottom: 20px;
">
    <h1 style="
        color: #ffffff !important;
        margin-bottom: 8px;
        font-weight: 800;
    ">
        👁️ VisionAccess AI
    </h1>

    <h3 style="
        color: #ffffff !important;
        font-weight: 700;
    ">
        AI-Powered Visual Accessibility Auditor
    </h3>

    <p style="
        color: #ffffff !important;
        font-size: 16px;
    ">
        Analyze website screenshots, detect potential
        accessibility issues, and generate intelligent
        recommendations using specialized AI agents.
    </p>
</div>
""")

st.divider()



# ==========================================
# 4. LOAD OCR MODEL
# ==========================================

@st.cache_resource
def load_ocr_reader():

    return easyocr.Reader(
        ["en"],
        gpu=False,
        verbose=False
    )    


# ==========================================
# 5. HELPER FUNCTIONS
# ==========================================

def create_dataframe(data, columns=None):

    if data:
        return pd.DataFrame(data)

    return pd.DataFrame(columns=columns or [])


def create_csv_zip(export_files):

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(
        zip_buffer,
        "w",
        zipfile.ZIP_DEFLATED
    ) as zip_file:

        for filename, content in export_files.items():

            if isinstance(content, str):
                content = content.encode("utf-8")

            zip_file.writestr(
                filename,
                content
            )

    return zip_buffer.getvalue()


def create_annotated_image(image, results):

    annotated = image.copy()

    for box, detected_text, confidence in results:

        points = np.array(
            box,
            dtype=np.int32
        )

        cv2.polylines(
            annotated,
            [points],
            isClosed=True,
            color=(0, 255, 0),
            thickness=2
        )

    return annotated


def get_image_bytes(image, format="PNG"):

    buffer = io.BytesIO()

    if isinstance(image, np.ndarray):

        image = Image.fromarray(
            image.astype(np.uint8)
        )

    if image.mode not in ("RGB", "RGBA"):

        image = image.convert("RGB")

    image.save(
        buffer,
        format=format
    )

    return buffer.getvalue()


def dataframe_to_pdf_table(dataframe):

    if dataframe is None or dataframe.empty:

        return Paragraph(
            "No findings available.",
            getSampleStyleSheet()["Normal"]
        )

    styles = getSampleStyleSheet()

    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontSize=7,
        leading=9,
        wordWrap="CJK"
    )

    header_style = ParagraphStyle(
        "TableHeader",
        parent=cell_style,
        textColor=colors.white,
        fontName="Helvetica-Bold"
    )

    table_data = []

    headers = [
        Paragraph(
            html.escape(str(column)),
            header_style
        )
        for column in dataframe.columns
    ]

    table_data.append(headers)

    for _, row in dataframe.iterrows():

        formatted_row = []

        for value in row:

            text = html.escape(str(value))

            formatted_row.append(
                Paragraph(
                    text,
                    cell_style
                )
            )

        table_data.append(formatted_row)

    available_width = 7.0 * inch

    column_width = available_width / max(
        len(dataframe.columns),
        1
    )

    table = Table(
        table_data,
        colWidths=[
            column_width
        ] * len(dataframe.columns),
        repeatRows=1,
        hAlign="LEFT"
    )

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263B5E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#F2F5F9")
            ])
        ])
    )

    return table


def create_pdf_report(
    score,
    status,
    issue_summary,
    results,
    contrast_df,
    layout_df,
    explanation_df,
    severity_df,
    recommendation_df,
    improvement_df,
    qa_df,
    audit_insights_df,
    report_df,
    average_confidence,
    retry_count,
    annotated_image_bytes
):

    pdf_buffer = io.BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.7 * inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=22,
        leading=28,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#263B5E"),
        spaceAfter=12
    )

    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#263B5E"),
        spaceBefore=15,
        spaceAfter=8
    )

    normal_style = styles["BodyText"]

    story = []

    story.append(
        Paragraph(
            "VISIONACCESS AI",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Visual Accessibility Audit Report",
            styles["Heading2"]
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "This report summarizes preliminary screenshot-based "
            "accessibility analysis results.",
            normal_style
        )
    )

    story.append(Spacer(1, 15))

    # SCORE SUMMARY

    story.append(
        Paragraph(
            "1. Accessibility Score Summary",
            heading_style
        )
    )

    score_data = [
        ["Metric", "Result"],
        ["Accessibility Score", f"{score}/100"],
        ["Score Status", str(status)],
        ["Total Text Regions", str(len(results))],
        ["Average OCR Confidence", f"{average_confidence:.2f}"],
        ["OCR Attempts", str(retry_count + 1)],
        ["High Priority Issues", str(issue_summary["High Priority"])],
        ["Medium Priority Issues", str(issue_summary["Medium Priority"])],
        ["Layout Issues", str(issue_summary["Layout Issues"])],
        ["Total Issues", str(issue_summary["Total Issues"])]
    ]

    score_table = Table(
        score_data,
        colWidths=[3.2 * inch, 3.2 * inch]
    )

    score_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263B5E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#F2F5F9")
            ]),
            ("PADDING", (0, 0), (-1, -1), 7)
        ])
    )

    story.append(score_table)

    # ANNOTATED SCREENSHOT

    story.append(
        Paragraph(
            "2. OCR Detection Screenshot",
            heading_style
        )
    )

    screenshot_buffer = io.BytesIO(
        annotated_image_bytes
    )

    screenshot = PDFImage(
        screenshot_buffer,
        width=6.5 * inch,
        height=4.5 * inch,
        kind="proportional"
    )

    story.append(screenshot)

    # DATA SECTIONS

    sections = [
        ("3. Contrast Analysis", contrast_df),
        ("4. Layout Analysis", layout_df),
        ("5. AI Explanations", explanation_df),
        ("6. Severity Classification", severity_df),
        ("7. Accessibility Recommendations", recommendation_df),
        ("8. Accessibility Improvements", improvement_df),
        ("9. Quality Assurance", qa_df),
        ("10. AI Audit Insights", audit_insights_df),
        ("11. Final Audit Report", report_df)
    ]

    for heading, dataframe in sections:

        story.append(
            Paragraph(
                heading,
                heading_style
            )
        )

        story.append(
            dataframe_to_pdf_table(dataframe)
        )

        story.append(Spacer(1, 10))

    # DISCLAIMER

    story.append(
        Paragraph(
            "Important Disclaimer",
            heading_style
        )
    )

    story.append(
        Paragraph(
            "This tool provides preliminary screenshot-based "
            "accessibility estimates. It does not verify complete "
            "WCAG compliance, keyboard accessibility, semantic HTML, "
            "screen-reader behaviour or focus order. Contrast values "
            "are heuristic estimates and should be manually verified.",
            normal_style
        )
    )

    # PAGE NUMBERS

    def add_page_number(canvas, doc):

        canvas.saveState()

        canvas.setFont(
            "Helvetica",
            8
        )

        canvas.setFillColor(
            colors.grey
        )

        canvas.drawString(
            0.7 * inch,
            0.4 * inch,
            "VisionAccess AI - Accessibility Audit"
        )

        canvas.drawRightString(
            7.8 * inch,
            0.4 * inch,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )

    return pdf_buffer.getvalue()


def create_combined_report(
    ocr_df,
    contrast_df,
    layout_df,
    explanation_df,
    severity_df,
    recommendation_df,
    improvement_df,
    qa_df,
    audit_insights_df,
    report_df
):

    sections = [
        ("OCR ANALYSIS", ocr_df),
        ("CONTRAST ANALYSIS", contrast_df),
        ("LAYOUT ANALYSIS", layout_df),
        ("AI EXPLANATIONS", explanation_df),
        ("SEVERITY CLASSIFICATION", severity_df),
        ("ACCESSIBILITY RECOMMENDATIONS", recommendation_df),
        ("ACCESSIBILITY IMPROVEMENTS", improvement_df),
        ("QUALITY ASSURANCE", qa_df),
        ("AI AUDIT INSIGHTS", audit_insights_df),
        ("FINAL AUDIT REPORT", report_df)
    ]

    report = (
        "VISIONACCESS AI - COMPLETE ACCESSIBILITY REPORT\n\n"
    )

    for heading, dataframe in sections:

        report += f"\n{heading}\n"

        report += dataframe.to_csv(
            index=False
        )

        report += "\n"

    return report


# ==========================================
# 5A. AUDIT HISTORY SNAPSHOT
# ==========================================

def create_audit_snapshot(workflow_result):

    score_result = calculate_accessibility_score(
        workflow_result["contrast_findings"],
        workflow_result["layout_findings"]
    )

    summary = generate_issue_summary(
        workflow_result["contrast_findings"],
        workflow_result["layout_findings"]
    )

    return {
        "Date": datetime.now().strftime("%d-%m-%Y %I:%M %p"),
        "Score": score_result["Score"],
        "Status": score_result["Status"],
        "Text Regions": len(workflow_result["ocr_results"]),
        "Contrast Findings": len(workflow_result["contrast_findings"]),
        "Layout Issues": len(workflow_result["layout_findings"]),
        "High Priority": summary["High Priority"],
        "Medium Priority": summary["Medium Priority"],
        "Total Issues": summary["Total Issues"]
    }



# ==========================================
# 5B. AUDIT MODE
# ==========================================

from upgrade_features import (
    render_website_audit,
    render_upgrade_studio
)

audit_mode = st.radio(
    "Choose audit mode",
    ["Screenshot Audit", "Website URL Audit"],
    horizontal=True,
    key="visionaccess_audit_mode"
)

if audit_mode == "Website URL Audit":
    render_website_audit()
    st.stop()

# ==========================================
# 6. IMAGE UPLOAD
# ==========================================

uploaded_file = st.file_uploader(
    "Upload your website screenshot",
    type=["png", "jpg", "jpeg"],
    key="uploaded_file"
)

if uploaded_file is None:

    st.info(
        "Upload a PNG or JPG screenshot to begin Screenshot Audit, or choose Website URL Audit above."
    )

    st.stop()


try:

    image = Image.open(
        uploaded_file
    ).convert("RGB")

except Exception as error:

    st.error(
        f"Unable to open image: {error}"
    )

    st.stop()


current_hash = hashlib.sha256(
    uploaded_file.getvalue()
).hexdigest()


# Preserve the previous audit before clearing results
# when the user uploads a different screenshot.

if current_hash != st.session_state.uploaded_image_hash:

    st.session_state.analysis_result = None
    st.session_state.resized_image = None
    st.session_state.chat_messages = []
    st.session_state.pending_chat_question = None
    st.session_state.current_audit_id = None

    st.session_state.uploaded_image_hash = current_hash



# ==========================================
# 7. IMAGE PREVIEW AND RESET
# ==========================================

col1, col2 = st.columns([4, 1])

with col1:

    st.success(
        "Image uploaded successfully!"
    )

with col2:

    if st.button("Clear Analysis"):

        st.session_state.analysis_result = None

        st.session_state.resized_image = None

        st.session_state.chat_messages = []

        st.session_state.pending_chat_question = None

        st.rerun()


st.image(
    image,
    caption="Uploaded Website Screenshot",
    use_container_width=True
)

col1, col2 = st.columns(2)

with col1:

    st.metric(
        "Image Width",
        f"{image.width} px"
    )

with col2:

    st.metric(
        "Image Height",
        f"{image.height} px"
    )

st.divider()


# ==========================================
# 8. SCREENSHOT IMPROVEMENT GENERATOR
# ==========================================

st.header("Screenshot Improvement Generator")

if st.button("Generate Improved Screenshot"):

    try:

        with st.spinner(
            "Improving screenshot..."
        ):

            improved_image = generate_improved_image(
                image.copy()
            )

        st.success(
            "Improved screenshot generated successfully!"
        )

        col1, col2 = st.columns(2)

        with col1:

            st.subheader("Original Screenshot")

            st.image(
                image,
                width="stretch"
            )

        with col2:

            st.subheader("Improved Screenshot")

            st.image(
                improved_image,
                width="stretch"
            )

        st.download_button(
            "Download Improved Screenshot",
            data=get_image_bytes(improved_image),
            file_name="improved_screenshot.png",
            mime="image/png"
        )

    except Exception as error:

        st.error(
            f"Image improvement failed: {error}"
        )

st.divider()


# ==========================================
# 9. ACCESSIBILITY ANALYSIS
# ==========================================

if st.button(
    "Start Accessibility Analysis",
    type="primary"
):

    try:

        # Save the previous completed audit.
        # For a different image, the previous result
        # has already been archived and cleared above.
        # This block handles rerunning the same image.

        

        progress_bar = st.progress(
            0,
            text="Preparing accessibility analysis..."
        )

        with st.spinner(
            "Running the accessibility workflow..."
        ):

            # STEP 1: LOAD OCR

            reader = load_ocr_reader()

            progress_bar.progress(
                15,
                text="OCR model loaded."
            )

            # STEP 2: PREPARE IMAGE

            image_array = np.array(image)

            height, width = image_array.shape[:2]

            scale = min(
                1200 / width,
                1200 / height,
                1.0
            )

            new_width = max(
                1,
                int(width * scale)
            )

            new_height = max(
                1,
                int(height * scale)
            )

            resized_image = cv2.resize(
                image_array,
                (new_width, new_height),
                interpolation=cv2.INTER_AREA
            )

            del image_array

            progress_bar.progress(
                35,
                text="Image preparation completed."
            )

            # STEP 3: RUN AGENTIC WORKFLOW

            progress_bar.progress(
                45,
                text="Running the 12-agent accessibility workflow..."
            )

            workflow_result = run_accessibility_workflow(
                resized_image,
                reader
            )

            progress_bar.progress(
                85,
                text="Validating workflow results..."
            )

            # STEP 4: VALIDATE RESULTS

            required_keys = [
                "ocr_results",
                "layout_findings",
                "contrast_findings",
                "explanation_findings",
                "severity_findings",
                "recommendation_findings",
                "improvement_findings",
                "qa_result",
                "audit_insights",
                "final_report",
                "export_files",
                "average_confidence",
                "retry_count"
            ]

            missing_keys = [
                key for key in required_keys
                if key not in workflow_result
            ]

            if missing_keys:

                raise ValueError(
                    "Missing workflow results: "
                    + ", ".join(missing_keys)
                )

            # STEP 5: SAVE RESULTS

           

            st.session_state.analysis_result = workflow_result

            st.session_state.resized_image = resized_image

            st.session_state.chat_messages = []

            st.session_state.pending_chat_question = None


            # STEP 6: SAVE AUDIT PERMANENTLY

            try:

                audit_snapshot = create_audit_snapshot(
                    workflow_result
                )

                audit_id = save_audit(
                    snapshot=audit_snapshot,
                    image_name=uploaded_file.name,
                    image_hash=current_hash
                )

                st.session_state.current_audit_id = audit_id

                st.success(
                    f"Audit permanently saved! Database ID: {audit_id}"
                )

            except Exception as database_error:

                st.warning(
                    f"Analysis completed, but database saving failed: "
                    f"{database_error}"
                )


            

            progress_bar.progress(
                100,
                text="Accessibility analysis completed!"
            )

        st.success(
            "Accessibility analysis completed successfully!"
        )

    except Exception as error:

        st.error(
            f"Accessibility analysis failed: {error}"
        )

        st.info(
            "Check your agent files, dependencies and workflow configuration."
        )


# ==========================================
# 10. DISPLAY ANALYSIS RESULTS
# ==========================================

workflow_result = st.session_state.analysis_result

if workflow_result is None:

    st.info(
        "Click Start Accessibility Analysis to view the results."
    )

    st.stop()


# ==========================================
# 11. EXTRACT RESULTS
# ==========================================

results = workflow_result["ocr_results"]

layout_findings = workflow_result["layout_findings"]

contrast_findings = workflow_result["contrast_findings"]

explanation_findings = workflow_result["explanation_findings"]

severity_findings = workflow_result["severity_findings"]

recommendation_findings = workflow_result["recommendation_findings"]

improvement_findings = workflow_result["improvement_findings"]

qa_result = workflow_result["qa_result"]

audit_insights = workflow_result["audit_insights"]

final_report = workflow_result["final_report"]

export_files = workflow_result["export_files"]

average_confidence = workflow_result["average_confidence"]

retry_count = workflow_result["retry_count"]


# ==========================================
# 12. ACCESSIBILITY SCORE AND SUMMARY
# ==========================================

accessibility_score = calculate_accessibility_score(
    contrast_findings,
    layout_findings
)

issue_summary = generate_issue_summary(
    contrast_findings,
    layout_findings
)

score = accessibility_score["Score"]

status = accessibility_score["Status"]


# ==========================================
# 13. CREATE DATAFRAMES
# ==========================================

ocr_df = pd.DataFrame([
    {
        "Extracted Text": detected_text,
        "OCR Confidence": round(
            float(confidence),
            3
        )
    }
    for box, detected_text, confidence in results
])

contrast_df = create_dataframe(
    contrast_findings
)

layout_df = create_dataframe(
    layout_findings
)

explanation_df = create_dataframe(
    explanation_findings
)

severity_df = create_dataframe(
    severity_findings
)

recommendation_df = create_dataframe(
    recommendation_findings
)

improvement_df = create_dataframe(
    improvement_findings
)

qa_findings = qa_result.get(
    "QA Findings",
    []
)

qa_df = create_dataframe(
    qa_findings
)

audit_insights_df = create_dataframe(
    audit_insights
)

report_df = pd.DataFrame(
    list(final_report.items()),
    columns=["Metric", "Result"]
)


# ==========================================
# 14. CREATE ANNOTATED SCREENSHOT
# ==========================================

annotated_image = create_annotated_image(
    st.session_state.resized_image,
    results
)

annotated_image_bytes = get_image_bytes(
    annotated_image
)


# ==========================================
# 15. CREATE PDF REPORT
# ==========================================

try:

    pdf_report = create_pdf_report(
        score,
        status,
        issue_summary,
        results,
        contrast_df,
        layout_df,
        explanation_df,
        severity_df,
        recommendation_df,
        improvement_df,
        qa_df,
        audit_insights_df,
        report_df,
        average_confidence,
        retry_count,
        annotated_image_bytes
    )

    pdf_error = None

except Exception as error:

    pdf_report = None

    pdf_error = str(error)


# ==========================================
# 16. DASHBOARD TABS
# ==========================================

tabs = st.tabs(
    [
        "Overview",
        "OCR Analysis",
        "Contrast & Layout",
        "AI Explanations",
        "Severity",
        "Recommendations",
        "Improvements & QA",
        "Audit & Reports",
        "Downloads",
        "AI Chatbot",
        "Audit History",
        "Upgrade Studio"
    
    ],
    key="main_dashboard_tabs",
    on_change="rerun"
)


# ==========================================
# TAB 1 - OVERVIEW
# ==========================================

with tabs[0]:

    st.header("Accessibility Overview")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Accessibility Score",
            f"{score}/100"
        )

    with col2:

        st.metric(
            "Score Status",
            status
        )

    with col3:

        st.metric(
            "Text Regions",
            len(results)
        )

    gauge_fig = px.pie(
        names=["Score", "Remaining"],
        values=[
            score,
            max(0, 100 - score)
        ],
        hole=0.75,
        title="Accessibility Score"
    )

    gauge_fig.update_traces(
        textinfo="none"
    )

    gauge_fig.add_annotation(
        text=f"{score}/100",
        x=0.5,
        y=0.5,
        font_size=28,
        showarrow=False
    )

    gauge_fig.update_layout(
        showlegend=False,
        height=300
    )

    st.plotly_chart(
        gauge_fig,
        width="stretch"
    )

    st.caption(
        "Preliminary screenshot-based heuristic score. "
        "Not an official WCAG compliance score."
    )

    st.divider()

    # ISSUE SUMMARY

    st.subheader("Accessibility Issue Summary")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "High Priority",
            issue_summary["High Priority"]
        )

    with col2:

        st.metric(
            "Medium Priority",
            issue_summary["Medium Priority"]
        )

    with col3:

        st.metric(
            "Layout Issues",
            issue_summary["Layout Issues"]
        )

    with col4:

        st.metric(
            "Total Issues",
            issue_summary["Total Issues"]
        )

    # EXECUTIVE SUMMARY

    st.divider()

    st.subheader("📋 Executive Audit Summary")

    if score >= 80:

        score_message = (
            "The preliminary heuristic score is relatively high. "
            "Review the remaining findings before making changes."
        )

    elif score >= 50:

        score_message = (
            "Several areas may need accessibility improvements."
        )

    else:

        score_message = (
            "The detected issues deserve careful review."
        )

    st.info(
        f"{score_message}\n\n"
        f"Detected {len(results)} text regions, "
        f"{len(contrast_findings)} contrast findings, "
        f"{len(layout_findings)} possible layout issues, "
        f"and {len(recommendation_findings)} recommendations."
    )

    # HIGH PRIORITY ISSUE TRACKING

    st.divider()

    st.subheader("🚨 High-Priority Issue Tracking")

    if (
        not severity_df.empty
        and "Severity" in severity_df.columns
    ):

        high_priority_df = severity_df[
            severity_df["Severity"]
            .astype(str)
            .str.contains(
                "high|critical",
                case=False,
                na=False
            )
        ]

        if not high_priority_df.empty:

            st.warning(
                f"{len(high_priority_df)} high/critical findings need review."
            )

            st.dataframe(
                high_priority_df.head(10),
                width="stretch",
                hide_index=True
            )

        else:

            st.success(
                "No high or critical severity findings were classified."
            )

    else:

        st.info(
            "Severity information is not available."
        )

    # AGENTIC WORKFLOW SUMMARY

    st.divider()

    st.subheader("Agentic Workflow Summary")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "OCR Attempts",
            retry_count + 1
        )

    with col2:

        st.metric(
            "Average OCR Confidence",
            f"{average_confidence:.2f}"
        )

    with col3:

        st.metric(
            "Text Regions Detected",
            len(results)
        )

    # ANALYSIS SUMMARY TABLE

    st.divider()

    summary_df = pd.DataFrame({
        "Metric": [
            "OCR Text Regions",
            "Contrast Findings",
            "Layout Issues",
            "Recommendations",
            "QA Issues"
        ],
        "Count": [
            len(results),
            len(contrast_findings),
            len(layout_findings),
            len(recommendation_findings),
            qa_result.get("Total QA Issues", 0)
        ]
    })

    st.subheader("Analysis Summary")

    st.dataframe(
        summary_df,
        width="stretch",
        hide_index=True
    )

    summary_chart = px.bar(
        summary_df,
        x="Metric",
        y="Count",
        text="Count",
        title="Accessibility Analysis Summary"
    )

    st.plotly_chart(
        summary_chart,
        width="stretch"
    )


# ==========================================
# TAB 2 - OCR ANALYSIS
# ==========================================

with tabs[1]:

    st.header("OCR Analysis Results")

    if results:

        st.dataframe(
            ocr_df,
            width="stretch",
            hide_index=True
        )

        st.divider()

        st.subheader("Visual OCR Detection")

        st.image(
            annotated_image,
            caption="Green boxes highlight OCR-detected text regions",
            width="stretch"
        )

        st.download_button(
            "Download Annotated Screenshot",
            data=annotated_image_bytes,
            file_name="visionaccess_annotated_screenshot.png",
            mime="image/png",
            key="download_annotated_screenshot"
        )

        st.divider()

        st.subheader("OCR Confidence Analytics")

        confidence_values = [
            float(confidence)
            for box, text, confidence in results
        ]

        confidence_df = pd.DataFrame({
            "OCR Confidence": confidence_values
        })

        confidence_fig = px.histogram(
            confidence_df,
            x="OCR Confidence",
            nbins=10,
            title="OCR Confidence Distribution"
        )

        st.plotly_chart(
            confidence_fig,
            width="stretch"
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Average",
                f"{np.mean(confidence_values):.2f}"
            )

        with col2:

            st.metric(
                "Highest",
                f"{max(confidence_values):.2f}"
            )

        with col3:

            st.metric(
                "Lowest",
                f"{min(confidence_values):.2f}"
            )

    else:

        st.info(
            "No readable text detected."
        )


# ==========================================
# TAB 3 - CONTRAST AND LAYOUT
# ==========================================

with tabs[2]:

    st.header("Contrast Analysis")

    if contrast_findings:

        st.dataframe(
            contrast_df,
            width="stretch",
            hide_index=True
        )

    else:

        st.info(
            "No contrast findings available."
        )

    st.caption(
        "Contrast values are heuristic estimates from screenshot pixels, "
        "not verified WCAG measurements."
    )

    st.divider()

    st.header("Layout Analysis")

    if layout_findings:

        st.dataframe(
            layout_df,
            width="stretch",
            hide_index=True
        )

    else:

        st.success(
            "No potential text overlap detected."
        )


# ==========================================
# TAB 4 - AI EXPLANATIONS
# ==========================================

with tabs[3]:

    st.header(
        "AI Explanation of Accessibility Issues"
    )

    if explanation_findings:

        for index, finding in enumerate(
            explanation_findings,
            start=1
        ):

            with st.expander(
                f"Issue {index}: "
                f"{finding.get('Category', 'General')}"
            ):

                st.write(
                    "**Detected Issue:**",
                    finding.get(
                        "Issue",
                        "Not available"
                    )
                )

                st.write(
                    "**Affected Text:**",
                    finding.get(
                        "Affected Text",
                        "Not available"
                    )
                )

                st.info(
                    finding.get(
                        "Explanation",
                        "Not available"
                    )
                )

                st.caption(
                    str(
                        finding.get(
                            "Technical Details",
                            "Not available"
                        )
                    )
                )

    else:

        st.success(
            "No potential issues identified."
        )


# ==========================================
# TAB 5 - SEVERITY
# ==========================================

with tabs[4]:

    st.header("Severity Classification")

    if severity_findings:

        st.dataframe(
            severity_df,
            width="stretch",
            hide_index=True
        )

        st.divider()

        st.subheader(
            "Visual Severity Indicators"
        )

        if "Severity" in severity_df.columns:

            severity_counts = (
                severity_df["Severity"]
                .value_counts()
            )

            for severity, count in severity_counts.items():

                severity_name = str(
                    severity
                ).lower()

                if (
                    "high" in severity_name
                    or "critical" in severity_name
                ):

                    st.error(
                        f"🔴 {severity}: {count} finding(s)"
                    )

                elif "medium" in severity_name:

                    st.warning(
                        f"🟠 {severity}: {count} finding(s)"
                    )

                else:

                    st.info(
                        f"🔵 {severity}: {count} finding(s)"
                    )

            severity_chart_df = (
                severity_counts
                .reset_index()
            )

            severity_chart_df.columns = [
                "Severity",
                "Count"
            ]

            severity_fig = px.pie(
                severity_chart_df,
                names="Severity",
                values="Count",
                title="Severity Distribution",
                hole=0.4
            )

            st.plotly_chart(
                severity_fig,
                width="stretch"
            )

            st.divider()

            st.subheader(
                "Filter Issues by Severity"
            )

            available_severities = [
                "All",
                *severity_df["Severity"]
                .dropna()
                .unique()
                .tolist()
            ]

            selected_severity = st.selectbox(
                "Select severity",
                available_severities,
                key="severity_filter"
            )

            if selected_severity == "All":

                filtered_issues = severity_df

            else:

                filtered_issues = severity_df[
                    severity_df["Severity"] == selected_severity
                ]

            st.write(
                f"Showing {len(filtered_issues)} issue(s)"
            )

            st.dataframe(
                filtered_issues,
                width="stretch",
                hide_index=True
            )

    else:

        st.info(
            "No severity findings available."
        )


# ==========================================
# TAB 6 - RECOMMENDATIONS
# ==========================================

with tabs[5]:

    st.header(
        "Accessibility Recommendations"
    )

    if recommendation_findings:

        st.dataframe(
            recommendation_df,
            width="stretch",
            hide_index=True
        )

        st.divider()

        st.subheader(
            "Recommendations by Category"
        )

        recommendation_categories = {}

        for item in recommendation_findings:

            category = item.get(
                "Category",
                "General"
            )

            recommendation_categories[category] = (
                recommendation_categories.get(category, 0) + 1
            )

        category_df = pd.DataFrame(
            list(recommendation_categories.items()),
            columns=[
                "Category",
                "Count"
            ]
        )

        category_fig = px.bar(
            category_df,
            x="Category",
            y="Count",
            text="Count",
            title="Recommendations by Category"
        )

        st.plotly_chart(
            category_fig,
            width="stretch"
        )

        st.divider()

        st.subheader(
            "Priority-Based Recommendation Analysis"
        )

        priority_counts = {}

        for item in recommendation_findings:

            priority = item.get(
                "Priority",
                "Not Specified"
            )

            priority_counts[priority] = (
                priority_counts.get(priority, 0) + 1
            )

        priority_df = pd.DataFrame(
            list(priority_counts.items()),
            columns=[
                "Priority",
                "Count"
            ]
        )

        priority_fig = px.bar(
            priority_df,
            x="Priority",
            y="Count",
            text="Count",
            title="Recommendations by Priority"
        )

        st.plotly_chart(
            priority_fig,
            width="stretch"
        )

    else:

        st.info(
            "No recommendations available."
        )


# ==========================================
# TAB 7 - IMPROVEMENTS AND QA
# ==========================================

with tabs[6]:

    st.header(
        "AI-Powered Accessibility Improvements"
    )

    if improvement_findings:

        for index, finding in enumerate(
            improvement_findings,
            start=1
        ):

            with st.expander(
                f"Improvement {index}: "
                f"{finding.get('Category', 'General')}"
            ):

                st.write(
                    "**Affected Text:**",
                    finding.get(
                        "Affected Text",
                        "Not available"
                    )
                )

                st.write(
                    "**Priority:**",
                    finding.get(
                        "Priority",
                        "Not specified"
                    )
                )

                st.write(
                    "**Detected Issue:**",
                    finding.get(
                        "Detected Issue",
                        "Not available"
                    )
                )

                st.write(
                    "**Suggested Improvement:**",
                    finding.get(
                        "Suggested Improvement",
                        "Not available"
                    )
                )

                st.code(
                    finding.get(
                        "Example CSS",
                        ""
                    ),
                    language="css"
                )

                st.info(
                    finding.get(
                        "Verification",
                        "Not available"
                    )
                )

    else:

        st.info(
            "No improvements available."
        )

    st.divider()

    st.header(
        "Quality Assurance Report"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "QA Status",
            qa_result.get(
                "QA Status",
                "Unknown"
            )
        )

    with col2:

        st.metric(
            "Total QA Issues",
            qa_result.get(
                "Total QA Issues",
                0
            )
        )

    if qa_findings:

        st.dataframe(
            qa_df,
            width="stretch",
            hide_index=True
        )

    else:

        st.success(
            "No QA findings were reported."
        )


# ==========================================
# TAB 8 - AUDIT AND REPORTS
# ==========================================

with tabs[7]:

    st.header(
        "AI-Powered Audit Insights"
    )

    if audit_insights:

        for index, insight in enumerate(
            audit_insights,
            start=1
        ):

            with st.expander(
                f"Insight {index}: "
                f"{insight.get('Insight', 'Audit Insight')}"
            ):

                st.write(
                    insight.get(
                        "Details",
                        "Not available"
                    )
                )

    else:

        st.info(
            "No audit insights available."
        )

    st.divider()

    st.header(
        "Final Accessibility Audit Report"
    )

    st.dataframe(
        report_df,
        width="stretch",
        hide_index=True
    )


# ==========================================
# TAB 9 - DOWNLOADS
# ==========================================

with tabs[8]:

    st.header(
        "Download Accessibility Reports"
    )

    # PDF REPORT

    st.subheader(
        "Professional PDF Audit Report"
    )

    if pdf_report is not None:

        st.success(
            "PDF report generated successfully!"
        )

        st.download_button(
            label="Download PDF Audit Report",
            data=pdf_report,
            file_name="VisionAccess_AI_Audit_Report.pdf",
            mime="application/pdf",
            type="primary",
            key="download_pdf_report"
        )

    else:

        st.error(
            f"PDF report generation failed: {pdf_error}"
        )

    st.divider()

    # ANNOTATED IMAGE

    st.subheader(
        "Annotated Screenshot"
    )

    st.download_button(
        "Download Annotated Screenshot",
        data=annotated_image_bytes,
        file_name="visionaccess_annotated_screenshot.png",
        mime="image/png",
        key="download_annotated_report_image"
    )

    st.divider()

    # INDIVIDUAL CSV FILES

    st.subheader(
        "Individual CSV Downloads"
    )

    if export_files:

        for filename, content in export_files.items():

            st.download_button(
                f"Download {filename}",
                data=content,
                file_name=filename,
                mime="text/csv",
                key=f"csv_{filename}"
            )

        st.divider()

        # ZIP DOWNLOAD

        st.subheader(
            "Download All CSV Files as ZIP"
        )

        zip_data = create_csv_zip(
            export_files
        )

        st.download_button(
            "Download All CSV Files (ZIP)",
            data=zip_data,
            file_name="visionaccess_all_reports.zip",
            mime="application/zip",
            key="download_all_csv_zip"
        )

    else:

        st.info(
            "No CSV export files available."
        )

    st.divider()

    # COMPLETE CSV REPORT

    st.subheader(
        "Complete Accessibility Report"
    )

    combined_report = create_combined_report(
        ocr_df,
        contrast_df,
        layout_df,
        explanation_df,
        severity_df,
        recommendation_df,
        improvement_df,
        qa_df,
        audit_insights_df,
        report_df
    )

    st.download_button(
        "Download Complete Analysis CSV",
        data=combined_report,
        file_name="visionaccess_complete_report.csv",
        mime="text/csv",
        key="download_complete_csv"
    )


# ==========================================
# TAB 10 - AI CHATBOT
# ==========================================

with tabs[9]:

    st.header("🤖 VisionAccess AI Assistant")

    st.write(
        "Your intelligent assistant for understanding "
        "website accessibility audit results."
    )

    st.info(
        "Ask questions about your current screenshot "
        "analysis. The assistant can remember previous "
        "messages during this conversation."
    )

    # PREPARE AUDIT CONTEXT

    audit_context = {

        "accessibility_score": score,

        "score_status": status,

        "issue_summary": issue_summary,

        "ocr_results": [
            {
                "Text": detected_text,
                "Confidence": float(confidence)
            }
            for box, detected_text, confidence in results[:50]
        ],

        "contrast_findings": contrast_findings[:50],

        "layout_findings": layout_findings[:50],

        "explanation_findings": explanation_findings[:50],

        "severity_findings": severity_findings[:50],

        "recommendation_findings": recommendation_findings[:50],

        "improvement_findings": improvement_findings[:50],

        "qa_result": qa_result,

        "audit_insights": audit_insights[:50],

        "final_report": final_report
    }

    st.divider()

    # CHAT SESSION STATE

    if "chat_messages" not in st.session_state:

        st.session_state.chat_messages = []

    if "pending_chat_question" not in st.session_state:

        st.session_state.pending_chat_question = None

    # CLEAR CHAT

    col1, col2 = st.columns([4, 1])

    with col1:

        st.subheader("Chat Conversation")

    with col2:

        if st.button(
            "🗑️ Clear Chat",
            key="clear_chat"
        ):

            st.session_state.chat_messages = []

            st.session_state.pending_chat_question = None

            st.rerun()

    st.divider()

    # SUGGESTED QUESTIONS

    def select_suggested_question(question):

        st.session_state.pending_chat_question = question

    if not st.session_state.chat_messages:

        st.subheader("💡 Suggested Questions")

        suggestions = [
            "What are the major accessibility problems?",
            "Which issues have high severity?",
            "How can I improve text contrast?",
            "Explain the layout problems.",
            "What should I fix first?",
            "Summarize my accessibility audit.",
            "Explain my accessibility score.",
            "Give me recommendations to improve this website."
        ]

        for i in range(0, len(suggestions), 2):

            col1, col2 = st.columns(2)

            with col1:

                st.button(
                    suggestions[i],
                    key=f"suggestion_{i}",
                    use_container_width=True,
                    on_click=select_suggested_question,
                    args=(suggestions[i],)
                )

            if i + 1 < len(suggestions):

                with col2:

                    st.button(
                        suggestions[i + 1],
                        key=f"suggestion_{i+1}",
                        use_container_width=True,
                        on_click=select_suggested_question,
                        args=(suggestions[i + 1],)
                    )

        st.divider()

    # DISPLAY CHAT HISTORY

    for message in st.session_state.chat_messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    # CHAT INPUT

    typed_question = st.chat_input(
        "Ask something about your accessibility audit...",
        key="accessibility_chat_input"
    )

    pending_question = st.session_state.pending_chat_question

    st.session_state.pending_chat_question = None

    user_question = typed_question or pending_question

    # GENERATE AI RESPONSE

    if user_question:

        st.session_state.chat_messages.append({
            "role": "user",
            "content": user_question
        })

        with st.chat_message("user"):

            st.markdown(user_question)

        previous_history = (
            st.session_state.chat_messages[:-1]
        )

        with st.chat_message("assistant"):

            with st.spinner(
                "🤖 VisionAccess AI is thinking..."
            ):

                answer = ask_accessibility_assistant(
                    user_question,
                    audit_context,
                    previous_history
                )

            st.markdown(answer)

        st.session_state.chat_messages.append({
            "role": "assistant",
            "content": answer
        })

    # CHAT FOOTER

    st.divider()

    st.caption(
        f"Messages in this conversation: "
        f"{len(st.session_state.chat_messages)}"
    )

    st.caption(
        "VisionAccess AI provides preliminary screenshot-based "
        "accessibility guidance. It does not establish complete "
        "WCAG compliance."
    )


# ==========================================
# TAB 11 - AUDIT HISTORY
# ==========================================

with tabs[10]:

    st.header("📊 Audit History")

    st.write(
        "Review previous accessibility audits "
        "and compare their results with the current audit."
    )

    # CURRENT AUDIT SNAPSHOT

    current_snapshot = create_audit_snapshot(
        workflow_result
    )

    st.subheader("Current Audit")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Accessibility Score",
            f"{current_snapshot['Score']}/100"
        )

    with col2:

        st.metric(
            "Contrast Findings",
            current_snapshot["Contrast Findings"]
        )

    with col3:

        st.metric(
            "Layout Issues",
            current_snapshot["Layout Issues"]
        )

    with col4:

        st.metric(
            "Total Issues",
            current_snapshot["Total Issues"]
        )

    st.caption(
        f"Current audit date: {current_snapshot['Date']}"
    )

    st.divider()

    # PREVIOUS AUDIT HISTORY

    st.subheader("Previous Audit History")
    
    
    # LOAD PREVIOUS AUDITS FROM SQLITE

    try:

        database_records = get_audit_history(limit=50)

        current_audit_id = st.session_state.get(
            "current_audit_id"
        )

        previous_records = [
            record
            for record in database_records
            if record["id"] != current_audit_id
        ]

        history = [
            record["snapshot"]
            for record in reversed(previous_records)
        ]

    except Exception as database_error:

        st.error(
            f"Unable to load audit history: {database_error}"
        )

        history = []

    if history:

        history_df = pd.DataFrame(history)

        st.dataframe(
            history_df,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "Download Audit History CSV",
            data=history_df.to_csv(index=False),
            file_name="visionaccess_audit_history.csv",
            mime="text/csv",
            key="download_audit_history"
        )

        st.divider()

        # PREVIOUS VS CURRENT COMPARISON

        st.subheader("Previous vs Current Audit")

        previous = history[-1]

        metrics = [
            "Score",
            "Contrast Findings",
            "Layout Issues",
            "High Priority",
            "Medium Priority",
            "Total Issues"
        ]

        comparison_rows = []

        for metric in metrics:

            old_value = previous[metric]

            new_value = current_snapshot[metric]

            difference = new_value - old_value

            if metric == "Score":

                if difference > 0:
                    change = "Improved"

                elif difference < 0:
                    change = "Decreased"

                else:
                    change = "Unchanged"

            else:

                if difference > 0:
                    change = "Increased"

                elif difference < 0:
                    change = "Decreased"

                else:
                    change = "Unchanged"

            comparison_rows.append({
                "Metric": metric,
                "Previous Audit": old_value,
                "Current Audit": new_value,
                "Difference": difference,
                "Change": change
            })

        comparison_df = pd.DataFrame(
            comparison_rows
        )

        st.dataframe(
            comparison_df,
            width="stretch",
            hide_index=True
        )

        st.caption(
            "For issue counts, a decrease may indicate improvement. "
            "For the score, an increase indicates improvement. "
            "These are heuristic comparisons, not WCAG compliance results."
        )

    else:

        st.info(
            "No previous audits are available yet. "
            "Upload another screenshot and run a new analysis "
            "to create your first comparison."
        )

    st.divider()
    st.caption(
    "Audit history is permanently stored in the local SQLite database."
    )

    



# ==========================================
# TAB 12 - UPGRADE STUDIO
# ==========================================

with tabs[11]:
    render_upgrade_studio(
        workflow_result=workflow_result,
        uploaded_image=image
    )


# ==========================================
# 18. DISCLAIMER
# ==========================================

st.divider()

st.info(
    "Disclaimer: VisionAccess AI provides preliminary screenshot-based "
    "accessibility estimates. It does not verify complete WCAG compliance, "
    "keyboard accessibility, semantic HTML, screen-reader behaviour or "
    "focus order. Contrast values are heuristic estimates and should "
    "be manually verified."
)

st.caption(
    "VisionAccess AI | Agentic Visual Accessibility Auditor"
)
