"""Pengujian 10 kasus uji (K1-K10) dan 20 skenario kesesuaian berbasis transkrip S2-S4 (V01-V20)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from engine import jalankan_kasus


def muat_kb() -> dict:
    kb_path = Path(__file__).with_name("basis_pengetahuan.json")
    return json.loads(kb_path.read_text(encoding="utf-8"))


def format_hasil_ringkas(kb: dict, res: dict) -> str:
    nama_map = {m["kode"]: m["nama"] for m in kb["masalah"]}
    bagian: List[str] = []
    if res["kualitas_teratas"]:
        k = res["kualitas_teratas"]
        bagian.append(f"{k} {res['cf_masalah'][k] * 100:.1f}%")
    if res["gangguan_teratas"]:
        g = res["gangguan_teratas"]
        bagian.append(f"{g} {res['cf_masalah'][g] * 100:.1f}%")
    if not bagian:
        return "— (rujuk pemeriksaan manual)"
    return ", ".join(bagian)


def format_hasil_validasi(res: dict) -> str:
    bagian: List[str] = []
    if res["gangguan_teratas"]:
        g = res["gangguan_teratas"]
        bagian.append(f"{g} {res['cf_masalah'][g] * 100:.1f}%")
    elif res["kualitas_teratas"]:
        k = res["kualitas_teratas"]
        bagian.append(f"{k} {res['cf_masalah'][k] * 100:.1f}%")
    else:
        return "rujuk pemeriksaan manual"
    return ", ".join(bagian)


def daftar_kasus_uji() -> List[dict]:
    return [
        {
            "kode": "K1",
            "jenis": "Kasus khas",
            "kasus": "Kasus 1 Bab 5 (90 ms, 8 Mbps, 12 Mbps, ramai, ping router tinggi, baru muncul)",
            "terukur": {"latensi_ms": 90.0, "download_mbps": 8.0, "upload_mbps": 12.0},
            "observasi": {"G09": 1.0, "G10": 0.8, "G13": 0.6, "G14": 0.4, "G15": 1.0},
            "yang_diuji": "Seluruh jalur berjalan",
        },
        {
            "kode": "K2",
            "jenis": "Satu aturan saja",
            "kasus": "Hanya situs/gim tertentu lambat (G12 = 0,8); parameter lain netral tanpa pemicu",
            "terukur": {"latensi_ms": 20.0, "download_mbps": 7.0, "upload_mbps": 9.5},
            "observasi": {"G12": 0.8},
            "yang_diuji": "Aturan tunggal tanpa gabungan CF (R11)",
        },
        {
            "kode": "K3",
            "jenis": "Dua aturan, masalah sama",
            "kasus": "Latensi 90 ms, download 6 Mbps, dipakai ramai (G09 = 1,0)",
            "terukur": {"latensi_ms": 90.0, "download_mbps": 6.0, "upload_mbps": 12.0},
            "observasi": {"G09": 1.0},
            "yang_diuji": "Rumus gabungan CF pada P03 (R5 + R6)",
        },
        {
            "kode": "K4",
            "jenis": "Zona transisi & lintas kelompok",
            "kasus": "Kasus 2 Bab 5 (35 ms, 8 Mbps, dipakai sendiri, ping router 0,6, berulang)",
            "terukur": {"latensi_ms": 35.0, "download_mbps": 8.0, "upload_mbps": 12.0},
            "observasi": {"G17": 1.0, "G10": 0.6, "G16": 1.0},
            "yang_diuji": "Fuzzifikasi transisi + kualitas (P02) & gangguan (P04)",
        },
        {
            "kode": "K5",
            "jenis": "Tanpa kesimpulan",
            "kasus": "20 ms, download 7 Mbps tanpa info pengguna (G09/G17 = 0), upload 9,5 Mbps",
            "terukur": {"latensi_ms": 20.0, "download_mbps": 7.0, "upload_mbps": 9.5},
            "observasi": {},
            "yang_diuji": "Tidak ada aturan >= 0,2 -> rujuk pemeriksaan manual",
        },
        {
            "kode": "K6",
            "jenis": "Konflik tindakan",
            "kasus": "Latensi 25 ms, download 18 Mbps, ping router tinggi (0,8), muncul lagi (G16 = 1,0)",
            "terukur": {"latensi_ms": 25.0, "download_mbps": 18.0, "upload_mbps": 15.0},
            "observasi": {"G10": 0.8, "G16": 1.0},
            "yang_diuji": "Resolusi konflik spesifisitas pada P04 (T4 vs T6)",
        },
        {
            "kode": "K7",
            "jenis": "Batas fuzzy & ambang",
            "kasus": "Upload tepat 10,0 Mbps (G08 = 0,0), ping router 0,1 (< 0,2), download 7 Mbps tanpa G09/G17",
            "terukur": {"latensi_ms": 20.0, "download_mbps": 7.0, "upload_mbps": 10.0},
            "observasi": {"G10": 0.1},
            "yang_diuji": "Batas mu = 0 dan premis < 0,2 tidak memicu aturan",
        },
        {
            "kode": "K8",
            "jenis": "Prioritas ekstrem",
            "kasus": "Seperti K3 (download 6 Mbps, ramai), tetapi latensi 150 ms",
            "terukur": {"latensi_ms": 150.0, "download_mbps": 6.0, "upload_mbps": 12.0},
            "observasi": {"G09": 1.0},
            "yang_diuji": "FIS di ujung atas semesta (z* = 90,0)",
        },
        {
            "kode": "K9",
            "jenis": "Kasus skenario transkrip 1",
            "kasus": "Ping router normal, ping keluar tinggi (G11 = 1,0), latensi 110 ms, download 12 Mbps",
            "terukur": {"latensi_ms": 110.0, "download_mbps": 12.0, "upload_mbps": 12.0},
            "observasi": {"G11": 1.0},
            "yang_diuji": "Jalur diagnosis ISP (P05 -> T7)",
        },
        {
            "kode": "K10",
            "jenis": "Kasus skenario transkrip 2",
            "kasus": "Latensi 120 ms, sinyal terganggu (G13 = 0,8), kapasitas penuh (G14 = 0,8)",
            "terukur": {"latensi_ms": 120.0, "download_mbps": 12.0, "upload_mbps": 12.0},
            "observasi": {"G13": 0.8, "G14": 0.8},
            "yang_diuji": "Kombinasi gangguan sinyal (P07) & kapasitas (P08)",
        },
    ]


def daftar_skenario_validasi() -> List[dict]:
    return [
        ("V01", "25 ms, download 20 Mbps, upload 15 Mbps", {"latensi_ms": 25.0, "download_mbps": 20.0, "upload_mbps": 15.0}, {}, "P01", "ya"),
        ("V02", "55 ms, download 10 Mbps, upload 12 Mbps", {"latensi_ms": 55.0, "download_mbps": 10.0, "upload_mbps": 12.0}, {}, "P02", "ya"),
        ("V03", "25 ms, download 10 Mbps, upload 12 Mbps", {"latensi_ms": 25.0, "download_mbps": 10.0, "upload_mbps": 12.0}, {}, "P02", "ya"),
        ("V04", "65 ms, download 20 Mbps, upload 15 Mbps", {"latensi_ms": 65.0, "download_mbps": 20.0, "upload_mbps": 15.0}, {}, "P02", "ya"),
        ("V05", "130 ms, download 18 Mbps, upload 15 Mbps", {"latensi_ms": 130.0, "download_mbps": 18.0, "upload_mbps": 15.0}, {}, "P03", "ya"),
        ("V06", "50 ms, download 5 Mbps, ramai (G09 = 1,0)", {"latensi_ms": 50.0, "download_mbps": 5.0, "upload_mbps": 12.0}, {"G09": 1.0}, "P03", "ya"),
        ("V07", "25 ms, download 7 Mbps, sendiri (G17 = 1,0)", {"latensi_ms": 25.0, "download_mbps": 7.0, "upload_mbps": 12.0}, {"G17": 1.0}, "P02", "ya"),
        ("V08", "25 ms, download 18 Mbps, upload 4 Mbps", {"latensi_ms": 25.0, "download_mbps": 18.0, "upload_mbps": 4.0}, {}, "P03", "ya"),
        ("V09", "80 ms, download 8 Mbps, ping router tinggi (0,8)", {"latensi_ms": 80.0, "download_mbps": 8.0, "upload_mbps": 12.0}, {"G09": 0.8, "G10": 0.8, "G15": 1.0}, "P04", "ya"),
        ("V10", "90 ms, ping router tinggi (1,0), muncul lagi (G16)", {"latensi_ms": 90.0, "download_mbps": 10.0, "upload_mbps": 12.0}, {"G10": 1.0, "G16": 1.0}, "P04", "ya"),
        ("V11", "110 ms, ping keluar tinggi (G11 = 1,0)", {"latensi_ms": 110.0, "download_mbps": 12.0, "upload_mbps": 12.0}, {"G11": 1.0}, "P05", "ya"),
        ("V12", "30 ms, hanya gim/situs tertentu lambat (G12 = 0,8)", {"latensi_ms": 30.0, "download_mbps": 20.0, "upload_mbps": 15.0}, {"G12": 0.8}, "P06", "ya"),
        ("V13", "125 ms, sinyal Wi-Fi terganggu (G13 = 1,0)", {"latensi_ms": 125.0, "download_mbps": 12.0, "upload_mbps": 12.0}, {"G13": 1.0}, "P07", "ya"),
        ("V14", "120 ms, kapasitas penuh (G14 = 1,0), sinyal aman", {"latensi_ms": 120.0, "download_mbps": 12.0, "upload_mbps": 12.0}, {"G14": 1.0}, "P08", "ya"),
        ("V15", "35 ms (perbatasan), download 15 Mbps, upload 12 Mbps", {"latensi_ms": 35.0, "download_mbps": 15.0, "upload_mbps": 12.0}, {}, "P02 (30-40 ms cukup)", "tidak"),
        ("V16", "25 ms, download 9 Mbps (transisi), ramai (G09 = 1,0)", {"latensi_ms": 25.0, "download_mbps": 9.0, "upload_mbps": 12.0}, {"G09": 1.0}, "P03 (< 10 Mbps ramai sangat buruk)", "tidak"),
        ("V17", "85 ms (transisi), kapasitas penuh (G14 = 1,0), sinyal normal", {"latensi_ms": 85.0, "download_mbps": 18.0, "upload_mbps": 15.0}, {"G14": 1.0}, "P08 (kapasitas penuh)", "tidak"),
        ("V18", "115 ms, ping router tinggi (0,8) & ping keluar tinggi (0,8)", {"latensi_ms": 115.0, "download_mbps": 12.0, "upload_mbps": 12.0}, {"G10": 0.8, "G11": 0.8}, "P04 (cek bertahap dari router)", "tidak"),
        ("V19", "22 ms, download 7,5 Mbps, upload 9,4 Mbps (G09/G17 = 0), dugaan kabel LAN putus", {"latensi_ms": 22.0, "download_mbps": 7.5, "upload_mbps": 9.4}, {}, "di luar domain: kabel/perangkat klien", "tidak"),
        ("V20", "38 ms, download 7 Mbps, upload 9,5 Mbps (G09/G17 = 0), router rusak permanen", {"latensi_ms": 38.0, "download_mbps": 7.0, "upload_mbps": 9.5}, {}, "di luar domain: ganti perangkat", "tidak"),
    ]


def main() -> None:
    kb = muat_kb()

    print("=== 7.1 SEPULUH KASUS UJI ===")
    for item in daftar_kasus_uji():
        res = jalankan_kasus(kb, item["terukur"], item["observasi"])
        tind = ", ".join(t["id"] for t in res["tindakan"]) if res["tindakan"] else "rujuk"
        print(
            f"{item['kode']} | {item['jenis']} | {format_hasil_ringkas(kb, res)} | "
            f"{tind} | {res['fis']['z_star']:.1f} | {item['yang_diuji']}"
        )

    print("\n=== 7.2 DUA PULUH SKENARIO UJI KESESUAIAN ===")
    cocok = 0
    for kode, ringkas, terukur, obs, pakar, sesuai in daftar_skenario_validasi():
        res = jalankan_kasus(kb, terukur, obs)
        hasil_sys = format_hasil_validasi(res)
        if sesuai == "ya":
            cocok += 1
        print(f"{kode} | {ringkas} | {hasil_sys} | {pakar} | {sesuai}")
    print(f"Kesesuaian: {cocok} dari 20 = {cocok * 5}%")


if __name__ == "__main__":
    main()
