import json
from pathlib import Path
from typing import Dict, List, Tuple


def mu_bahu_kiri(x: float, a: float, b: float) -> float:
    if x <= a:
        return 1.0
    if x >= b:
        return 0.0
    return (b - x) / (b - a)


def mu_bahu_kanan(x: float, a: float, b: float) -> float:
    if x <= a:
        return 0.0
    if x >= b:
        return 1.0
    return (x - a) / (b - a)


def mu_segitiga(x: float, a: float, b: float, c: float) -> float:
    if x <= a or x >= c:
        return 0.0
    if x == b:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)


def mu_trapesium(x: float, a: float, b: float, c: float, d: float) -> float:
    if x <= a or x >= d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / (b - a)
    return (d - x) / (d - c)


def fuzzifikasi_gejala(kb: dict, terukur: Dict[str, float]) -> Dict[str, float]:
    hasil: Dict[str, float] = {}
    for g in kb["gejala"]:
        if g["tipe"] != "terukur_fuzzy":
            continue
        x = terukur[g["variabel"]]
        kurva = g["kurva"]
        t = g["titik"]
        if kurva == "bahu_kiri":
            hasil[g["kode"]] = mu_bahu_kiri(x, t[0], t[1])
        elif kurva == "bahu_kanan":
            hasil[g["kode"]] = mu_bahu_kanan(x, t[0], t[1])
        elif kurva == "segitiga":
            hasil[g["kode"]] = mu_segitiga(x, t[0], t[1], t[2])
        elif kurva == "trapesium":
            hasil[g["kode"]] = mu_trapesium(x, t[0], t[1], t[2], t[3])
    return hasil


def gabung_cf(cf1: float, cf2: float) -> float:
    if cf1 >= 0 and cf2 >= 0:
        return cf1 + cf2 * (1.0 - cf1)
    if cf1 < 0 and cf2 < 0:
        return cf1 + cf2 * (1.0 + cf1)
    return (cf1 + cf2) / (1.0 - min(abs(cf1), abs(cf2)))


def hitung_cf_aturan(kb: dict, cf_user: Dict[str, float]) -> Tuple[List[dict], Dict[str, float]]:
    ambang = kb["ambang_premis"]
    detail: List[dict] = []
    cf_masalah: Dict[str, float] = {m["kode"]: 0.0 for m in kb["masalah"]}
    sudah_ada: Dict[str, bool] = {m["kode"]: False for m in kb["masalah"]}

    for r in kb["aturan_diagnosis"]:
        premis = [cf_user.get(k, 0.0) for k in r["if"]]
        nilai_min = min(premis)
        if nilai_min < ambang:
            detail.append({"id": r["id"], "then": r["then"], "min": nilai_min, "cf": 0.0, "terpicu": False})
            continue
        cf_r = r["cf"] * nilai_min
        detail.append({"id": r["id"], "then": r["then"], "min": nilai_min, "cf": cf_r, "terpicu": True})
        tujuan = r["then"]
        if not sudah_ada[tujuan]:
            cf_masalah[tujuan] = cf_r
            sudah_ada[tujuan] = True
        else:
            cf_masalah[tujuan] = gabung_cf(cf_masalah[tujuan], cf_r)

    return detail, cf_masalah


def pilih_tindakan(kb: dict, masalah_aktif: List[str], cf_user: Dict[str, float]) -> List[dict]:
    ambang = kb["ambang_premis"]
    terpilih: List[dict] = []
    for p in masalah_aktif:
        kandidat = []
        for t in kb["aturan_tindakan"]:
            if p not in t["if"]:
                continue
            lain = [g for g in t["if"] if g != p]
            if all(cf_user.get(g, 0.0) >= ambang for g in lain):
                kandidat.append(t)
        if kandidat:
            kandidat.sort(key=lambda item: item["syarat"], reverse=True)
            terpilih.append(kandidat[0])
    return terpilih


def fis_sugeno_prioritas(keyakinan_k: float, latensi_l: float) -> dict:
    mu_k_rendah = mu_bahu_kiri(keyakinan_k, 40.0, 80.0)
    mu_k_tinggi = mu_bahu_kanan(keyakinan_k, 40.0, 80.0)
    mu_l_cepat = mu_bahu_kiri(latensi_l, 30.0, 100.0)
    mu_l_tinggi = mu_bahu_kanan(latensi_l, 30.0, 100.0)

    aturan = [
        ("TINGGI & TINGGI", min(mu_k_tinggi, mu_l_tinggi), 90.0),
        ("TINGGI & CEPAT", min(mu_k_tinggi, mu_l_cepat), 60.0),
        ("RENDAH & TINGGI", min(mu_k_rendah, mu_l_tinggi), 50.0),
        ("RENDAH & CEPAT", min(mu_k_rendah, mu_l_cepat), 20.0),
    ]
    total_alpha = sum(a for _, a, _ in aturan)
    total_az = sum(a * z for _, a, z in aturan)
    z_star = total_az / total_alpha if total_alpha > 0 else 0.0
    return {
        "mu": {
            "k_rendah": mu_k_rendah,
            "k_tinggi": mu_k_tinggi,
            "l_cepat": mu_l_cepat,
            "l_tinggi": mu_l_tinggi,
        },
        "aturan": aturan,
        "total_alpha": total_alpha,
        "total_az": total_az,
        "z_star": z_star,
    }


def jalankan_kasus(kb: dict, terukur: Dict[str, float], observasi: Dict[str, float]) -> dict:
    cf_user = fuzzifikasi_gejala(kb, terukur)
    cf_user.update(observasi)
    detail_aturan, cf_masalah = hitung_cf_aturan(kb, cf_user)

    ambang = kb["ambang_premis"]
    kualitas = [m["kode"] for m in kb["masalah"] if m["kelompok"] == "kualitas" and cf_masalah[m["kode"]] >= ambang]
    gangguan = [m["kode"] for m in kb["masalah"] if m["kelompok"] == "gangguan" and cf_masalah[m["kode"]] >= ambang]
    kualitas.sort(key=lambda k: cf_masalah[k], reverse=True)
    gangguan.sort(key=lambda k: cf_masalah[k], reverse=True)

    masalah_utama: List[str] = []
    if kualitas:
        masalah_utama.append(kualitas[0])
    if gangguan:
        masalah_utama.append(gangguan[0])

    tindakan = pilih_tindakan(kb, masalah_utama, cf_user)

    cf_buruk_atau_gangguan = max(
        [cf_masalah["P03"]] + [cf_masalah[g] for g in gangguan],
        default=0.0,
    )
    fis = fis_sugeno_prioritas(cf_buruk_atau_gangguan * 100.0, terukur["latensi_ms"])

    return {
        "cf_user": cf_user,
        "detail_aturan": detail_aturan,
        "cf_masalah": cf_masalah,
        "kualitas_teratas": kualitas[0] if kualitas else None,
        "gangguan_teratas": gangguan[0] if gangguan else None,
        "tindakan": tindakan,
        "fis": fis,
    }


class Konsultasi:
    """Backward chaining per tujuan (goal); gejala terukur difuzzifikasi dan gejala observasi ditanya bila perlu."""

    def __init__(
        self,
        kb: dict,
        terukur: Dict[str, float],
        jawaban: Dict[str, float],
        cetak: bool = False,
        mengapa_pada: str | None = None,
    ) -> None:
        self.kb = kb
        self.terukur = terukur
        self.jawaban = jawaban
        self.cetak = cetak
        self.mengapa_pada = mengapa_pada
        self.gejala_map = {g["kode"]: g for g in kb["gejala"]}
        self.masalah_map = {m["kode"]: m for m in kb["masalah"]}
        self.ambang = kb["ambang_premis"]
        self.fuzzy_cache = fuzzifikasi_gejala(kb, terukur)
        self.wm: Dict[str, float] = {}
        self.ditanya: List[str] = []
        self.hasil: Dict[str, float] = {}
        self.jejak: List[Tuple[dict, float, float, float]] = []

    def tanya(self, g: str, aturan: dict) -> float:
        if g in self.wm:
            return self.wm[g]
        info = self.gejala_map[g]
        if info["tipe"] == "terukur_fuzzy":
            cf = self.fuzzy_cache[g]
            nilai = self.terukur[info["variabel"]]
            teks = f"(ukur) {info['variabel']} = {nilai} -> mu = {cf:.2f}"
        else:
            cf = self.jawaban.get(g, 0.0)
            teks = f"CF user {cf}"
        if self.cetak and g == self.mengapa_pada:
            tujuan_nama = self.masalah_map[aturan["then"]]["nama"]
            print(f"  SISTEM : {info.get('pertanyaan', info['nama'])}  PENGGUNA: MENGAPA?")
            print(f"  SISTEM : Sedang memeriksa {aturan['id']} ({tujuan_nama}).")
            sudah = [x for x in aturan["if"] if x in self.wm]
            if sudah:
                bukti = ", ".join(self.gejala_map[x]["nama"].lower() for x in sudah)
                print(f"           Sudah terbukti: {bukti}.")
            print(f"           Bila gejala ini ada, dugaan {tujuan_nama.lower()} makin meyakinkan.")
        if self.cetak:
            print(f"  TANYA  {g} {info['nama']} -> {teks}")
        self.wm[g] = cf
        self.ditanya.append(g)
        return cf

    def jalankan(self) -> "Konsultasi":
        for m in self.kb["masalah"]:
            goal = m["kode"]
            for r in [x for x in self.kb["aturan_diagnosis"] if x["then"] == goal]:
                premis = 1.0
                for g in r["if"]:
                    premis = min(premis, self.tanya(g, r))
                    if premis < self.ambang:
                        break
                if premis < self.ambang:
                    if self.cetak:
                        print(f"  {r['id']} tidak terpicu (premis {premis:.2f} < {self.ambang})")
                    continue
                c = premis * r["cf"]
                lama = self.hasil.get(goal)
                self.hasil[goal] = c if lama is None else gabung_cf(lama, c)
                self.jejak.append((r, premis, c, self.hasil[goal]))
                if self.cetak:
                    tambahan = "" if lama is None else f", gabung {lama:.4f} -> {self.hasil[goal]:.4f}"
                    print(f"  {r['id']} terpicu: {premis:.2f} x {r['cf']:.2f} = {c:.4f}{tambahan}")
        self._tindakan = self.tindakan_terpilih()
        return self

    def urutan(self) -> List[Tuple[str, float]]:
        return sorted(self.hasil.items(), key=lambda x: x[1], reverse=True)

    def tindakan_terpilih(self) -> List[dict]:
        if hasattr(self, "_tindakan"):
            return self._tindakan
        kualitas = [m["kode"] for m in self.kb["masalah"] if m["kelompok"] == "kualitas" and self.hasil.get(m["kode"], 0.0) >= self.ambang]
        gangguan = [m["kode"] for m in self.kb["masalah"] if m["kelompok"] == "gangguan" and self.hasil.get(m["kode"], 0.0) >= self.ambang]
        kualitas.sort(key=lambda k: self.hasil[k], reverse=True)
        gangguan.sort(key=lambda k: self.hasil[k], reverse=True)
        aktif = ([kualitas[0]] if kualitas else []) + ([gangguan[0]] if gangguan else [])
        for t in self.kb["aturan_tindakan"]:
            if any(p in t["if"] for p in aktif):
                for g in t["if"]:
                    if g in self.gejala_map:
                        self.tanya(g, {"id": t["id"], "if": t["if"], "then": aktif[0]})
        return pilih_tindakan(self.kb, aktif, self.wm)

    def fis(self) -> dict:
        gangguan = [m["kode"] for m in self.kb["masalah"] if m["kelompok"] == "gangguan"]
        cf_max = max([self.hasil.get("P03", 0.0)] + [self.hasil.get(g, 0.0) for g in gangguan], default=0.0)
        return fis_sugeno_prioritas(cf_max * 100.0, self.terukur["latensi_ms"])


def laporan(k: Konsultasi) -> str:
    """Format penjelasan BAGAIMANA: CF masalah, aturan & sumber pakar, tindakan, dan prioritas FIS."""
    baris: List[str] = []
    if not k.urutan():
        baris.append("Tidak ada kesimpulan yang melewati ambang. Rujuk pemeriksaan manual.")
    for p, cf in k.urutan():
        baris.append(f"{p} ({k.masalah_map[p]['nama']}): {cf * 100:.1f}%")
        for r, _premis, c, _total in k.jejak:
            if r["then"] == p:
                gej = " DAN ".join(k.gejala_map[g]["nama"].lower() for g in r["if"])
                baris.append(f"  {r['id']} (+{c:.2f}): {gej}  [{r['sumber']}]")
    tindakan = k.tindakan_terpilih()
    if tindakan:
        for t in tindakan:
            baris.append(f"Tindakan ({t['id']}): {t['tindakan']}")
    else:
        baris.append("Tindakan: Rujuk pemeriksaan teknis lanjutan.")
    baris.append(f"Prioritas penanganan: {k.fis()['z_star']:.1f}/100")
    return "\n".join(baris)


if __name__ == "__main__":
    kb_path = Path(__file__).with_name("basis_pengetahuan.json")
    kb = json.loads(kb_path.read_text(encoding="utf-8"))

    print("=== KONSULTASI: Kasus 1 Bab 5 ===")
    k = Konsultasi(
        kb,
        terukur={"latensi_ms": 90.0, "download_mbps": 8.0, "upload_mbps": 12.0},
        jawaban={"G09": 1.0, "G10": 0.8, "G13": 0.6, "G14": 0.4, "G15": 1.0},
        cetak=True,
        mengapa_pada="G10",
    ).jalankan()
    print(f"\nditanya {len(k.ditanya)} dari {len(kb['gejala'])} gejala: {k.ditanya}\n")
    print(laporan(k))
