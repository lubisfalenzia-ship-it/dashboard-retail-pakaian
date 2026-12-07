import re
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------
# KONFIGURASI
# ---------------------------------------------------------
st.set_page_config(
    page_title="Retail Analytics Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Cari file ZIP otomatis (nama dengan spasi/kurung seperti "(3)" juga terbaca)
_zip_candidates = sorted(Path(__file__).parent.glob("data_dashboard_streamlit*.zip"))
DATA_ZIP = _zip_candidates[0] if _zip_candidates else Path(__file__).parent / "data_dashboard_streamlit (3).zip"

# Palet warna konsisten
NAVY = "#14284F"
INK = "#172D55"
BLUE = "#2878D0"
TEAL = "#19AFAE"
PURPLE = "#8960D8"
ORANGE = "#F2A541"
RED = "#E85D68"
MUTED = "#66758D"
GRID = "#E8EEF7"
PALETTE = [BLUE, TEAL, PURPLE, ORANGE, RED]

# Beri nama cluster setelah kamu melihat tabel "Profil numerik setiap cluster".
# Contoh: {"0": "Pembeli Hemat", "1": "Pembeli Premium"}
# Biarkan kosong untuk memakai label "Cluster 0", "Cluster 1", dst.
CLUSTER_NAMES = {}

# Parameter lebar chart (kompatibel dengan versi Streamlit lama & baru)
_ver = tuple(int(x) for x in re.findall(r"\d+", st.__version__)[:2])
STRETCH = {"width": "stretch"} if _ver >= (1, 50) else {"use_container_width": True}

# ---------------------------------------------------------
# TEMPLATE PLOTLY GLOBAL
# ---------------------------------------------------------
pio.templates["retail"] = go.layout.Template(
    layout=go.Layout(
        colorway=PALETTE,
        font=dict(family="Inter, Arial, sans-serif", color=NAVY, size=13),
        paper_bgcolor="white",
        plot_bgcolor="white",
        xaxis=dict(showgrid=False, linecolor="#E3EAF5", zeroline=False),
        yaxis=dict(gridcolor=GRID, zeroline=False),
    )
)
pio.templates.default = "retail"

# ---------------------------------------------------------
# STYLE
# ---------------------------------------------------------
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }

    .stApp { background: #F4F7FC; }
    #MainMenu, footer { visibility: hidden; }

    .block-container { padding-top: 2.6rem !important; padding-bottom: 2rem !important; max-width: 1400px; }
    h1, h2, h3, h4 { color: #172D55; }

    /* ---------- Sidebar ---------- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #14284F 0%, #1C3767 100%);
        border-right: 1px solid rgba(255,255,255,.12);
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label { color: #FFFFFF; }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #C5D2E6 !important; }
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] > label { color: #DCE7F7 !important; font-weight: 600; }

    /* Menu navigasi: radio dibuat seperti tombol menu */
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label {
        background: rgba(255,255,255,.075); border: 1px solid rgba(255,255,255,.12);
        border-radius: 11px; padding: .55rem .8rem; margin: .22rem 0; width: 100%;
        transition: background .15s ease, border .15s ease;
    }
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:hover {
        background: rgba(255,255,255,.15); border-color: rgba(255,255,255,.35);
    }
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
        background: #2878D0; border-color: #2878D0;
    }
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label > div:first-child { display: none; }
    section[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label p { font-weight: 600; }

    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
        background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.24); border-radius: 10px;
    }
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] span { color: #FFFFFF !important; }

    .sidebar-card { background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.15);
        border-radius: 14px; padding: 13px 14px; margin: 10px 0; }
    .sidebar-card-title { color: #FFFFFF; font-weight: 700; margin-bottom: 5px; }
    .sidebar-card-copy { color: #C5D2E6; font-size: .82rem; line-height: 1.5; }

    /* ---------- Konten utama ---------- */
    .page-title { color: #172D55; font-size: 2rem; font-weight: 700; line-height: 1.2; margin: 0 0 .2rem 0; }
    .page-sub { color: #66758D; font-size: .95rem; margin-bottom: 1.1rem; }
    .small-note { color: #66758D; font-size: .86rem; margin: -.3rem 0 .4rem 0; }

    div[data-testid="stMetric"] {
        background: white; border: 1px solid #E2EAF7; padding: 16px 18px;
        border-radius: 16px; box-shadow: 0 3px 12px rgba(30,60,110,.05);
    }
    div[data-testid="stMetricLabel"] p { color: #63748E; font-weight: 500; }
    div[data-testid="stMetricValue"] { color: #172D55; font-weight: 700; }

    /* Kartu chart (container ber-key "card_*") */
    [class*="st-key-card_"] {
        background: white; border: 1px solid #E3EAF5; border-radius: 16px;
        padding: 1rem 1.1rem .6rem 1.1rem; box-shadow: 0 3px 12px rgba(30,60,110,.04);
    }
    [class*="st-key-card_"] h3 { font-size: 1.05rem; margin: 0 0 .2rem 0; padding: 0; }

    div[data-testid="stDataFrame"] { border: 1px solid #E3EAF5; border-radius: 12px; overflow: hidden; }
    hr { margin: 1.4rem 0; border-color: #E3EAF5; }
</style>
""",
    unsafe_allow_html=True,
)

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
        comparison = read_csv("dashboard_model_comparison.csv", required=False)
        predictions = read_csv("dashboard_predictions.csv", required=False)
        importance = read_csv("dashboard_feature_importance.csv", required=False)
        return sales, reviews, elbow, comparison, predictions, importance


try:
    if not DATA_ZIP.exists():
        st.error("File data_dashboard_streamlit.zip belum ada di folder repository.")
        st.info("Upload ZIP hasil ekspor dari Google Colab ke repository GitHub yang sama dengan app.py.")
        st.stop()

    sales, reviews, elbow, comparison, predictions, importance = load_data(DATA_ZIP)
except Exception as e:
    st.error(f"Data belum berhasil dibaca: {e}")
    st.stop()

# ---------------------------------------------------------
# PERSIAPAN DATA
# ---------------------------------------------------------
if "Cluster" in sales.columns:
    sales["Cluster"] = sales["Cluster"].astype(str).map(
        lambda c: f"Cluster {c}" + (f" · {CLUSTER_NAMES[c]}" if c in CLUSTER_NAMES else "")
    )
if "Sentiment" in reviews.columns:
    reviews["Sentiment"] = reviews["Sentiment"].astype(str)
if "Word Count" not in reviews.columns and "Review Text" in reviews.columns:
    reviews["Word Count"] = reviews["Review Text"].fillna("").astype(str).str.split().str.len()

cluster_options = sorted(sales["Cluster"].dropna().unique().tolist()) if "Cluster" in sales else []
CLUSTER_COLORS = {c: PALETTE[i % len(PALETTE)] for i, c in enumerate(cluster_options)}
SENT_COLORS = {"Positif": TEAL, "Netral": ORANGE, "Negatif": RED}
SENT_ORDER = ["Positif", "Netral", "Negatif"]


def fmt(n):
    """Format angka ribuan gaya Indonesia: 1.234"""
    return f"{n:,}".replace(",", ".")


# ---------------------------------------------------------
# SIDEBAR & FILTER
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("# 🛍️ Dashboard")
    st.caption("BIG DATA ANALYTICS · KELOMPOK 3")

    page = st.radio(
        "MENU UTAMA",
        ["Overview", "Customer Segmentation", "Sentiment Analysis", "Model Evaluation"],
        label_visibility="collapsed",
    )

    if page in ["Overview", "Customer Segmentation"] and cluster_options:
        st.markdown(
            "<div class='sidebar-card'><div class='sidebar-card-title'>🔎 Filter Segmentasi</div>"
            "<div class='sidebar-card-copy'>Pilih satu cluster untuk melihat segmen tertentu, "
            "atau pilih semuanya untuk membandingkan seluruh pelanggan.</div></div>",
            unsafe_allow_html=True,
        )
        selected_clusters = st.multiselect(
            "Cluster pelanggan",
            options=cluster_options,
            default=cluster_options,
            key="cluster_filter",
        )
    else:
        selected_clusters = cluster_options

    st.markdown(
        "<div class='sidebar-card'><div class='sidebar-card-title'>Tentang proyek</div>"
        "<div class='sidebar-card-copy'>Segmentasi pelanggan dan analisis sentimen ulasan pada retail pakaian."
        "<br><br>Sumber: hasil pengolahan notebook kelompok.</div></div>",
        unsafe_allow_html=True,
    )

PAGE_META = {
    "Overview": ("Retail Analytics", "Ringkasan hasil segmentasi pelanggan dan analisis sentimen."),
    "Customer Segmentation": ("Customer Segmentation", "Eksplorasi dataset shopping trends dan hasil clustering K-Means."),
    "Sentiment Analysis": ("Sentiment Analysis", "Eksplorasi dataset ecommerce reviews dan distribusi label sentimen."),
    "Model Evaluation": ("Model Evaluation", "Evaluasi klasifikasi sentimen: TF-IDF, Random Forest, dan Multinomial Naive Bayes."),
}
_title, _sub = PAGE_META[page]
st.markdown(f"<div class='page-title'>{_title}</div><div class='page-sub'>{_sub}</div>", unsafe_allow_html=True)

if "Cluster" in sales:
    sales_filtered = sales[sales["Cluster"].isin(selected_clusters)].copy()
    if not selected_clusters:
        st.warning("Pilih minimal satu cluster pada panel Filter Segmentasi di sidebar.")
else:
    sales_filtered = sales.copy()

# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------
_card_counter = {"n": 0}


def card(title, description=None):
    """Kartu putih berisi judul + chart. Pakai: with card('Judul', 'Deskripsi'): ..."""
    _card_counter["n"] += 1
    try:
        box = st.container(key=f"card_{_card_counter['n']}")
    except TypeError:  # Streamlit lama tanpa parameter key
        box = st.container(border=True)
    with box:
        st.subheader(title)
        if description:
            st.markdown(f"<div class='small-note'>{description}</div>", unsafe_allow_html=True)
    return box


def chart_layout(fig, height=340, legend=True):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        showlegend=legend,
        legend=dict(orientation="h", y=-0.18, x=0.5, xanchor="center", title_text=""),
        title=dict(font=dict(size=15), x=0.02),
        hoverlabel=dict(bgcolor="white"),
    )
    fig.update_traces(marker_line_width=0, selector=dict(type="bar"))
    return fig


def show(fig, height=340, legend=True):
    st.plotly_chart(chart_layout(fig, height, legend), **STRETCH)


def donut(df, names, values, colors=None, hole=0.58, height=340):
    fig = px.pie(df, names=names, values=values, hole=hole, color=names, color_discrete_map=colors)
    fig.update_traces(textinfo="percent+label", textposition="outside", sort=False)
    show(fig, height, legend=False)


# ---------------------------------------------------------
# OVERVIEW
# ---------------------------------------------------------
if page == "Overview":
    n_clusters = sales["Cluster"].nunique() if "Cluster" in sales else 0
    n_models = comparison["Model"].nunique() if "Model" in comparison.columns else 2

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("👥 Total Pelanggan", fmt(len(sales_filtered)))
    k2.metric("💬 Total Ulasan", fmt(len(reviews)))
    k3.metric("🔷 Jumlah Cluster", n_clusters)
    k4.metric("🧠 Model ML", n_models)

    st.markdown("#### Ringkasan hasil analisis")
    left, right = st.columns(2)

    with left:
        with card("Jumlah pelanggan per cluster", "Hasil K-Means pada dataset shopping trends."):
            if "Cluster" in sales and not sales_filtered.empty:
                cnt = (sales_filtered["Cluster"].value_counts().sort_index()
                       .rename_axis("Cluster").reset_index(name="Jumlah Pelanggan"))
                fig = px.bar(cnt, x="Cluster", y="Jumlah Pelanggan", color="Cluster",
                             color_discrete_map=CLUSTER_COLORS, text_auto=True)
                show(fig, 320, legend=False)

    with right:
        with card("Rata-rata nilai pembelian", "Purchase Amount (USD) berdasarkan cluster."):
            if {"Cluster", "Purchase Amount (USD)"}.issubset(sales.columns) and not sales_filtered.empty:
                avg = sales_filtered.groupby("Cluster", as_index=False)["Purchase Amount (USD)"].mean()
                fig = px.bar(avg, x="Cluster", y="Purchase Amount (USD)", color="Cluster",
                             color_discrete_map=CLUSTER_COLORS, text_auto=".2f")
                show(fig, 320, legend=False)

    left, right = st.columns(2)
    with left:
        with card("Distribusi sentimen", "Label diturunkan dari rating: 1–2 negatif, 3 netral, 4–5 positif."):
            if "Sentiment" in reviews:
                sent = reviews["Sentiment"].value_counts().rename_axis("Sentimen").reset_index(name="Jumlah")
                donut(sent, "Sentimen", "Jumlah", SENT_COLORS, height=320)

    with right:
        with card("Perbandingan accuracy model", "Evaluasi model menggunakan data testing yang sama."):
            if {"Model", "Accuracy"}.issubset(comparison.columns):
                fig = px.bar(comparison, x="Model", y="Accuracy", color="Model",
                             color_discrete_sequence=[BLUE, PURPLE], text_auto=".3f")
                fig.update_yaxes(range=[0, 1], tickformat=".0%")
                show(fig, 320, legend=False)

    with st.expander("ℹ️ Tentang dashboard dan sumber data"):
        st.write("Dashboard ini merangkum hasil EDA, customer segmentation menggunakan K-Means, serta klasifikasi sentimen menggunakan TF-IDF, Random Forest, dan Multinomial Naive Bayes.")
        st.write("Dataset shopping trends dan ecommerce reviews tidak memiliki kunci penghubung dan dianalisis secara terpisah.")

# ---------------------------------------------------------
# CUSTOMER SEGMENTATION
# ---------------------------------------------------------
elif page == "Customer Segmentation":
    if sales_filtered.empty:
        st.info("Belum ada cluster yang dipilih. Pilih cluster pada sidebar untuk menampilkan analisis.")
        st.stop()

    if {"Age", "Purchase Amount (USD)", "Previous Purchases"}.issubset(sales_filtered.columns):
        a, b, c = st.columns(3)
        a.metric("Rata-rata usia", f"{sales_filtered['Age'].mean():.1f} tahun")
        b.metric("Rata-rata pembelian", f"${sales_filtered['Purchase Amount (USD)'].mean():.2f}")
        c.metric("Rata-rata pembelian sebelumnya", f"{sales_filtered['Previous Purchases'].mean():.1f}")
        st.write("")

    c1, c2 = st.columns(2)
    with c1:
        with card("Distribusi kategori pakaian", "Jumlah transaksi pada setiap kategori."):
            if "Category" in sales_filtered.columns:
                cat = sales_filtered["Category"].value_counts().rename_axis("Kategori").reset_index(name="Jumlah")
                fig = px.bar(cat, x="Kategori", y="Jumlah", color="Kategori", text_auto=True)
                show(fig, legend=False)
    with c2:
        with card("Metode pembayaran", "Sebaran metode pembayaran dalam dataset belanja."):
            if "Payment Method" in sales_filtered.columns:
                pay = sales_filtered["Payment Method"].value_counts().rename_axis("Metode").reset_index(name="Jumlah")
                donut(pay, "Metode", "Jumlah", hole=0.5)

    st.write("")
    with card("Evaluasi jumlah cluster", "Elbow Method dan Silhouette Score sesuai pengujian K-Means di notebook."):
        if not elbow.empty and {"Jumlah Cluster (k)", "Inertia", "Silhouette Score"}.issubset(elbow.columns):
            x1, x2 = st.columns(2)
            with x1:
                fig = px.line(elbow, x="Jumlah Cluster (k)", y="Inertia", markers=True, title="Elbow Method")
                fig.update_traces(line_color=BLUE, marker=dict(size=8))
                show(fig, 310, legend=False)
            with x2:
                fig = px.line(elbow, x="Jumlah Cluster (k)", y="Silhouette Score", markers=True, title="Silhouette Score")
                fig.update_traces(line_color=TEAL, marker=dict(size=8))
                show(fig, 310, legend=False)
        else:
            st.info("Data evaluasi Elbow dan Silhouette belum tersedia pada file ekspor. Jalankan sel ekspor tambahan di Colab.")

    st.write("")
    with card("Peta segmentasi pelanggan", "Sumbu X: Purchase Amount (USD) · Sumbu Y: Previous Purchases."):
        if {"Purchase Amount (USD)", "Previous Purchases", "Cluster"}.issubset(sales_filtered.columns):
            fig = px.scatter(
                sales_filtered, x="Purchase Amount (USD)", y="Previous Purchases",
                color="Cluster", opacity=0.65, color_discrete_map=CLUSTER_COLORS,
                hover_data=[c for c in ["Customer ID", "Frequency of Purchases", "Age"] if c in sales_filtered.columns],
            )
            fig.update_traces(marker=dict(size=8))
            show(fig, 460)

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        with card("Profil numerik setiap cluster", "Rata-rata fitur utama per cluster."):
            numeric_cols = [c for c in ["Purchase Amount (USD)", "Previous Purchases", "Age"] if c in sales_filtered.columns]
            if numeric_cols and "Cluster" in sales_filtered:
                st.dataframe(sales_filtered.groupby("Cluster")[numeric_cols].mean().round(2), **STRETCH)
    with c2:
        with card("Frekuensi pembelian berdasarkan cluster"):
            if {"Frequency of Purchases", "Cluster"}.issubset(sales_filtered.columns):
                freq = pd.crosstab(sales_filtered["Frequency of Purchases"], sales_filtered["Cluster"]).reset_index()
                freq_long = freq.melt(id_vars="Frequency of Purchases", var_name="Cluster", value_name="Jumlah Pelanggan")
                fig = px.bar(freq_long, x="Frequency of Purchases", y="Jumlah Pelanggan", color="Cluster",
                             barmode="group", color_discrete_map=CLUSTER_COLORS)
                fig.update_xaxes(tickangle=-30)
                show(fig, 360)

    with st.expander("ℹ️ Bagaimana membaca hasil K-Means?"):
        st.write("K-Means mengelompokkan pelanggan berdasarkan Purchase Amount (USD), Previous Purchases, dan Frequency of Purchases. Customer ID hanya digunakan sebagai identitas, bukan fitur model.")

# ---------------------------------------------------------
# SENTIMENT ANALYSIS
# ---------------------------------------------------------
elif page == "Sentiment Analysis":
    if "Sentiment" in reviews:
        sentiments = ["Semua"] + [x for x in SENT_ORDER if x in reviews["Sentiment"].unique()]
        selected_sentiment = st.selectbox("Filter sentimen", sentiments)
        rev_view = reviews if selected_sentiment == "Semua" else reviews[reviews["Sentiment"] == selected_sentiment]

        c1, c2, c3 = st.columns(3)
        c1.metric("Total ulasan", fmt(len(reviews)))
        c2.metric("Ulasan ditampilkan", fmt(len(rev_view)))
        c3.metric("Rata-rata rating", f"{reviews['Rating'].mean():.2f}/5" if "Rating" in reviews else "—")
        st.write("")

        left, right = st.columns(2)
        with left:
            with card("Proporsi sentimen", "Sentimen diturunkan dari rating, bukan anotasi manual."):
                sent = reviews["Sentiment"].value_counts().rename_axis("Sentimen").reset_index(name="Jumlah")
                donut(sent, "Sentimen", "Jumlah", SENT_COLORS, hole=0.5)
        with right:
            with card("Distribusi rating", "Jumlah ulasan pada setiap nilai rating."):
                if "Rating" in reviews:
                    rating = reviews["Rating"].value_counts().sort_index().rename_axis("Rating").reset_index(name="Jumlah")
                    fig = px.bar(rating, x="Rating", y="Jumlah", color="Rating",
                                 color_continuous_scale="Tealgrn", text_auto=True)
                    fig.update_coloraxes(showscale=False)
                    show(fig, legend=False)

        st.write("")
        left, right = st.columns(2)
        with left:
            with card("Distribusi panjang ulasan", "Jumlah kata pada setiap ulasan."):
                if "Word Count" in rev_view:
                    fig = px.histogram(rev_view, x="Word Count", nbins=30, color_discrete_sequence=[PURPLE])
                    fig.update_layout(bargap=0.05)
                    show(fig, 380, legend=False)
        with right:
            with card("Word Cloud", "Visualisasi kata yang sering muncul dalam ulasan."):
                if "Review Text" in rev_view:
                    from wordcloud import WordCloud
                    import matplotlib.pyplot as plt

                    text = " ".join(
                        rev_view["Review Text"].dropna().astype(str)
                    )

                    if text.strip():
                        wordcloud = WordCloud(
                            width=1000,
                            height=500,
                            background_color="white",
                            colormap="viridis"
                        ).generate(text)

                        fig, ax = plt.subplots(figsize=(12, 5))
                        ax.imshow(wordcloud, interpolation="bilinear")
                        ax.axis("off")

                        st.pyplot(fig, use_container_width=True)
                        plt.close(fig)
                    else:
                        st.info("Tidak ada teks ulasan untuk ditampilkan.")

        with st.expander("🔎 Lihat contoh ulasan"):
            cols = [c for c in ["Review Text", "Rating", "Sentiment"] if c in rev_view.columns]
            if cols:
                st.dataframe(rev_view[cols].head(20), **STRETCH)
    else:
        st.warning("Kolom Sentiment belum tersedia di data ulasan. Jalankan sel ekspor tambahan di Colab.")

# ---------------------------------------------------------
# MODEL EVALUATION
# ---------------------------------------------------------
elif page == "Model Evaluation":
    if not comparison.empty and "Model" in comparison.columns:
        metric_cols = [c for c in ["Accuracy", "Precision", "Recall", "F1-Score"] if c in comparison.columns]
        if metric_cols:
            with card("Perbandingan metrik model", "Accuracy, Macro Precision, Macro Recall, dan Macro F1-Score."):
                melted = comparison.melt(id_vars="Model", value_vars=metric_cols, var_name="Metrik", value_name="Nilai")
                fig = px.bar(melted, x="Metrik", y="Nilai", color="Model", barmode="group",
                             text_auto=".3f", color_discrete_sequence=[BLUE, PURPLE])
                fig.update_yaxes(range=[0, 1], tickformat=".0%")
                show(fig, 400)
                st.dataframe(comparison.style.format({c: "{:.4f}" for c in metric_cols}), **STRETCH)
            st.write("")

    c1, c2 = st.columns(2)
    with c1:
        with card("Confusion matrix — Random Forest", "Baris: label aktual · Kolom: hasil prediksi."):
            if not predictions.empty and {"Label Aktual", "Hasil Prediksi"}.issubset(predictions.columns):
                labels = ["Negatif", "Netral", "Positif"]
                cm = pd.crosstab(
                    pd.Categorical(predictions["Label Aktual"], categories=labels),
                    pd.Categorical(predictions["Hasil Prediksi"], categories=labels),
                    rownames=["Aktual"], colnames=["Prediksi"], dropna=False,
                )
                fig = px.imshow(cm, text_auto=True, aspect="auto", color_continuous_scale="Blues",
                                labels=dict(x="Prediksi", y="Aktual"))
                fig.update_xaxes(side="top")
                fig.update_coloraxes(showscale=False)
                show(fig, 390, legend=False)
            else:
                st.info("File prediksi untuk confusion matrix belum tersedia.")
    with c2:
        with card("15 fitur teks terpenting — Random Forest", "Kata/frasa yang paling berpengaruh pada prediksi."):
            if not importance.empty and {"Kata/Frasa", "Feature Importance"}.issubset(importance.columns):
                imp = importance.sort_values("Feature Importance")
                fig = px.bar(imp, x="Feature Importance", y="Kata/Frasa", orientation="h",
                             color="Feature Importance", color_continuous_scale="Purples")
                fig.update_coloraxes(showscale=False)
                fig.update_xaxes(showgrid=True, gridcolor=GRID)
                fig.update_yaxes(showgrid=False)
                show(fig, 390, legend=False)
            else:
                st.info("Data feature importance belum tersedia pada file ekspor.")

    with st.expander("ℹ️ Metodologi pemodelan"):
        st.write("Teks ulasan direpresentasikan menggunakan TF-IDF dengan max_features=5000 dan ngram_range=(1, 2). Data dibagi menjadi 80% training dan 20% testing menggunakan stratified sampling.")
        st.write("Random Forest menggunakan 200 estimator, random_state=42, dan class_weight='balanced'. Model pembanding adalah Multinomial Naive Bayes.")
        st.write("Metrik yang ditampilkan adalah Accuracy, Macro Precision, Macro Recall, dan Macro F1-Score.")

st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#77869D;font-size:0.82rem'>"
    "Retail Analytics Dashboard · Kelompok 3 · Big Data Analytics</div>",
    unsafe_allow_html=True,
)
