"""Jembatan ke komponen ``ambil_ais``: browser pengunjung mengambil data AIS, Python menerima hasilnya.

Open Waters AIS membatasi 20 permintaan per menit per alamat. Kalau server yang mengambil, semua pengunjung
aplikasi berbagi satu jatah; lewat browser, tiap pengunjung memakai jatahnya sendiri.
"""

from __future__ import annotations

from pathlib import Path

import streamlit.components.v1 as components

_komponen = components.declare_component("ambil_ais", path=str(Path(__file__).resolve().parent / "ambil_ais"))


def ambil(urls: list[str], nomor: int, key: str = "ambil_ais") -> dict | None:
    """Jawaban permintaan ke-``nomor``: {"nomor", "fitur", "galat"}, atau None selama belum tiba.

    Permintaan hanya dikirim saat ``nomor`` berubah. Begitu jawabannya tiba, Streamlit menjalankan ulang halaman.
    """
    jawaban = _komponen(urls=urls, nomor=nomor, key=key, default=None)
    return jawaban if isinstance(jawaban, dict) and jawaban.get("nomor") == nomor else None
