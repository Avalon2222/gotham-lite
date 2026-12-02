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
