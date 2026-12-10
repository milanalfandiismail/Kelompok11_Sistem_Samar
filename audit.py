"""Pemeriksaan anomali basis pengetahuan (mengacu pada Bab 4.6 slide contoh)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_kb(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def audit_kb(kb: dict[str, Any]) -> list[tuple[str, str]]:
    """Periksa 7 jenis anomali: redundan, subsumsi, konflik, sirkular, tak terjangkau, buntu, tak lengkap."""
    temuan: list[tuple[str, str]] = []

    gejala_valid = {g["kode"] for g in kb["gejala"]}
    masalah_valid = {m["kode"] for m in kb["masalah"]}
    aturan = kb["aturan_diagnosis"]
    tindakan = kb["aturan_tindakan"]

    kesimpulan_diagnosis = {r["then"] for r in aturan}

    # 1-3. Redundan, Subsumsi, Konflik antar aturan diagnosis
    for i, a in enumerate(aturan):
        premis_a = set(a["if"])
        for b in aturan[i + 1 :]:
            premis_b = set(b["if"])
            if premis_a == premis_b:
                if a["then"] == b["then"]:
                    temuan.append(("REDUNDAN", f"{a['id']} dan {b['id']}: syarat dan kesimpulan sama"))
                else:
                    temuan.append(("KONFLIK", f"{a['id']} dan {b['id']}: syarat sama, {a['then']} lawan {b['then']}"))
            elif a["then"] == b["then"]:
                if premis_a < premis_b:
                    temuan.append(("SUBSUMSI", f"{b['id']} tertelan {a['id']}"))
                elif premis_b < premis_a:
                    temuan.append(("SUBSUMSI", f"{a['id']} tertelan {b['id']}"))

    # 4. Sirkular pada graf aturan diagnosis
    graph: dict[str, set[str]] = {}
    for r in aturan:
        for p in r["if"]:
            graph.setdefault(p, set()).add(r["then"])

    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str, trail: list[str]) -> None:
        visiting.add(node)
        for nxt in graph.get(node, ()):
            if nxt in visiting:
                temuan.append(("SIRKULAR", f"{' -> '.join(trail + [nxt])}"))
            elif nxt not in visited:
                dfs(nxt, trail + [nxt])
        visiting.remove(node)
        visited.add(node)

    for node in list(graph):
        if node not in visited:
            dfs(node, [node])

    # 5. Tak terjangkau: premis bukan gejala input & tidak pernah disimpulkan aturan lain
    for r in aturan:
        for p in r["if"]:
            if p not in gejala_valid and p not in kesimpulan_diagnosis:
                temuan.append(("TAK TERJANGKAU", f"{r['id']}: {p} tidak pernah ditanya maupun disimpulkan"))

    # 6. Buntu: kesimpulan bukan tujuan akhir (Pxx) dan tidak dipakai premis aturan lain
    semua_premis = {p for r in aturan for p in r["if"]} | {p for t in tindakan for p in t["if"]}
    for r in aturan:
        if r["then"] not in masalah_valid and r["then"] not in semua_premis:
            temuan.append(("BUNTU", f"{r['id']}: {r['then']} bukan tujuan dan tidak dipakai aturan lain"))

    # 7. Tak lengkap: setiap masalah harus punya minimal satu aturan tindakan
    masalah_punya_tindakan = {p for t in tindakan for p in t["if"] if p in masalah_valid}
    for m in kb["masalah"]:
        if m["kode"] not in masalah_punya_tindakan:
            temuan.append(("TAK LENGKAP", f"{m['kode']} tidak punya aturan tindakan"))

    return temuan


def main() -> None:
    kb_path = Path(__file__).with_name("basis_pengetahuan.json")
    kb = load_kb(kb_path)
    temuan = audit_kb(kb)
    print("=== AUDIT BASIS PENGETAHUAN ===")
    if not temuan:
        print("0 temuan")
    else:
        for jenis, ket in temuan:
            print(f"{jenis:<15} {ket}")


if __name__ == "__main__":
    main()
