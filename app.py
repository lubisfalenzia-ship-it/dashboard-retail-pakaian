import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import zipfile
from pathlib import Path

# ---------------------------------------------------------
# KONFIGURASI
# ---------------------------------------------------------
st.set_page_config(
    page_title="Retail Analytics Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_ZIP = Path(__file__).parent / "data_dashboard_streamlit (2).zip"

# Palet warna konsisten
NAVY = "#14284F"
BLUE = "#2878D0"
TEAL = "#19AFAE"
PURPLE = "#8960D8"
ORANGE = "#F2A541"
RED = "#E85D68"
BG = "#F4F7FC"

# ---------------------------------------------------------
# STYLE
# ---------------------------------------------------------
st.markdown("""
<style>
    .stApp { background: #F4F7FC; }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #14284F 0%, #1C3767 100%);
        border-right: 1px solid rgba(255,255,255,.12);
    }
    section[data-testid="stSidebar"] .block-container { padding: 1.35rem .9rem 1.5rem; }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label { color: #FFFFFF; }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #C5D2E6 !important; }
    section[data-testid="stSidebar"] [data-testid="stRadio"] > label,
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] > label { color: #DCE7F7 !important; font-weight: 650; }
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label {
        background: rgba(255,255,255,.075); border: 1px solid rgba(255,255,255,.12);
        border-radius: 11px; padding: .55rem .7rem; margin: .22rem 0;
        transition: background .15s ease, border .15s ease;
    }
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:hover {
        background: rgba(255,255,255,.15); border-color: rgba(255,255,255,.35);
    }
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
        background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.24); border-radius: 10px;
    }
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] span { color: #FFFFFF !important; }
    .brand-title { color: #FFFFFF; font-size: 1.22rem; font-weight: 750; line-height: 1.25; margin: 0 0 3px 0; }
    .page-title { color: #172D55; font-size: 2rem; font-weight: 750; line-height: 1.2; margin: 0 0 .35rem 0; }
    .sidebar-card { background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.15); border-radius: 14px; padding: 13px 14px; margin: 10px 0; }
    .sidebar-card-title { color: #FFFFFF; font-weight: 700; margin-bottom: 5px; }
    .sidebar-card-copy { color: #C5D2E6; font-size: .82rem; line-height: 1.5; }
    .block-container { padding-top: 1.6rem; padding-bottom: 2rem; }
    h1, h2, h3 { color: #172D55; }
    div[data-testid="stMetric"] { background: white; border: 1px solid #E2EAF7; padding: 16px 18px; border-radius: 16px; box-shadow: 0 3px 12px rgba(30,60,110,.05); }
    div[data-testid="stMetricLabel"] p { color: #63748E; }
    div[data-testid="stMetricValue"] { color: #172D55; }
    .small-note { color: #66758D; font-size: 0.88rem; }
    div[data-testid="stPlotlyChart"] { background: white; border: 1px solid #E3EAF5; border-radius: 15px; padding: 8px; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# BACA DATA DARI ZIP
# ---------------------------------------------------------
@st.cache_data
def load_data(zip_path):
    with zipfile.ZipFile(zip_path, "r") as z:
        names = set(z.namelist())

        def read_csv(name, required=True):
            if name not in names:
                if required:
                    raise FileNotFoundError(
                        f"File {name} tidak ditemukan di dalam ZIP. "
                        "Jalankan sel ekspor dashboard di Google Colab."
                    )
                return pd.DataFrame()
            return pd.read_csv(z.open(name))

        sales = read_csv("dashboard_sales.csv")
        reviews = read_csv("dashboard_reviews.csv")
        elbow = read_csv("dashboard_elbow.csv", required=False)
