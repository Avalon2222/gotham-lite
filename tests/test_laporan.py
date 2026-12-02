"""Tes src/laporan.py: cek kualitas, laporan Markdown, teks bagikan."""
import pandas as pd

from src import graf, laporan


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def test_cek_kualitas_data_uji_bersih(simpul_kecil, relasi_kecil):
    hasil = _idx(laporan.cek_kualitas(simpul_kecil, relasi_kecil))
    assert hasil.loc["Jumlah simpul", "nilai"] == str(len(simpul_kecil))
    assert hasil.loc["Jumlah relasi", "nilai"] == str(len(relasi_kecil))
    assert hasil.loc["ID simpul ganda", "status"] == "ok"
    assert hasil.loc["Relasi ke simpul yang tidak ada", "status"] == "ok"
    assert hasil.loc["Persen kepemilikan di luar 0–100", "status"] == "ok"


def test_cek_kualitas_menangkap_masalah(simpul_kecil, relasi_kecil):
    simpul = simpul_kecil.copy().reset_index(drop=True)
    relasi = relasi_kecil.copy().reset_index(drop=True)
    simpul.loc[1, "id"] = simpul.loc[0, "id"]
    simpul.loc[2, "nama"] = ""
    simpul.loc[3, "tersanksi"] = 2
    relasi.loc[1, "id"] = relasi.loc[0, "id"]
    relasi.loc[2, "tujuan"] = "TIDAK-ADA"
    relasi.loc[0, "persen"] = 150.0
    hasil = _idx(laporan.cek_kualitas(simpul, relasi))
    assert hasil.loc["ID simpul ganda", "nilai"] == "1"
    assert hasil.loc["Nama simpul kosong", "status"] == "perhatian"
    assert hasil.loc["Kolom tersanksi bukan 0/1", "nilai"] == "1"
    assert hasil.loc["ID relasi ganda", "nilai"] == "1"
    assert hasil.loc["Relasi ke simpul yang tidak ada", "nilai"] == "3"  # C1 hilang karena ID ganda (r1, r2) + tujuan palsu (r3)
    assert hasil.loc["Persen kepemilikan di luar 0–100", "nilai"] == "1"


def test_cek_kualitas_kapal_tanpa_identitas(simpul_kecil, relasi_kecil):
    simpul = simpul_kecil.copy()
    kapal = simpul["tipe"] == "Vessel"
    assert kapal.any()
    simpul.loc[kapal, ["imo", "mmsi"]] = ""
    hasil = _idx(laporan.cek_kualitas(simpul, relasi_kecil))
    assert hasil.loc["Kapal tanpa IMO dan MMSI", "nilai"] == str(int(kapal.sum()))
    assert len(laporan.cek_kualitas(simpul.iloc[0:0], relasi_kecil)) == 2


def test_laporan_markdown_lengkap(H, simpul_kecil, relasi_kecil):
    teks = laporan.laporan_markdown(H, simpul_kecil, relasi_kecil)
    r = graf.ringkasan(H, simpul_kecil, relasi_kecil)
    assert teks.startswith("# Gotham Lite: graf jaringan sanksi")
    assert f"Simpul: **{r['simpul']}**" in teks and f"Relasi: **{r['relasi']}**" in teks
    assert "## Negara teratas" in teks and "## Program sanksi teratas" in teks
    assert "| Rusia |" in teks or "| Russia |" in teks


def test_laporan_markdown_kosong(H, relasi_kecil):
    kosong = pd.DataFrame(columns=["id", "tipe", "nama", "tersanksi", "negara", "program"])
    assert "Tidak ada data" in laporan.laporan_markdown(H, kosong, relasi_kecil)


def test_teks_bagikan_lengkap_dan_dipotong(H, simpul_kecil, relasi_kecil):
    teks = laporan.teks_bagikan(H, simpul_kecil, relasi_kecil)
    r = graf.ringkasan(H, simpul_kecil, relasi_kecil)
    assert teks.startswith(f"Gotham Lite: {r['simpul']} entitas dan {r['relasi']} relasi dari OpenSanctions, {r['tersanksi']} tersanksi langsung")
    assert "Negara teratas:" in teks and teks.endswith("#sanksi #OSINT") and len(teks) <= 280
    pendek = laporan.teks_bagikan(H, simpul_kecil, relasi_kecil, batas=40)
    assert len(pendek) <= 40 and pendek.endswith("…")


def test_teks_bagikan_kosong(H, relasi_kecil):
    kosong = pd.DataFrame(columns=["id", "tipe", "nama", "tersanksi", "negara", "program"])
    assert "belum ada data" in laporan.teks_bagikan(H, kosong, relasi_kecil)
