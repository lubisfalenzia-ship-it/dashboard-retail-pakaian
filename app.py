
import streamlit as st
import pandas as pd
import plotly.express as px
import zipfile
from pathlib import Path

# Konfigurasi halaman
st.set_page_config(
    page_title="Dashboard Retail Pakaian",
    page_icon="🛍️",
    layout="wide"
)

st.title("🛍️ Dashboard Analisis Retail Pakaian")
st.subheader("Segmentasi Pelanggan dan Analisis Sentimen Ulasan")

# Membaca data dari file ZIP
ZIP_PATH = Path(__file__).parent / "data_dashboard_streamlit.zip"

@st.cache_data
def load_data():
    with zipfile.ZipFile(ZIP_PATH, "r") as z:
        df_cluster = pd.read_csv(z.open("data_cluster.csv"))
        df_reviews = pd.read_csv(z.open("data_sentimen.csv"))
        df_model = pd.read_csv(z.open("perbandingan_model.csv"))
    return df_cluster, df_reviews, df_model

try:
    df_cluster, df_reviews, df_model = load_data()

    # Ringkasan KPI
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Pelanggan", len(df_cluster))
    col2.metric("Jumlah Cluster", df_cluster["Cluster"].nunique())
    col3.metric("Total Ulasan", len(df_reviews))

    st.divider()

    # Grafik 1: Distribusi pelanggan
    st.subheader("1. Distribusi Pelanggan Berdasarkan Cluster")
    jumlah_cluster = (
        df_cluster["Cluster"].value_counts().sort_index()
        .rename_axis("Cluster")
        .reset_index(name="Jumlah Pelanggan")
    )

    fig1 = px.bar(
        jumlah_cluster,
        x="Cluster",
        y="Jumlah Pelanggan",
        color="Cluster",
        title="Jumlah Pelanggan pada Setiap Cluster"
    )
    st.plotly_chart(fig1, use_container_width=True)

    # Grafik 2: Rata-rata pembelian
    st.subheader("2. Rata-rata Nilai Pembelian per Cluster")
    rata_pembelian = (
        df_cluster.groupby("Cluster", as_index=False)
        ["Purchase Amount (USD)"].mean()
    )

    fig2 = px.bar(
        rata_pembelian,
        x="Cluster",
        y="Purchase Amount (USD)",
        color="Cluster",
        title="Rata-rata Pembelian (USD)"
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Grafik 3: Distribusi sentimen
    st.subheader("3. Distribusi Sentimen Ulasan")
    jumlah_sentimen = (
        df_reviews["Sentiment"].value_counts()
        .rename_axis("Sentimen")
        .reset_index(name="Jumlah")
    )

    fig3 = px.pie(
        jumlah_sentimen,
        names="Sentimen",
        values="Jumlah",
        hole=0.4,
        title="Persentase Sentimen Pelanggan"
    )
    st.plotly_chart(fig3, use_container_width=True)

    # Grafik 4: Perbandingan model
    st.subheader("4. Perbandingan Performa Model Machine Learning")
    metrik = ["Accuracy", "Precision", "Recall", "F1-Score"]

    df_long = df_model.melt(
        id_vars="Model",
        value_vars=metrik,
        var_name="Metrik",
        value_name="Nilai"
    )

    fig4 = px.bar(
        df_long,
        x="Metrik",
        y="Nilai",
        color="Model",
        barmode="group",
        title="Perbandingan Random Forest dan Naive Bayes"
    )
    fig4.update_yaxes(range=[0, 1])
    st.plotly_chart(fig4, use_container_width=True)

    # Insight dan rekomendasi
    st.divider()
    st.header("📌 Insight dan Rekomendasi")

    st.markdown("""
    **Insight Segmentasi Pelanggan**
    - Cluster 0 memiliki rata-rata pembelian lebih tinggi.
    - Cluster 1 memiliki rata-rata pembelian lebih rendah.

    **Rekomendasi Bisnis**
    - Cluster 0: berikan program loyalitas dan penawaran eksklusif.
    - Cluster 1: berikan promo, diskon, dan paket bundling.

    **Analisis Sentimen**
    - Distribusi sentimen dapat digunakan untuk memahami tanggapan pelanggan
      terhadap produk dan layanan retail.
    """)

except Exception as e:
    st.error(f"Terjadi kesalahan saat membaca data: {e}")
    st.info("Pastikan file ZIP dan ketiga file CSV di dalamnya tersedia di repository.")
