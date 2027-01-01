import pandas as pd
import pytest

from src import ais, ais_browser


def _fitur(mmsi=351000001, lat=1.2, lon=103.8, **p):
    """Fitur seperti jawaban Open Waters AIS; nilai None dihilangkan, sama seperti API aslinya."""
    isi = {"kind": "vessel", "mmsi": mmsi, "name": "TANKER ALPHA", "sog": 12.5, "cog": 90, "nav_status": 0,
           "position_at": "2026-11-05T10:00:00Z", **p}
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {k: v for k, v in isi.items() if v is not None}}


def test_url_mmsi_sepuluh_per_permintaan():
    banyak = [str(100000000 + i) for i in range(250)]
    urls = ais.url_mmsi(banyak, "6h")
    assert len(urls) == 20  # batas 20 permintaan per menit
    assert urls[0] == f"{ais.URL_API}?mmsi={','.join(banyak[:10])}&max_age=6h&max_age_moving=6h"
    assert ais.url_mmsi(["123", "", "351000001.0"]) == [f"{ais.URL_API}?mmsi=351000001&max_age=24h&max_age_moving=24h"]
    assert ais.url_mmsi([]) == []


def test_urai_fitur_normal():
    b = ais.urai_fitur(_fitur(name="TANKER ALPHA@@@"))
    assert (b["mmsi"], b["nama_ais"]) == ("351000001", "TANKER ALPHA")
    assert (b["lat"], b["lon"], b["sog_knot"], b["cog"]) == (1.2, 103.8, 12.5, 90)
    assert b["status_nav"] == "berlayar dengan mesin"


def test_urai_fitur_nilai_kosong_atau_di_luar_rentang():
    b = ais.urai_fitur(_fitur(name=None, sog=None, cog=None, nav_status=None, position_at=None))
    assert (b["nama_ais"], b["sog_knot"], b["cog"], b["status_nav"], b["waktu_pesan"]) == ("", None, None, "", None)
    b = ais.urai_fitur(_fitur(sog=102.3, cog=360, nav_status=float("inf")))
    assert b["sog_knot"] is None and b["cog"] is None and b["status_nav"] == ""
    b = ais.urai_fitur(_fitur(sog=-1, cog=-5, nav_status=99))
    assert b["sog_knot"] is None and b["cog"] is None and b["status_nav"] == ""
    assert ais.urai_fitur(_fitur(nav_status=14))["status_nav"] == "kode 14"


@pytest.mark.parametrize("rusak", [
    _fitur(lat=91), _fitur(lon=181), _fitur(lat=0, lon=0), _fitur(lat=None), _fitur(mmsi=None),
    {"type": "Feature", "geometry": None, "properties": {"mmsi": 1}}, {}, None, "teks",
])
def test_urai_fitur_yang_tidak_dipakai(rusak):
    assert ais.urai_fitur(rusak) is None


def test_baca_jawaban_hanya_kapal_target_laporan_terbaru():
    jawaban = {"nomor": 1, "galat": [], "fitur": [
        _fitur(lat=1.5, position_at="2026-11-05T10:05:00Z"), _fitur(lat=1.0), _fitur(mmsi=999000009), _fitur(lat=95)]}
    df, gagal = ais.baca_jawaban(jawaban, ["351000001", "538000002"])
    assert gagal == 0 and list(df.columns) == ais.KOLOM
    assert list(df["mmsi"]) == ["351000001"] and df.loc[0, "lat"] == 1.5
    assert df.loc[0, "waktu_pesan"] == pd.Timestamp("2026-11-05 10:05", tz="UTC")


def test_baca_jawaban_tanpa_kapal_bukan_kesalahan():
    df, gagal = ais.baca_jawaban({"fitur": [], "galat": []}, ["351000001"])
    assert df.empty and list(df.columns) == ais.KOLOM and gagal == 0


def test_baca_jawaban_gagal_sebagian_dan_gagal_total():
    target = [str(351000000 + i) for i in range(20)]  # dua permintaan
    df, gagal = ais.baca_jawaban({"fitur": [_fitur()], "galat": ["HTTP 429"]}, target)
    assert len(df) == 1 and gagal == 1
    # permintaan yang berhasil memang tidak menemukan kapal: bukan gagal total
    assert ais.baca_jawaban({"fitur": [], "galat": ["HTTP 429"]}, target)[1] == 1
    with pytest.raises(ais.AisError, match="Tunggu semenit"):
        ais.baca_jawaban({"fitur": [], "galat": ["HTTP 429", "HTTP 429"]}, target)
    with pytest.raises(ais.AisError, match="Failed to fetch"):
        ais.baca_jawaban({"fitur": [], "galat": ["Failed to fetch"] * 2}, target)


def test_jawaban_browser_hanya_untuk_nomor_yang_diminta(monkeypatch):
    jawaban = {"nomor": 1, "fitur": [], "galat": []}
    monkeypatch.setattr(ais_browser, "_komponen", lambda **kw: jawaban)
    assert ais_browser.ambil(["u"], 1) == jawaban
    assert ais_browser.ambil(["u"], 2) is None


def _posisi():
    return ais.ke_dataframe([ais.urai_fitur(_fitur())])


def test_gabung_dengan_kapal():
    kapal = pd.DataFrame([{"id": "V1", "mmsi": "351000001", "nama": "Tanker Alpha", "bendera": "pa", "imo": "9000001",
                           "program": "EU-RUS", "jenis_kapal": "Crude Oil Tanker"},
                          {"id": "V2", "mmsi": "", "nama": "Tanpa MMSI", "bendera": "", "imo": "", "program": "",
                           "jenis_kapal": ""}])
    gabung = ais.gabung_dengan_kapal(_posisi(), kapal)
    assert gabung.loc[0, "nama"] == "Tanker Alpha" and gabung.loc[0, "bendera"] == "pa"
    assert ais.gabung_dengan_kapal(ais.ke_dataframe([]), kapal).empty


@pytest.mark.parametrize("mmsi", [" 351000001 ", "351000001.0"])
def test_gabung_mmsi_kapal_berspasi_atau_desimal(mmsi):
    kapal = pd.DataFrame([{"id": "V1", "mmsi": mmsi, "nama": "Tanker Alpha", "bendera": "pa", "imo": "", "program": "",
                           "jenis_kapal": ""}])
    assert ais.gabung_dengan_kapal(_posisi(), kapal).loc[0, "nama"] == "Tanker Alpha"


def test_pilih_mmsi():
    assert ais.pilih_mmsi(["351000001", "351000001", " 538000002 ", "123", "abcdefghi", ""]) == ["351000001", "538000002"]
    banyak = [str(100000000 + i) for i in range(250)]
    assert len(ais.pilih_mmsi(banyak)) == ais.MAKS_MMSI == 200
    assert ais.pilih_mmsi(banyak, maks=3) == banyak[:3]
    assert ais.pilih_mmsi([]) == []


def test_angka_aman():
    assert ais._angka("12.5") == 12.5
    assert ais._angka(None) is None and ais._angka("x") is None
    assert ais._angka(float("nan"), 0) == 0


def test_pilih_mmsi_float_dan_maks_nol():
    assert ais.pilih_mmsi(["273126430.0", 572469210.0, "273126430"]) == ["273126430", "572469210"]
    assert ais.pilih_mmsi(["273126430"], maks=0) == []


def test_sekarang_utc_punya_zona():
    assert ais.sekarang_utc().utcoffset().total_seconds() == 0


def test_teks_hover_kecepatan_kosong_bukan_nol():
    baris = {"nama": "Tanker Alpha", "nama_ais": "ALPHA", "bendera": "pa", "imo": "9187629", "mmsi": "351000001",
             "status_nav": "berlabuh jangkar", "sog_knot": None}
    teks = ais.teks_hover(baris, lambda k: {"pa": "Panama"}[k])
    assert teks.split("<br>") == ["Tanker Alpha", "Bendera: Panama", "IMO 9187629 · MMSI 351000001",
                                  "berlabuh jangkar", "Kecepatan tidak dilaporkan"]
    assert "0 knot" not in teks


def test_teks_hover_tanpa_imo_status_dan_nama_daftar():
    baris = pd.Series({"nama": float("nan"), "nama_ais": "GHOST", "bendera": float("nan"), "imo": float("nan"),
                       "mmsi": "273000002", "status_nav": "", "sog_knot": 12.345})
    assert ais.teks_hover(baris).split("<br>") == ["GHOST", "MMSI 273000002", "12.3 knot"]
