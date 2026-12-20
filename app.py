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

CUSTOM_CSS = """
<style>
.stApp {
    background:
        radial-gradient(circle at 8% 12%, rgba(20, 184, 166, 0.22) 0%, transparent 38%),
        radial-gradient(circle at 92% 18%, rgba(56, 189, 248, 0.24) 0%, transparent 40%),
        radial-gradient(circle at 50% 100%, rgba(251, 146, 60, 0.14) 0%, transparent 45%),
        linear-gradient(150deg, #F0FDFA 0%, #EFF6FF 52%, #FFF7ED 100%);
}
.block-container {
    max-width: 1160px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F766E 0%, #1D4ED8 60%, #312E81 100%);
}
section[data-testid="stSidebar"] * {
    color: #F8FAFC !important;
}
.hero-box {
    background: linear-gradient(125deg, #0F766E 0%, #0284C7 52%, #4F46E5 100%);
    color: #FFFFFF;
    padding: 26px 30px;
    border-radius: 22px;
    box-shadow: 0 14px 34px rgba(2, 132, 199, 0.24);
    margin-bottom: 22px;
    border: 1px solid rgba(255, 255, 255, 0.25);
}
.hero-badge {
    display: inline-block;
    background: rgba(254, 240, 138, 0.22);
    border: 1px solid rgba(254, 240, 138, 0.65);
    color: #FEF08A !important;
    border-radius: 999px;
    padding: 4px 13px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-bottom: 10px;
}
.hero-title {
    margin: 0;
    font-size: 2.05rem;
    font-weight: 800;
    color: #FFFFFF !important;
    line-height: 1.2;
}
.hero-sub {
    margin: 8px 0 0 0;
    color: #E0F2FE !important;
    font-size: 1rem;
}
h2, h3 {
    color: #0F766E !important;
}
.stMarkdown p {
    color: #0F172
