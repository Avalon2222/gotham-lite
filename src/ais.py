"""
src/ais.py - mencocokkan kapal tersanksi dengan posisi AIS terakhirnya (Open Waters AIS)
====================================================================================
AIS (Automatic Identification System) adalah sinyal radio yang wajib dipancarkan kapal besar:
identitas (MMSI), posisi, kecepatan, haluan. Open Waters AIS (openwaters.io) mengumpulkan sinyal yang
ditangkap penerima sukarelawan dan membuka posisi terakhir setiap kapal lewat HTTP, gratis dan tanpa kunci.

Ide tab "Live AIS": ambil MMSI kapal yang ada di daftar sanksi (dari data/simpul.csv.gz), tanyakan posisi
terakhirnya, dan tampilkan yang masih memancar belakangan ini. Tanpa kunci, satu permintaan memuat paling
banyak 10 MMSI dan satu alamat boleh mengirim 20 permintaan per menit, jadi sekali pencarian mencakup 200 kapal.
Kapal yang mematikan AIS (praktik umum "armada bayangan") tentu tidak akan muncul; itu sendiri sebuah temuan.

Permintaannya dikirim browser pengunjung (src/ais_browser.py). Sampai akhir 2026 tab ini memakai aliran
WebSocket aisstream.io, yang tutup permanen 31 Desember 2026.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pandas as pd

URL_API = "https://ais.openwaters.io/v1/vessels"
NAMA_SUMBER = "Open Waters AIS"
MMSI_PER_PERMINTAAN = 10  # batas satu permintaan tanpa kunci
MAKS_MMSI = 200  # 20 permintaan per menit x 10 MMSI
# Pilihan umur laporan di tab Live AIS -> nilai max_age untuk API.
UMUR_LAPORAN = {"1 jam": "1h", "6 jam": "6h", "24 jam": "24h", "3 hari": "72h"}
KOLOM = ["mmsi", "nama_ais", "lat", "lon", "sog_knot", "cog", "status_nav", "waktu_pesan"]

STATUS_NAV = {0: "berlayar dengan mesin", 1: "berlabuh jangkar", 2: "tidak terkendali", 3: "olah gerak terbatas",
              4: "terbatas sarat", 5: "tertambat", 6: "kandas", 7: "menangkap ikan", 8: "berlayar dengan layar",
              15: "tidak ditentukan"}


class AisError(RuntimeError):
    """Gagal mengambil data dari Open Waters AIS."""


def _angka(v, default=None):
    try:
        if v is None:
            return default
        f = float(v)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def _rentang(v, batas: float) -> float | None:
    """Nilai 0 sampai sebelum ``batas``. Di luar itu kode "tidak tersedia" menurut standar AIS, atau data rusak."""
    f = _angka(v)
    return None if f is None or not 0 <= f < batas else f


def _teks_mmsi(mmsi) -> str:
    """MMSI sebagai teks digit. Float 273126430.0 dulu jadi "273126430.0" dan tidak pernah cocok dengan target."""
    if not mmsi:
        return ""
    if isinstance(mmsi, float) and mmsi.is_integer():
        return str(int(mmsi))
    teks = str(mmsi).strip()
    return teks[:-2] if teks.endswith(".0") and teks[:-2].isdigit() else teks


def _status_nav(status: float | None) -> str:
    """Kode NavigationalStatus -> teks. Kode bukan bilangan bulat 0-15 (mis. inf) dianggap kosong."""
    if status is None or not (0 <= status <= 15) or status != int(status):
        return ""
    return STATUS_NAV.get(int(status), f"kode {int(status)}")


def pilih_mmsi(mmsi: list[str], maks: int = MAKS_MMSI) -> list[str]:
    """MMSI valid (9 digit), unik, urutan dipertahankan, dipotong pada ``maks`` (batas server)."""
    hasil: list[str] = []
    sudah: set[str] = set()
    for m in mmsi:
        # Batas dicek dulu supaya maks=0 benar-benar kosong.
        if len(hasil) >= maks:
            break
        m = str(m).strip()
        # MMSI dari kolom angka bisa terbaca float ("273126430.0").
        if m.endswith(".0"):
            m = m[:-2]
        if len(m) == 9 and m.isdigit() and m not in sudah:
            sudah.add(m)
            hasil.append(m)
    return hasil


def url_mmsi(mmsi: list[str], umur_maks: str = "24h") -> list[str]:
    """Alamat permintaan untuk daftar MMSI, 10 per permintaan. ``umur_maks`` berlaku untuk kapal diam maupun melaju."""
    daftar = pilih_mmsi(mmsi)
    return [
        f"{URL_API}?mmsi={','.join(daftar[i:i + MMSI_PER_PERMINTAAN])}&max_age={umur_maks}&max_age_moving={umur_maks}"
        for i in range(0, len(daftar), MMSI_PER_PERMINTAAN)
    ]


def urai_fitur(fitur: dict) -> dict | None:
    """Satu fitur GeoJSON -> baris posisi, atau None bila posisinya tidak masuk akal.

    API sudah membuang nilai "tidak tersedia" (SOG 102,3; COG 360), tetapi tetap diperiksa supaya satu nilai
    rusak tidak merusak peta.
    """
    if not isinstance(fitur, dict):
        return None
    p = fitur.get("properties") or {}
    titik = (fitur.get("geometry") or {}).get("coordinates") or []
    mmsi = _teks_mmsi(p.get("mmsi"))
    if not mmsi or len(titik) < 2:
        return None
    lon, lat = _angka(titik[0]), _angka(titik[1])
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        return None
    if lat == 0 and lon == 0:  # "Null Island": transponder belum dapat GPS, bukan posisi sungguhan
        return None
    waktu = p.get("position_at")
    return {
        "mmsi": mmsi,
        "nama_ais": str(p.get("name") or "").replace("@", "").strip(),
        "lat": lat,
        "lon": lon,
        "sog_knot": _rentang(p.get("sog"), 102.3),
        "cog": _rentang(p.get("cog"), 360),
        "status_nav": _status_nav(_angka(p.get("nav_status"))),
        "waktu_pesan": waktu if isinstance(waktu, str) else None,
    }


def baca_jawaban(jawaban: dict, mmsi_target: list[str]) -> tuple[pd.DataFrame, int]:
    """Jawaban browser -> (DataFrame kapal target, jumlah permintaan yang gagal).

    Sebagian permintaan boleh gagal (misalnya kena batas per menit); kalau semuanya gagal, AisError.
    """
    fitur, galat = jawaban.get("fitur") or [], jawaban.get("galat") or []
    if galat and not fitur and len(galat) >= len(url_mmsi(mmsi_target)):
        if "HTTP 429" in galat:
            raise AisError(f"Batas {NAMA_SUMBER} tercapai (200 kapal per menit). Tunggu semenit, lalu coba lagi.")
        raise AisError(f"Tidak bisa mengambil data {NAMA_SUMBER} ({galat[0]}).")
    target = set(pilih_mmsi(mmsi_target))
    return ke_dataframe([b for b in map(urai_fitur, fitur) if b and b["mmsi"] in target]), len(galat)


def ke_dataframe(baris: list[dict]) -> pd.DataFrame:
    """Satu baris per kapal; MMSI yang muncul dua kali memakai laporan terbaru."""
    if not baris:
        return pd.DataFrame(columns=KOLOM)
    df = pd.DataFrame(baris, columns=KOLOM)
    df["waktu_pesan"] = pd.to_datetime(df["waktu_pesan"], utc=True, errors="coerce")
    df = df.sort_values("waktu_pesan", kind="mergesort", na_position="first").drop_duplicates("mmsi", keep="last")
    return df.sort_values("mmsi").reset_index(drop=True)


def gabung_dengan_kapal(df_posisi: pd.DataFrame, kapal: pd.DataFrame) -> pd.DataFrame:
    """Sandingkan posisi AIS dengan data kapal tersanksi (nama di daftar, bendera, IMO, program)."""
    if df_posisi.empty:
        return df_posisi
    k = kapal[["mmsi", "nama", "bendera", "imo", "program", "jenis_kapal", "id"]].copy()
    # MMSI di data sanksi kadang berspasi atau tertulis "351000001.0"; samakan dengan MMSI dari AIS.
    k["mmsi"] = k["mmsi"].map(_teks_mmsi)
    k = k[k["mmsi"] != ""].drop_duplicates("mmsi")
    return df_posisi.merge(k, on="mmsi", how="left")


def _kosong(v) -> bool:
    return v is None or (not isinstance(v, str) and pd.isna(v)) or (isinstance(v, str) and not v.strip())


def teks_hover(baris: pd.Series | dict, nama_negara=lambda k: k) -> str:
    """Teks tooltip satu kapal di peta Live AIS.

    Kecepatan yang tidak dilaporkan (SOG 102,3 sudah jadi None) dulu tampil "0 knot", seolah kapal
    diam. Baris yang isinya kosong (IMO, status) dilewati supaya tidak ada "IMO  · MMSI" atau baris kosong.
    """
    nama = baris.get("nama")
    nama = baris.get("nama_ais") if _kosong(nama) else nama
    bagian = [str(nama) if not _kosong(nama) else f"MMSI {baris.get('mmsi')}"]
    bendera = baris.get("bendera")
    if not _kosong(bendera):
        bagian.append(f"Bendera: {nama_negara(bendera)}")
    nomor = [f"IMO {baris.get('imo')}"] if not _kosong(baris.get("imo")) else []
    bagian.append(" · ".join(nomor + [f"MMSI {baris.get('mmsi')}"]))
    if not _kosong(baris.get("status_nav")):
        bagian.append(str(baris.get("status_nav")))
    sog = _angka(baris.get("sog_knot"))
    bagian.append(f"{round(sog, 1):g} knot" if sog is not None and math.isfinite(sog) else "Kecepatan tidak dilaporkan")
    return "<br>".join(bagian)


def sekarang_utc() -> datetime:
    return datetime.now(timezone.utc)
