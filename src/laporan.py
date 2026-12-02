"""Laporan dan pemeriksaan kualitas graf sanksi.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa konsistensi tabel simpul dan relasi, menyusun
laporan Markdown, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import networkx as nx
import pandas as pd

from src import graf


def cek_kualitas(simpul: pd.DataFrame, relasi: pd.DataFrame) -> pd.DataFrame:
    """Pemeriksaan kualitas simpul dan relasi: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Jumlah simpul", len(simpul), len(simpul) == 0)
    catat("Jumlah relasi", len(relasi), False)
    if simpul.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    dobel = int(simpul["id"].duplicated().sum())
    catat("ID simpul ganda", dobel, dobel > 0)

    nama_kosong = int(simpul["nama"].fillna("").astype(str).str.strip().eq("").sum())
    catat("Nama simpul kosong", nama_kosong, nama_kosong > 0)

    tersanksi = pd.to_numeric(simpul["tersanksi"], errors="coerce")
    tersanksi_aneh = int((~tersanksi.isin([0, 1])).sum())
    catat("Kolom tersanksi bukan 0/1", tersanksi_aneh, tersanksi_aneh > 0)

    kapal = simpul[simpul["tipe"] == "Vessel"]
    imo = kapal["imo"].fillna("").astype(str).str.strip() if "imo" in kapal else pd.Series("", index=kapal.index)
    mmsi = kapal["mmsi"].fillna("").astype(str).str.strip() if "mmsi" in kapal else pd.Series("", index=kapal.index)
    tanpa_id = int((imo.eq("") & mmsi.eq("")).sum())
    catat("Kapal tanpa IMO dan MMSI", tanpa_id, tanpa_id > 0)

    if not relasi.empty:
        relasi_dobel = int(relasi["id"].duplicated().sum())
        catat("ID relasi ganda", relasi_dobel, relasi_dobel > 0)
        dikenal = set(simpul["id"])
        menggantung = int((~relasi["sumber"].isin(dikenal) | ~relasi["tujuan"].isin(dikenal)).sum())
        catat("Relasi ke simpul yang tidak ada", menggantung, menggantung > 0)
        persen = pd.to_numeric(relasi["persen"], errors="coerce")
        persen_aneh = int(((persen < 0) | (persen > 100)).sum())
        catat("Persen kepemilikan di luar 0–100", persen_aneh, persen_aneh > 0)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])


def laporan_markdown(H: nx.Graph, simpul: pd.DataFrame, relasi: pd.DataFrame, n_teratas: int = 5) -> str:
    """Laporan Markdown: angka utama graf, negara dan program sanksi teratas, hub terbesar."""
    baris = ["# Gotham Lite: graf jaringan sanksi", ""]
    if simpul.empty:
        baris.append("_Tidak ada data._")
        return "\n".join(baris)
    r = graf.ringkasan(H, simpul, relasi)
    baris += [
        f"- Simpul: **{r['simpul']:,}** (orang {r['orang']:,}, perusahaan {r['perusahaan']:,}, kapal {r['kapal']:,})",
        f"- Relasi: **{r['relasi']:,}**; komponen terhubung **{r['komponen']:,}**, terbesar **{r['komponen_terbesar']:,}** simpul",
        f"- Tersanksi langsung: **{r['tersanksi']:,}**; terkait tanpa sanksi: **{r['tidak_tersanksi']:,}**",
        f"- Derajat rata-rata **{r['derajat_rata']:.1f}**, maksimum **{r['derajat_maks']}**",
    ]
    for kalimat in graf.temuan_cepat(H, simpul):
        baris.append(f"- {kalimat}")
    negara = graf.hitung_per_negara(simpul, n_teratas)
    baris += ["", "## Negara teratas", "", "| Negara | Entitas |", "|---|---|"]
    baris += [f"| {n.negara} | {int(n.jumlah):,} |" for n in negara.itertuples()]
    program = graf.hitung_program(simpul, n_teratas)
    baris += ["", "## Program sanksi teratas", "", "| Program | Entitas |", "|---|---|"]
    baris += [f"| {p.program} | {int(p.jumlah):,} |" for p in program.itertuples()]
    hub = graf.peringkat_hub(H, simpul, n_teratas) if hasattr(graf, "peringkat_hub") else pd.DataFrame()
    if not hub.empty:
        baris += ["", "## Hub terbesar", "", "| Nama | Tipe | Relasi |", "|---|---|---|"]
        baris += [f"| {h['nama']} | {h['tipe']} | {int(h['derajat'])} |" for _, h in hub.iterrows()]
    baris += ["", "_Sumber: OpenSanctions (CC BY-NC 4.0); diolah di Gotham Lite._"]
    return "\n".join(baris)


def teks_bagikan(H: nx.Graph, simpul: pd.DataFrame, relasi: pd.DataFrame, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum graf, siap ditempel ke media sosial."""
    if simpul.empty:
        return "Gotham Lite: belum ada data graf sanksi yang dimuat."
    r = graf.ringkasan(H, simpul, relasi)
    negara = graf.hitung_per_negara(simpul, 1)
    teks = (
        f"Gotham Lite: {r['simpul']:,} entitas dan {r['relasi']:,} relasi dari OpenSanctions, {r['tersanksi']:,} tersanksi langsung "
        f"dan {r['kapal']:,} kapal. Komponen terbesar {r['komponen_terbesar']:,} simpul."
    )
    if not negara.empty:
        teks += f" Negara teratas: {negara.iloc[0]['negara']}."
    teks += " #sanksi #OSINT"
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks
