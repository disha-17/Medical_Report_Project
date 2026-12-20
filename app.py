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

CSS_LINES = [
    "<style>",
    ".stApp { background: radial-gradient(circle at 8% 12%, rgba(20, 184, 166, 0.22) 0%, transparent 38%), radial-gradient(circle at 92% 18%, rgba(56, 189, 248, 0.24) 0%, transparent 40%), radial-gradient(circle at 50% 100%, rgba(251, 146, 60, 0.14) 0%, transparent 45%), linear-gradient(150deg, #F0FDFA 0%, #EFF6FF 52%, #FFF7ED 100%); }",
    ".block-container { max-width: 1160px; padding-top: 2rem; padding-bottom: 3rem; }",
    "section[data-testid='stSidebar'] { background: linear-gradient(180deg, #0F766E 0%, #1D4ED8 60%, #312E81 100%); }",
    "section[data-testid='stSidebar'] * { color: #F8FAFC !important; }",
    ".hero-box { background: linear-gradient(125deg, #0F766E 0%, #0284C7 52%, #4F46E5 100%); color: #FFFFFF; padding: 26px 30px; border-radius: 22px; box-shadow: 0 14px 34px rgba(2, 132, 199, 0.24); margin-bottom: 22px; border: 1px solid rgba(255, 255, 255, 0.25); }",
    ".hero-badge { display: inline-block; background: rgba(254, 240, 138, 0.22); border: 1px solid rgba(254, 240, 138, 0.65); color: #FEF08A !important; border-radius: 999px; padding: 4px 13px; font-size: 0.78rem; font-weight: 700; margin-bottom: 10px; }",
    ".hero-title { margin: 0; font-size: 2.05rem; font-weight: 800; color: #FFFFFF !important; line-height: 1.2; }",
    ".hero-sub { margin: 8px 0 0 0; color: #E0F2FE !important; font-size: 1rem; }",
    "h2, h3 { color: #0F766E !important; }",
    ".stMarkdown p { color: #0F172A; }",
    "div[data-testid='stFileUploader'] { background: linear-gradient(180deg, #FFFFFF 0%, #F0FDFA 100%); border: 2px dashed #0EA5E9; border-radius: 18px; padding: 18px; box-shadow: 0 8px 24px rgba(14, 165, 233, 0.12); }",
    "div[data-testid='stFileUploaderDropzone'] { background: #ECFEFF !important; color: #0F172A !important; border-radius: 12px !important; }",
    "div[data-testid='stFileUploaderDropzone'] button { background: linear-gradient(90deg, #0D9488 0%, #0284C7 100%) !important; color: #FFFFFF !important; border: none !important; border-radius: 10px !important; font-weight: 700 !important; }",
    ".stDownloadButton > button, .stButton > button { background: linear-gradient(90deg, #0D9488 0%, #2563EB 100%) !important; color: #FFFFFF !important; border: none !important; border-radius: 12px !important; font-weight: 700 !important; padding: 0.55rem 1.25rem !important; box-shadow: 0 6px 16px rgba(37, 99, 235, 0.22); transition: transform 0.15s ease, box-shadow 0.15s ease; }",
    ".stDownloadButton > button:hover, .stButton > button:hover { transform: translateY(-1px); box-shadow: 0 10px 22px rgba(13, 148, 136, 0.3); }",
    ".panel-card { background: #FFFFFF !important; border-left: 5px solid #0EA5E9 !important; border-top: 1px solid #BAE6FD !important; border-right: 1px solid #BAE6FD !important; border-bottom: 1px solid #BAE6FD !important; border-radius: 18px; padding: 18px 22px; box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06); margin-bottom: 16px; color: #0F172A !important; font-size: 1rem; line-height: 1.7; }",
    ".panel-card--status { border-left-color: #F59E0B !important; border-top-color: #FDE68A !important; border-right-color: #FDE68A !important; border-bottom-color: #FDE68A !important; }",
    ".panel-card--explain { border-left-color: #10B981 !important; border-top-color: #A7F3D0 !important; border-right-color: #A7F3D0 !important; border-bottom-color: #A7F3D0 !important; }",
    ".panel-card, .panel-card * { color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; opacity: 1 !important; }",
    ".panel-card strong, .panel-card b { color: #0369A1 !important; -webkit-text-fill-color: #0369A1 !important; font-weight: 700 !important; }",
    ".panel-card:empty { display: none !important; }",
    ".panel-label { font-size: 0.78rem; font-weight: 800; letter-spacing: 0.07em; text-transform: uppercase; color: #0D9488 !important; -webkit-text-fill-color: #0D9488 !important; margin-bottom: 10px; }",
    "div[data-testid='stTextArea'] textarea { background: #F0F9FF !important; color: #0F172A !important; -webkit-text-fill-color: #0F172A !important; border: 2px solid #38BDF8 !important; border-radius: 12px !important; font-size: 15px !important; line-height: 1.65 !important; }",
    "div[data-testid='stExpander'] { background: #F0FDFA !important; border: 1.5px solid #2DD4BF !important; border-radius: 12px !important; }",
    "div[data-testid='stMetric'] { background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 100%) !important; border: 1.5px solid #7DD3FC !important; border-top: 4px solid #14B8A6 !important; border-radius: 16px; padding: 14px 16px; box-shadow: 0 8px 20px rgba(2, 132, 199, 0.08); }",
    "div[data-testid='stMetric'], div
