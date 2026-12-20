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

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top left, #E6F6FA 0%, #F4FAFC 48%, #DCEEF4 100%);
    }
    .block-container {
        max-width: 1160px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0A3A4A 0%, #072935 100%);
    }
    section[data-testid="stSidebar"] * {
        color: #E8F6FA !important;
    }
    .hero-box {
        background: linear-gradient(120deg, #07566B 0%, #087E8B 100%);
        color: #FFFFFF;
        padding: 24px 28px;
        border-radius: 20px;
        box-shadow: 0 12px 30px rgba(7, 86, 107, 0.16);
        margin-bottom: 20px;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.28);
        border-radius: 999px;
        padding: 4px 12px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-bottom: 10px;
    }
    .hero-title {
        margin: 0;
        font-size: 2rem;
        font-weight: 800;
        color: #FFFFFF !important;
        line-height: 1.2;
    }
    .hero-sub {
        margin: 8px 0 0 0;
        color: #DDF3F8 !important;
        font-size: 1rem;
    }
    h2, h3 {
        color: #087E8B !important;
    }
    .stMarkdown p {
        color: #244653;
    }
    div[data-testid="stFileUploader"] {
        background: #FFFFFF;
        border: 1.5px dashed #2596A6;
        border-radius: 18px;
        padding: 18px;
        box-shadow: 0 6px 20px rgba(7, 86, 107, 0.06);
    }
    div[data-testid="stFileUploaderDropzone"] {
        background: #F3FAFC !important;
        color: #164E63 !important;
        border-radius: 12px !important;
    }
    div[data-testid="stFileUploaderDropzone"] button,
    .stDownloadButton > button,
    .stButton > button {
        background: #087E8B !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.5rem 1.2rem !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .stDownloadButton > button:hover,
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(8, 126, 139, 0.25);
    }
    .panel-card {
        background: rgba(255, 255, 255, 0.92);
        border: 1px solid #C5E2EC;
        border-radius: 18px;
        padding: 18px 20px;
        box-shadow: 0 8px 24px rgba(7, 86, 107, 0.07);
        margin-bottom: 16px;
    }
    .panel-label {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #087E8B;
        margin-bottom: 10px;
    }
    div[data-testid="stTextArea"] textarea {
        background: #F6FBFD !important;
        color: #123542 !important;
        -webkit-text-fill-color: #123542 !important;
        border: 1.5px solid #8CC4D4 !important;
        border-radius: 12px !important;
        font-size: 15px !important;
        line-height: 1.65 !important;
    }
    div[data-testid="stExpander"] {
        background-color: #EAF6FB !important;
        border: 1px solid #70B6CA !important;
        border-radius: 12px !important;
    }
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.92);
        border: 1px solid #C5E2EC;
        border-radius: 14px;
        padding: 14px 16px;
        box-shadow: 0 6px 18px rgba(7, 86, 107, 0.06);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="hero-box">
        <div class="hero-badge">Rule-Based • Hallucination Checks • EN / HI / KN</div>
        <h1 class="hero-title">🩺 {APP_TITLE}</h1>
        <p class="hero-sub">{TEXT["subtitle"]}</p>
    </div>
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
    "heart rate": "Heart rate is the
