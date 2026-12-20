import io
import re
import fitz
import pytesseract
import streamlit as st
from docx import Document
from PIL import Image

from report_detector import detect_body_part, detect_report_type
from report_status import check_report_status
from translations.translations import TERM_EXPLANATIONS, UI_TEXT

st.set_page_config(
    page_title="Medical Report Simplifier",
    page_icon="app_icon.png",
    layout="wide",
)

language = st.sidebar.selectbox(
    UI_TEXT["English"]["select_lang"],
    list(UI_TEXT.keys()),
)
TEXT = UI_TEXT[language]

enable_demo_hallucination = st.sidebar.checkbox(
    "Demo: Simulated hallucination warning",
    value=False,
    help="Educational stress-test only; does not change real rule-based output.",
)

st.title("🩺 " + TEXT["title"])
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
    lang_terms = TERM_EXPLANATIONS.get(lang, {}) if isinstance(TERM_EXPLANATIONS, dict) else {}
    lower_text = text.lower()
    results = []
    match_count = 0

    for term, default_exp in BASE_EXPLANATIONS.items():
        pattern = r"\b" + re.escape(term) + r"\b"
        if re.search(pattern, lower_text):
            match_count += 1
            exp = lang_terms.get(term, default_exp)
            results.append(f"**{term.title()}:** {exp}")

    if not results:
        results.append("No known medical terms were found.")

    return results, match_count


def check_numbers(original: str, simplified: str) -> list[str]:
    original_numbers = set(re.findall(r"\b\d+(?:\.\d+)?\b", original))
    simplified_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", simplified)
    return [n for n in simplified_numbers if n not in original_numbers]


uploaded_file = st.file_uploader(
    "Choose a file from your device",
    type=["pdf", "docx", "png", "jpg", "jpeg"],
    key="medical_report_upload",
)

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
    )

    if st.button("Simplify Medical Report"):
        if not edited_text.strip():
            st.warning("No text found. Paste or upload a readable report first.")
        else:
            report_type, confidence = detect_report_type(edited_text)
            body_part = detect_body_part(edited_text)

            st.subheader("📋 Report Analysis")
            label = f"{body_part} {report_type}" if report_type in ["X-ray", "MRI", "CT Scan"] and body_part != "Unknown" else report_type
            st.success(f"🩺 Detected Report: {label}")
            st.info(f"Confidence Score: {confidence}%")
            st.write(f"**🔤 Words:** {len(edited_text.split())}")

            st.subheader("📊 Report Status")
            for status in check_report_status(edited_text):
                st.write(status)

            explanations, term_count = simplify_report(edited_text, language)
            st.subheader("Simplified Explanation")
            st.write(f"**🩺 Medical Terms Found:** {term_count}")
            for item in explanations:
                
                st.markdown(item)
                simplified_text = "\n".join(item.replace("**", "") for item in explanations)
                if enable_demo_hallucination:
                    simplified_text += "\n[DEMO ONLY] Simulated extra note: verify values with a doctor."
                    warnings = check_numbers(edited_text, simplified_text)
                    st.subheader("Basic Number Check")
                    if warnings:
                        st.warning("Numbers not in original report: " + ", ".join(warnings))
                    else:
                        st.success("No unsupported numbers detected.")
                        report_heading = TEXT.get("simplified_report_heading", "Simplified Medical Report")
                        terms_label = TEXT.get("terms_found_label", "Medical Terms Found")
                        report_lines = [
                            f"{report_heading} ({language})",
                            f"{terms_label}: {term_count}",
                        "",
                    ]
                    for item in explanations:
                        report_lines.append(item.replace("**", ""))
                        if enable_demo_hallucination:
                            report_lines.append("")
                            report_lines.append(
                                TEXT.get(
                                    "demo_hallucination_note",
                                    "[DEMO ONLY] Simulated extra note: verify values with a doctor.",
                                )
                            )
                            download_text = "\n".join(report_lines)
                            st.download_button(
                                TEXT.get("download_btn", "📥 Download Simplified Report"),
                                data=download_text,
                                file_name=f"simplified_report_{language.lower()}.txt",
                                mime="text/plain",
                                key="download_report_btn",
                            )
                            report_lines.append(
                                TEXT.get(
                                    "demo_hallucination_note",
                                    "[DEMO ONLY] Simulated extra note: verify values with a doctor.",
                                )
                            )
                            simplified_text = "\n".join(report_lines)
                            # Button 1: Selected language
        st.download_button(
            TEXT.get("download_btn", "📥 Download Simplified Report"),
            data=simplified_text,
            file_name=f"simplified_report_{language.lower()}.txt",
            mime="text/plain",
            key="download_report_lang_btn",
        )
        # Button 2: English version (different text + different key)
english_explanations, english_count = simplify_report(edited_text, "English")
english_simplified_text = "\n".join(
    [
        f"Simplified Medical Report (English)",
        f"Medical Terms Found: {english_count}",
        "",
        *[item.replace("**", "") for item in english_explanations],
    ]
)
st.download_button(
    "📥 Download English Copy",
    data=english_simplified_text,
    file_name="simplified_report_english.txt",
    mime="text/plain",
    key="download_report_en_btn",
)
