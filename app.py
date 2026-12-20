import io
import re
from pathlib import Path

import fitz
import pytesseract
import streamlit as st
from docx import Document
from PIL import Image

from report_detector import detect_body_part, detect_report_type
from report_status import check_report_status
from translations.translations import TERM_EXPLANATIONS, UI_TEXT

APP_TITLE = "Medical Report Simplifier with Hallucination Checks"
DEMO_IMAGE_PATH = Path("assets/demo_report.png")

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="app_icon.png",
    layout="wide",
)

language = st.sidebar.selectbox(
    UI_TEXT["English"]["select_lang"],
    list(UI_TEXT.keys()),
)
TEXT = UI_TEXT.get(language, UI_TEXT["English"])

enable_demo_hallucination = st.sidebar.checkbox(
    "Demo: Simulated hallucination warning",
    value=False,
    help="Educational stress-test only; does not change real rule-based output.",
)

st.title("🩺 " + APP_TITLE)
st.write(TEXT["subtitle"])

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #D9F0F7 0%, #EEF8FC 55%, #D5EAF3 100%);
    }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; }
    h1 { color: #07566B !important; font-weight: 800 !important; }
    h2, h3 { color: #087E8B !important; }
    .stMarkdown p { color: #244653; }
    div[data-testid="stFileUploader"] {
        background-color: #FFFFFF;
        border: 2px dashed #168A9B;
        border-radius: 16px;
        padding: 20px;
    }
    div[data-testid="stFileUploaderDropzone"] {
        background: #F4FBFD !important;
        color: #164E63 !important;
        border: 1.5px solid #9BD0DF !important;
        border-radius: 12px !important;
    }
    div[data-testid="stFileUploaderDropzone"] button {
        background: #087E8B !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
    }
    .stDownloadButton > button {
        background-color: #087E8B !important;
        color: white !important;
        border-radius: 10px !important;
        border: none !important;
        padding: 0.5rem 1.2rem !important;
    }
    div[data-testid="stTextArea"] textarea {
        background-color: #E8F5FA !important;
        color: #164E63 !important;
        -webkit-text-fill-color: #164E63 !important;
        border: 2px solid #70B6CA !important;
        border-radius: 10px !important;
        font-size: 16px !important;
        line-height: 1.7 !important;
    }
    div[data-testid="stExpander"] {
        background-color: #EAF6FB !important;
        border: 1px solid #70B6CA !important;
        border-radius: 12px !important;
    }
    .demo-card {
        background: rgba(255, 255, 255, 0.85);
        border: 1px solid #B7DCE8;
        border-radius: 16px;
        padding: 16px 20px;
        margin-top: 18px;
        box-shadow: 0 8px 24px rgba(7, 86, 107, 0.08);
    }
    .demo-label {
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #087E8B;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_EXPLANATIONS = {
    "hemoglobin": "Hemoglobin is a protein in red blood cells that carries oxygen.",
    "platelet count": "Platelets help blood clot and stop bleeding.",
    "white blood cell count": "White blood cells help the body fight infections.",
    "reference range": "A reference range shows values commonly expected by the laboratory.",
    "red blood cell count": "Red blood cells carry oxygen from the lungs to the body.",
    "hematocrit": "Hematocrit is the percentage of blood made up of red blood cells.",
    "white blood cells": "White blood cells help protect the body against infections.",
    "blood glucose": "Blood glucose is the amount of sugar in your blood.",
    "fasting glucose": "Fasting glucose measures blood sugar after not eating for a period.",
    "cholesterol": "Cholesterol is a fatty substance in the blood that the body needs in limited amounts.",
    "triglycerides": "Triglycerides are a type of fat found in the blood.",
    "creatinine": "Creatinine is a waste product that the kidneys help remove from the blood.",
    "urea": "Urea is a waste product removed from the blood by the kidneys.",
    "sodium": "Sodium is a mineral that helps control fluid balance and nerve function.",
    "potassium": "Potassium is a mineral important for muscles, nerves, and heart function.",
    "calcium": "Calcium helps keep bones and teeth strong and supports muscle function.",
    "vitamin d": "Vitamin D helps the body absorb calcium and supports bone health.",
    "vitamin b12": "Vitamin B12 helps the body make red blood cells and maintain nerve function.",
    "tsh": "TSH is a hormone test used to help assess thyroid function.",
    "heart rate": "Heart rate is the number of times your heart beats per minute.",
    "blood pressure": "Blood pressure measures the force of blood against artery walls.",
    "oxygen saturation": "Oxygen saturation estimates how much oxygen the blood is carrying.",
    "hba1c": "HbA1c estimates average blood sugar over roughly the past 2–3 months.",
    "bilirubin": "Bilirubin is a yellow substance produced when red blood cells break down.",
    "albumin": "Albumin is a protein in the blood that helps maintain fluid balance.",
    "alt": "ALT is an enzyme often checked when assessing liver health.",
    "ast": "AST is an enzyme that may be measured when assessing liver or other tissue health.",
    "uric acid": "Uric acid is a waste product formed when the body breaks down purines.",
    "urine protein": "Urine protein testing checks whether protein is present in the urine.",
}

TERM_ALIASES = {
    "white blood cell count": "wbc",
    "white blood cells": "wbc",
    "blood glucose": "glucose",
    "fasting glucose": "glucose",
}


def extract_text_from_upload(uploaded_file) -> str:
    file_name = uploaded_file.name.lower()
    file_bytes = uploaded_file.getvalue()
    extracted_text = []

    if file_name.endswith(".docx"):
        doc = Document(io.BytesIO(file_bytes))
        extracted_text.extend(p.text for p in doc.paragraphs if p.text.strip())
        for table in doc.tables:
            for row in table.rows:
                extracted_text.append(" | ".join(cell.text for cell in row.cells))
    elif file_name.endswith((".png", ".jpg", ".jpeg")):
        image = Image.open(io.BytesIO(file_bytes))
        extracted_text.append(pytesseract.image_to_string(image, lang="eng"))
    elif file_name.endswith(".pdf"):
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            for page in pdf:
                page_text = page.get_text().strip()
                if not page_text:
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image = Image.open(io.BytesIO(pix.tobytes("png")))
                    page_text = pytesseract.image_to_string(image, lang="eng")
                extracted_text.append(page_text)
    else:
        raise ValueError("Unsupported file format.")

    return "\n".join(t for t in extracted_text if t and t.strip()).strip()


def simplify_report(text: str, lang: str) -> tuple[list[str], int]:
    lower_text = text.lower()
    results = []
    match_count = 0

    for term, default_exp in BASE_EXPLANATIONS.items():
        pattern = r"\b" + re.escape(term) + r"\b"
        if re.search(pattern, lower_text):
            match_count += 1
            lookup_key = TERM_ALIASES.get(term, term)
            term_map = (
                TERM_EXPLANATIONS.get(lookup_key)
                or TERM_EXPLANATIONS.get(term)
                or {}
            )
            exp = term_map.get(lang) or term_map.get("English") or default_exp
            results.append(f"**{term.title()}:** {exp}")

    if not results:
        no_match_msg = UI_TEXT.get(lang, UI_TEXT["English"]).get(
            "no_terms_found",
            "No matching medical terms were found in the uploaded report.",
        )
        results.append(no_match_msg)

    return results, match_count


def check_numbers(original: str, simplified: str) -> list[str]:
    original_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", original))
    simplified_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", simplified)
    return [n for n in simplified_numbers if n not in original_numbers]


def build_report_text(
    lang: str,
    term_count: int,
    explanations: list[str],
    include_demo_note: bool = False,
) -> str:
    ui = UI_TEXT.get(lang, UI_TEXT["English"])
    heading = ui.get("simplified_report_heading", "Simplified Medical Report")
    terms_label = ui.get("terms_found_label", "Medical Terms Found")
    lines = [
        f"{heading} ({lang})",
        f"{terms_label}: {term_count}",
        "",
    ]
    lines.extend(item.replace("**", "") for item in explanations)

    if include_demo_note:
        lines.append("")
        lines.append(
            ui.get(
                "demo_hallucination_note",
                "[DEMO ONLY] Simulated extra note: verify values with a doctor.",
            )
        )

    return "\n".join(lines)


uploaded_file = st.file_uploader(
    TEXT.get("upload_label", "Choose a file from your device"),
    type=["pdf", "docx", "png", "jpg", "jpeg"],
    key="medical_report_upload",
)

if uploaded_file is None and "last_report_result" not in st.session_state and DEMO_IMAGE_PATH.exists():
    st.markdown('<div class="demo-card"><div class="demo-label">Sample Preview</div>', unsafe_allow_html=True)
    st.image(
        str(DEMO_IMAGE_PATH),
        caption="Sample simplified output & hallucination check view (upload a file above to analyze yours).",
        use_container_width=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

if uploaded_file is not None:
    if st.button("Extract Text for Review"):
        try:
            st.session_state["extracted_report_text"] = extract_text_from_upload(uploaded_file)
            st.session_state["report_file_name"] = uploaded_file.name
        except Exception as e:
            st.error(f"❌ Extraction Error: {e}")

if "extracted_report_text" in st.session_state:
    st.subheader("✏️ Review & Edit Extracted Text")
    edited_text = st.text_area(
        "Fix any OCR typos before simplifying",
        value=st.session_state["extracted_report_text"],
        height=220,
        key="edited_report_textarea",
    )
    st.session_state["edited_report_text"] = edited_text

    if st.button("Simplify Medical Report"):
        if not edited_text.strip():
            st.warning("No text found. Paste or upload a readable report first.")
        else:
            report_type, confidence = detect_report_type(edited_text)
            body_part = detect_body_part(edited_text)
            statuses = check_report_status(edited_text)
            explanations, term_count = simplify_report(edited_text, language)

            simplified_check_text = "\n".join(item.replace("**", "") for item in explanations)
            if enable_demo_hallucination:
                simplified_check_text += "\n[DEMO ONLY] Simulated extra note: verify values with a doctor."

            warnings = check_numbers(edited_text, simplified_check_text)

            english_explanations, english_count = simplify_report(edited_text, "English")
            english_simplified_text = build_report_text(
                "English",
                english_count,
                english_explanations,
                include_demo_note=False,
            )

            st.session_state["last_report_result"] = {
                "report_type": report_type,
                "confidence": confidence,
                "body_part": body_part,
                "word_count": len(edited_text.split()),
                "statuses": statuses,
                "explanations": explanations,
                "term_count": term_count,
                "warnings": warnings,
                "english_simplified_text": english_simplified_text,
                "demo_note": enable_demo_hallucination,
            }

result = st.session_state.get("last_report_result")
if result:
    report_text = st.session_state.get("edited_report_text", "").strip()
    if report_text:
        localized_explanations, localized_count = simplify_report(report_text, language)
    else:
        localized_explanations = result["explanations"]
        localized_count = result["term_count"]

    download_text = build_report_text(
        language,
        localized_count,
        localized_explanations,
        include_demo_note=result["demo_note"],
    )

    report_type = result["report_type"]
    confidence = result["confidence"]
    body_part = result["body_part"]

    st.subheader("📋 Report Analysis")
    label = (
        f"{body_part} {report_type}"
        if report_type in ["X-ray", "MRI", "CT Scan"] and body_part != "Unknown"
        else report_type
    )
    st.success(f"🩺 Detected Report: {label}")
    st.info(f"Confidence Score: {confidence}%")
    st.write(f"**🔤 Words:** {result['word_count']}")

    st.subheader("📊 Report Status")
    for status in result["statuses"]:
        st.write(status)

    st.subheader(TEXT.get("results_header", "Simplified Explanation"))
    st.write(f"**🩺 {TEXT.get('terms_found_label', 'Medical Terms Found')}:** {localized_count}")
    for item in localized_explanations:
        st.markdown(item)

    st.subheader("Basic Number Check")
    if result["warnings"]:
        st.warning("Numbers not in original report: " + ", ".join(result["warnings"]))
    else:
        st.success("No unsupported numbers detected.")

    st.download_button(
        TEXT.get("download_btn", "📥 Download Simplified Report"),
        data=download_text,
        file_name=f"simplified_report_{language.lower().split()[0]}.txt",
        mime="text/plain",
        key="download_report_lang_btn",
    )

    st.download_button(
        "📥 Download English Copy",
        data=result["english_simplified_text"],
        file_name="simplified_report_english.txt",
        mime="text/plain",
        key="download_report_en_btn",
    )

st.caption(TEXT.get("disclaimer", ""))
