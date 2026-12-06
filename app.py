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
    section[data-testid="stSidebar"] .block-container { padding: .85rem .85rem 1rem; }
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label { color: #FFFFFF; }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: #C5D2E6 !important; }
    section[data-testid="stSidebar"] [data-testid="stRadio"] > label,
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] > label { color: #DCE7F7 !important; font-weight: 650; }
    section[data-testid="stSidebar"] div[role="radiogroup"] { gap: .32rem; }
    section[data-testid="stSidebar"] div[role="radiogroup"] label {
        background: rgba(255,255,255,.075); border: 1px solid rgba(255,255,255,.13);
        border-radius: 12px; padding: .52rem .68rem; margin: 0;
        transition: background .15s ease, border .15s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background: rgba(255,255,255,.15); border-color: rgba(255,255,255,.35);
    }
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
        background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.24); border-radius: 10px;
    }
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] span { color: #FFFFFF !important; }
    .sidebar-card { background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.15); border-radius: 13px; padding: 11px 12px; margin: 8px 0; }
    .sidebar-card-title { color: #FFFFFF; font-weight: 700; margin-bottom: 4px; }
    .sidebar-card-copy { color: #C5D2E6; font-size: .80rem; line-height: 1.45; }
    .block-container { padding-top: .8rem; padding-bottom: 1.2rem; }
    h1, h2, h3 { color: #172D55; }
    div[data-testid="stMetric"] { background: white; border: 1px solid #E2EAF7; padding: 12px 15px; border-radius: 15px; box-shadow: 0 3px 12px rgba(30,60,110,.05); }
    div[data-testid="stMetricLabel"] p { color: #63748E; }
    div[data-testid="stMetricValue"] { color: #172D55; }
    .small-note { color: #66758D; font-size: 0.85rem; margin-bottom: .25rem; }
    div[data-testid="stPlotlyChart"] { background: white; border: 1px solid #E3EAF5; border-radius: 14px; padding: 5px; }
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

# Pastikan tipe data yang diperlukan
if "Cluster" in sales.columns:
    sales["Cluster"] = sales["Cluster"].astype(str)
if "Sentiment" in reviews.columns:
    reviews["Sentiment"] = reviews["Sentiment"].astype(str)

# ---------------------------------------------------------
# SIDEBAR & FILTER
# ---------------------------------------------------------
cluster_options = sorted(sales["Cluster"].dropna().unique().tolist()) if "Cluster" in sales else []
cluster_labels = {
    "0": "Cluster 0 · Higher Spend / Every 3 Months",
    "1": "Cluster 1 · Lower Spend / Annually",
}

def cluster_label(value):
    return cluster_labels.get(str(value), f"Cluster {value}")

with st.sidebar:
    st.markdown("# 🛍️ Retail Analytics")
    st.caption("BIG DATA ANALYTICS · KELOMPOK 3")

    if cluster_options:
        st.markdown("<div class='sidebar-card'><div class='sidebar-card-title'>🔎 Segment pelanggan</div><div class='sidebar-card-copy'>Pilih satu atau beberapa segmen untuk memfilter analisis pelanggan.</div></div>", unsafe_allow_html=True)
        selected_clusters = st.multiselect(
            "Cluster pelanggan",
            options=cluster_options,
            default=cluster_options,
            format_func=cluster_label,
            key="cluster_filter",
            help="Pilih Cluster 0, Cluster 1, atau keduanya. Pilihan ini memfilter data segmentasi pelanggan."
        )
    else:
        selected_clusters = []

    st.markdown("<div class='sidebar-card'><div class='sidebar-card-title'>Navigasi</div></div>", unsafe_allow_html=True)
    page = st.radio(
        "MENU UTAMA",
        ["Overview", "Customer Segmentation", "Sentiment Analysis", "Model Evaluation"],
        label_visibility="collapsed"
    )
    st.markdown("<div class='sidebar-card'><div class='sidebar-card-title'>Tentang proyek</div><div class='sidebar-card-copy'>Segmentasi pelanggan dan analisis sentimen ulasan pada retail pakaian.<br><br>Sumber: hasil pengolahan notebook kelompok.</div></div>", unsafe_allow_html=True)

sales_filtered = sales[sales["Cluster"].astype(str).isin([str(x) for x in selected_clusters])].copy() if "Cluster" in sales else sales.copy()

# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------
def chart_layout(fig, height=300):
    fig.update_layout(
        height=height,
        margin=dict(l=14, r=14, t=38, b=22),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Arial", color=NAVY),
        legend_title_text=""
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#E8EEF7")
    return fig

def section_title(title, description=None):
    st.subheader(title)
    if description:
        st.markdown(f"<div class='small-note'>{description}</div>", unsafe_allow_html=True)


# ---------------------------------------------------------
# OVERVIEW
# ---------------------------------------------------------
if page == "Overview":
    st.header("📊 Overview")
    st.caption("Ringkasan segmentasi pelanggan dan analisis sentimen retail pakaian.")
    total_customers = len(sales_filtered)
    total_reviews = len(reviews)
    n_clusters = sales["Cluster"].nunique() if "Cluster" in sales else 0
    n_models = comparison["Model"].nunique() if "Model" in comparison.columns else 2

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("👥 Total Pelanggan", f"{total_customers:,}".replace(",", "."))
    k2.metric("💬 Total Ulasan", f"{total_reviews:,}".replace(",", "."))
    k3.metric("🔷 Jumlah Cluster", n_clusters)
    k4.metric("🧠 Model ML", n_models)

    st.markdown("---")
    st.markdown("#### Ringkasan hasil analisis")
    left, right = st.columns(2)

    with left:
        section_title("Jumlah pelanggan per cluster", "Hasil K-Means pada dataset shopping trends.")
        if "Cluster" in sales:
            count_cluster = sales_filtered["Cluster"].value_counts().sort_index().rename_axis("Cluster").reset_index(name="Jumlah Pelanggan")
            fig = px.bar(count_cluster, x="Cluster", y="Jumlah Pelanggan", color="Cluster",
                         color_discrete_sequence=[BLUE, TEAL, PURPLE, ORANGE], text_auto=True)
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True)

    with right:
        section_title("Rata-rata nilai pembelian", "Purchase Amount (USD) berdasarkan cluster.")
        if {"Cluster", "Purchase Amount (USD)"}.issubset(sales.columns):
            avg = sales_filtered.groupby("Cluster", as_index=False)["Purchase Amount (USD)"].mean()
            fig = px.bar(avg, x="Cluster", y="Purchase Amount (USD)", color="Cluster",
                         color_discrete_sequence=[BLUE, TEAL, PURPLE, ORANGE], text_auto=".2f")
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True)

    left, right = st.columns(2)
    with left:
        section_title("Distribusi sentimen", "Label sentimen diturunkan dari rating: 1–2 negatif, 3 netral, 4–5 positif.")
        if "Sentiment" in reviews:
            sent = reviews["Sentiment"].value_counts().rename_axis("Sentimen").reset_index(name="Jumlah")
            order = [x for x in ["Positif", "Netral", "Negatif"] if x in sent["Sentimen"].tolist()]
            fig = px.pie(sent, names="Sentimen", values="Jumlah", hole=.58,
                         color="Sentimen",
                         color_discrete_map={"Positif": TEAL, "Netral": ORANGE, "Negatif": RED},
                         category_orders={"Sentimen": order})
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True)

    with right:
        section_title("Perbandingan accuracy model", "Evaluasi model menggunakan data testing yang sama.")
        if {"Model", "Accuracy"}.issubset(comparison.columns):
            fig = px.bar(comparison, x="Model", y="Accuracy", color="Model",
                         color_discrete_sequence=[BLUE, PURPLE], text_auto=".3f")
            fig.update_yaxes(range=[0, 1], tickformat=".0%")
            st.plotly_chart(chart_layout(fig, 330), use_container_width=True)
    with st.expander("ℹ️ Tentang dashboard dan sumber data"):
        st.write("Dashboard ini merangkum hasil EDA, customer segmentation menggunakan K-Means, serta klasifikasi sentimen menggunakan TF-IDF, Random Forest, dan Multinomial Naive Bayes.")
        st.write("Dataset shopping trends dan ecommerce reviews tidak memiliki kunci penghubung dan dianalisis secara terpisah.")

# ---------------------------------------------------------
# CUSTOMER SEGMENTATION
# ---------------------------------------------------------
elif page == "Customer Segmentation":
    st.header("👥 Customer Segmentation")
    st.caption("Eksplorasi dataset shopping trends dan hasil clustering K-Means.")

    if sales_filtered.empty:
        st.info("Belum ada cluster yang dipilih. Pilih minimal satu segmen pada sidebar.")
        st.stop()

    if {"Age", "Purchase Amount (USD)", "Previous Purchases"}.issubset(sales_filtered.columns):
        a, b, c, d = st.columns(4)
        a.metric("Rata-rata usia", f"{sales_filtered['Age'].mean():.1f} tahun")
        b.metric("Rata-rata pembelian", f"${sales_filtered['Purchase Amount (USD)'].mean():.2f}")
        c.metric("Rata-rata pembelian sebelumnya", f"{sales_filtered['Previous Purchases'].mean():.1f} kali")
        share = (len(sales_filtered) / len(sales) * 100) if len(sales) else 0
        d.metric("Total pelanggan terpilih", f"{len(sales_filtered):,}".replace(",", "."), f"{share:.1f}% dari total")

    c1, c2 = st.columns(2)
    with c1:
        section_title("Distribusi kategori pakaian", "Jumlah transaksi pada setiap kategori.")
        if "Category" in sales_filtered.columns:
            cat = sales_filtered["Category"].value_counts().rename_axis("Kategori").reset_index(name="Jumlah")
            fig = px.bar(cat, x="Kategori", y="Jumlah", color="Kategori",
                         color_discrete_sequence=[BLUE, TEAL, PURPLE, ORANGE], text_auto=True)
            st.plotly_chart(chart_layout(fig, 300), use_container_width=True)
    with c2:
        section_title("Metode pembayaran", "Sebaran metode pembayaran dalam dataset belanja.")
        if "Payment Method" in sales_filtered.columns:
            pay = (sales_filtered["Payment Method"].value_counts()
                   .rename_axis("Metode").reset_index(name="Jumlah")
                   .sort_values("Jumlah", ascending=True))
            fig = px.bar(pay, x="Jumlah", y="Metode", orientation="h",
                         text="Jumlah", color="Jumlah", color_continuous_scale=["#B8D8F0", TEAL])
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(chart_layout(fig, 300), use_container_width=True)

    st.markdown("---")
    section_title("Evaluasi jumlah cluster", "Elbow Method dan Silhouette Score sesuai pengujian K-Means di notebook.")
    if not elbow.empty and {"Jumlah Cluster (k)", "Inertia", "Silhouette Score"}.issubset(elbow.columns):
        x1, x2 = st.columns(2)
        with x1:
            fig = px.line(elbow, x="Jumlah Cluster (k)", y="Inertia", markers=True,
                          title="Elbow Method")
            st.plotly_chart(chart_layout(fig, 320), use_container_width=True)
        with x2:
            fig = px.line(elbow, x="Jumlah Cluster (k)", y="Silhouette Score", markers=True,
                          title="Silhouette Score")
            st.plotly_chart(chart_layout(fig, 320), use_container_width=True)
    else:
        st.info("Data evaluasi Elbow dan Silhouette belum tersedia pada file ekspor. Jalankan sel ekspor tambahan di Colab.")

    st.markdown("---")
    section_title("Peta segmentasi pelanggan", "Sumbu X: Purchase Amount (USD) · Sumbu Y: Previous Purchases.")
    if {"Purchase Amount (USD)", "Previous Purchases", "Cluster"}.issubset(sales_filtered.columns):
        fig = px.scatter(sales_filtered, x="Purchase Amount (USD)", y="Previous Purchases",
                         color="Cluster", opacity=.65,
                         color_discrete_sequence=[BLUE, TEAL, PURPLE, ORANGE],
                         hover_data=[c for c in ["Customer ID", "Frequency of Purchases", "Age"] if c in sales_filtered.columns])
        st.plotly_chart(chart_layout(fig, 470), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        section_title("Profil numerik setiap cluster")
        numeric_cols = [c for c in ["Purchase Amount (USD)", "Previous Purchases", "Age"] if c in sales_filtered.columns]
        if numeric_cols and "Cluster" in sales_filtered:
            st.dataframe(sales_filtered.groupby("Cluster")[numeric_cols].mean().round(2), use_container_width=True)
    with c2:
        section_title("Frekuensi pembelian berdasarkan cluster")
        if {"Frequency of Purchases", "Cluster"}.issubset(sales_filtered.columns):
            freq = pd.crosstab(sales_filtered["Frequency of Purchases"], sales_filtered["Cluster"]).reset_index()
            freq_long = freq.melt(id_vars="Frequency of Purchases", var_name="Cluster", value_name="Jumlah Pelanggan")
            fig = px.bar(freq_long, x="Frequency of Purchases", y="Jumlah Pelanggan", color="Cluster", barmode="group")
            fig.update_xaxes(tickangle=-30)
            st.plotly_chart(chart_layout(fig, 380), use_container_width=True)
    with st.expander("ℹ️ Bagaimana membaca hasil K-Means?"):
        st.write("K-Means mengelompokkan pelanggan berdasarkan Purchase Amount (USD), Previous Purchases, dan Frequency of Purchases. Customer ID hanya digunakan sebagai identitas, bukan fitur model.")

# ---------------------------------------------------------
# SENTIMENT ANALYSIS
# ---------------------------------------------------------
elif page == "Sentiment Analysis":
    st.header("💬 Sentiment Analysis")
    st.caption("Eksplorasi dataset ecommerce reviews dan distribusi label sentimen.")

    if "Sentiment" in reviews:
        sentiments = ["Semua"] + [x for x in ["Positif", "Netral", "Negatif"] if x in reviews["Sentiment"].unique()]
        selected_sentiment = st.selectbox("Filter sentimen", sentiments)
        rev_view = reviews.copy() if selected_sentiment == "Semua" else reviews[reviews["Sentiment"] == selected_sentiment].copy()

        c1, c2, c3 = st.columns(3)
        c1.metric("Total ulasan", f"{len(reviews):,}".replace(",", "."))
        c2.metric("Ulasan ditampilkan", f"{len(rev_view):,}".replace(",", "."))
        c3.metric("Rata-rata rating", f"{reviews['Rating'].mean():.2f}/5" if "Rating" in reviews else "—")

        left, right = st.columns(2)
        with left:
            section_title("Proporsi sentimen", "Sentimen diturunkan dari rating, bukan anotasi manual.")
            sent = reviews["Sentiment"].value_counts().rename_axis("Sentimen").reset_index(name="Jumlah")
            fig = px.pie(sent, names="Sentimen", values="Jumlah", hole=.5,
                         color="Sentimen", color_discrete_map={"Positif": TEAL, "Netral": ORANGE, "Negatif": RED})
            st.plotly_chart(chart_layout(fig), use_container_width=True)
        with right:
            section_title("Distribusi rating")
            if "Rating" in reviews:
                rating = reviews["Rating"].value_counts().sort_index().rename_axis("Rating").reset_index(name="Jumlah")
                fig = px.bar(rating, x="Rating", y="Jumlah", color="Rating",
                             color_continuous_scale="Tealgrn", text_auto=True)
                st.plotly_chart(chart_layout(fig), use_container_width=True)

        left, right = st.columns(2)
        with left:
            section_title("Distribusi panjang ulasan", "Jumlah kata pada setiap ulasan.")
            if "Word Count" in rev_view:
                fig = px.histogram(rev_view, x="Word Count", nbins=30, color_discrete_sequence=[PURPLE])
                st.plotly_chart(chart_layout(fig), use_container_width=True)
            elif "Review Text" in rev_view:
                rev_view["Word Count"] = rev_view["Review Text"].fillna("").astype(str).str.split().str.len()
                fig = px.histogram(rev_view, x="Word Count", nbins=30, color_discrete_sequence=[PURPLE])
                st.plotly_chart(chart_layout(fig), use_container_width=True)
        with right:
            section_title("Kata yang sering muncul", "Frekuensi kata dari teks ulasan yang telah dibersihkan.")
            if "Review Text" in rev_view:
                from collections import Counter
                import re
                words = Counter()
                for txt in rev_view["Review Text"].dropna().astype(str):
                    words.update(re.findall(r"\b[a-zA-Z]{3,}\b", txt.lower()))
                common = pd.DataFrame(words.most_common(15), columns=["Kata", "Frekuensi"])
                if not common.empty:
                    fig = px.bar(common.sort_values("Frekuensi"), x="Frekuensi", y="Kata",
                                 orientation="h", color="Frekuensi", color_continuous_scale="Teal")
                    st.plotly_chart(chart_layout(fig, 380), use_container_width=True)

        with st.expander("🔎 Lihat contoh ulasan"):
            cols = [c for c in ["Review Text", "Rating", "Sentiment"] if c in rev_view.columns]
            if cols:
                st.dataframe(rev_view[cols].head(20), use_container_width=True)
    else:
        st.warning("Kolom Sentiment belum tersedia di data ulasan. Jalankan sel ekspor tambahan di Colab.")

# ---------------------------------------------------------
# MODEL EVALUATION
# ---------------------------------------------------------
elif page == "Model Evaluation":
    st.header("🧠 Model Evaluation")
    st.caption("Evaluasi klasifikasi sentimen menggunakan TF-IDF, Random Forest, dan Multinomial Naive Bayes.")

    if not comparison.empty and "Model" in comparison.columns:
        metric_cols = [c for c in ["Accuracy", "Precision", "Recall", "F1-Score"] if c in comparison.columns]
        if metric_cols:
            melted = comparison.melt(id_vars="Model", value_vars=metric_cols, var_name="Metrik", value_name="Nilai")
            fig = px.bar(melted, x="Metrik", y="Nilai", color="Model", barmode="group",
                         text_auto=".3f", color_discrete_sequence=[BLUE, PURPLE])
            fig.update_yaxes(range=[0, 1], tickformat=".0%")
            st.plotly_chart(chart_layout(fig, 420), use_container_width=True)
            st.dataframe(comparison.style.format({c: "{:.4f}" for c in metric_cols}), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        section_title("Confusion matrix — Random Forest")
        if not predictions.empty and {"Label Aktual", "Hasil Prediksi"}.issubset(predictions.columns):
            labels = ["Negatif", "Netral", "Positif"]
            cm = pd.crosstab(
                pd.Categorical(predictions["Label Aktual"], categories=labels),
                pd.Categorical(predictions["Hasil Prediksi"], categories=labels),
                rownames=["Aktual"], colnames=["Prediksi"], dropna=False
            )
            fig = px.imshow(cm, text_auto=True, aspect="auto", color_continuous_scale="Blues")
            st.plotly_chart(chart_layout(fig, 390), use_container_width=True)
        else:
            st.info("File prediksi untuk confusion matrix belum tersedia.")
    with c2:
        section_title("15 fitur teks terpenting — Random Forest")
        if not importance.empty and {"Kata/Frasa", "Feature Importance"}.issubset(importance.columns):
            imp = importance.sort_values("Feature Importance")
            fig = px.bar(imp, x="Feature Importance", y="Kata/Frasa", orientation="h",
                         color="Feature Importance", color_continuous_scale="Purples")
            st.plotly_chart(chart_layout(fig, 390), use_container_width=True)
        else:
            st.info("Data feature importance belum tersedia pada file ekspor.")

    with st.expander("ℹ️ Metodologi pemodelan"):
        st.write("Teks ulasan direpresentasikan menggunakan TF-IDF dengan max_features=5000 dan ngram_range=(1, 2). Data dibagi menjadi 80% training dan 20% testing menggunakan stratified sampling.")
        st.write("Random Forest menggunakan 200 estimator, random_state=42, dan class_weight='balanced'. Model pembanding adalah Multinomial Naive Bayes.")
        st.write("Metrik yang ditampilkan adalah Accuracy, Macro Precision, Macro Recall, dan Macro F1-Score.")
st.markdown("---")
st.markdown("<div style='text-align:center;color:#77869D;font-size:0.82rem'>Retail Analytics Dashboard · Kelompok 3 · Big Data Analytics</div>", unsafe_allow_html=True)
