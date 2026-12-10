"""Antarmuka web (Streamlit) untuk Sistem Pakar Diagnosis Kualitas & Gangguan Internet.

Jalankan: streamlit run app_internet.py
Catatan: versi ini memakai mode isian (gejala observasi ditampilkan sekaligus). Mesin di
engine.py tetap hanya mengevaluasi gejala yang dibutuhkan aturan.
"""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from engine import Konsultasi, laporan

KB_PATH = Path(__file__).with_name("basis_pengetahuan.json")
KB = json.loads(KB_PATH.read_text(encoding="utf-8"))
SKALA = KB["skala_cf_user"]

st.set_page_config(page_title="Diagnosis Koneksi & Gangguan Internet", layout="centered")
st.title("Diagnosis Kualitas & Gangguan Internet")
st.caption("Alat bantu diagnosis awal jaringan — keputusan akhir tetap pada pengguna atau teknisi.")

st.subheader("1. Data Pengukuran Jaringan")
col1, col2, col3 = st.columns(3)
latensi_ms = col1.number_input("Latensi / Ping (ms)", min_value=0.0, max_value=1000.0, value=90.0, step=1.0)
download_mbps = col2.number_input("Download (Mbps)", min_value=0.0, max_value=500.0, value=8.0, step=0.5)
upload_mbps = col3.number_input("Upload (Mbps)", min_value=0.0, max_value=500.0, value=12.0, step=0.5)

st.subheader("2. Gejala Observasi")
observasi = {}
for g in KB["gejala"]:
    if g["tipe"] != "observasi":
        continue
    kode = g["kode"]
    label = f"{kode} — {g.get('pertanyaan', g['nama'])}"
    default_opsi = "Pasti" if kode in {"G09", "G15"} else "Sangat yakin" if kode == "G10" else "Yakin" if kode == "G13" else "Cukup yakin" if kode == "G14" else "Tidak"
    pilihan = st.select_slider(label, options=list(SKALA), value=default_opsi)
    observasi[kode] = SKALA[pilihan]

if st.button("Periksa", type="primary") or st.query_params.get("demo") == "1":
    terukur = {
        "latensi_ms": float(latensi_ms),
        "download_mbps": float(download_mbps),
        "upload_mbps": float(upload_mbps),
    }
    k = Konsultasi(KB, terukur=terukur, jawaban=observasi).jalankan()
    st.subheader("Hasil Diagnosis & Penjelasan")
    st.text(laporan(k))
