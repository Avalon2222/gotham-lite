"""
src/ais.py - mencocokkan kapal tersanksi dengan siaran AIS langsung (aisstream.io)
====================================================================================
AIS (Automatic Identification System) adalah sinyal radio yang wajib dipancarkan kapal besar:
identitas (MMSI), posisi, kecepatan, haluan. aisstream.io meneruskan sinyal yang ditangkap ribuan
penerima sukarelawan lewat WebSocket, gratis dengan kunci API.

Ide tab "Live AIS": ambil MMSI kapal yang ada di daftar sanksi (dari data/simpul.csv.gz), minta
server hanya mengirim pesan kapal-kapal itu (``FiltersShipMMSI``, maksimum 200 MMSI per langganan
menurut dokumentasi aisstream), dengarkan beberapa puluh detik, dan tampilkan yang saat itu sedang
memancarkan posisinya. Berlangganan seluruh dunia tanpa filter MMSI tidak dipakai: volumenya ribuan
pesan per detik dan server memutus klien yang tidak sanggup mengikuti. Kapal yang mematikan AIS
(praktik umum "armada bayangan") tentu tidak akan muncul; itu sendiri sebuah temuan.
"""

from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime, timezone

import pandas as pd

URL_STREAM = "wss://stream.aisstream.io/v0/stream"
SELURUH_DUNIA = [[[-90.0, -180.0], [90.0, 180.0]]]
TIPE_PESAN = ["PositionReport", "StandardClassBPositionReport"]
DURASI_DEFAULT = 30
MAKS_MMSI = 200  # batas FiltersShipMMSI per langganan (dokumentasi aisstream.io)
KOLOM = ["mmsi", "nama_ais", "lat", "lon", "sog_knot", "cog", "status_nav", "waktu_pesan"]

STATUS_NAV = {0: "berlayar dengan mesin", 1: "berlabuh jangkar", 2: "tidak terkendali", 3: "olah gerak terbatas",
              4: "terbatas sarat", 5: "tertambat", 6: "kandas", 7: "menangkap ikan", 8: "berlayar dengan layar",
              15: "tidak ditentukan"}


class AisError(RuntimeError):
    """Gagal terhubung atau tidak menerima pesan dari aisstream.io."""


def ambil_api_key() -> str | None:
    """Kunci API dari variabel lingkungan ``AISSTREAM_API_KEY`` (app.py mengisinya dari st.secrets)."""
    kunci = os.environ.get("AISSTREAM_API_KEY", "").strip()
    return kunci or None


def pesan_langganan(api_key: str, bounding_boxes=None, tipe_pesan=None, mmsi: list[str] | None = None) -> dict:
    """Pesan pertama ke server: wilayah, jenis pesan, dan (opsional) daftar MMSI yang disaring server."""
    pesan = {
        "APIKey": api_key,
        "BoundingBoxes": bounding_boxes or SELURUH_DUNIA,
        "FilterMessageTypes": tipe_pesan or TIPE_PESAN,
    }
    if mmsi:
        # Server menyaring per teks MMSI yang persis; "351000001.0" dari kolom angka, spasi di tepi,
        # nilai kosong, dan MMSI ganda dulu dikirim apa adanya sehingga kapal targetnya tidak pernah cocok.
        bersih = [m for m in (_teks_mmsi(x) for x in mmsi) if m]
        if bersih:
            pesan["FiltersShipMMSI"] = list(dict.fromkeys(bersih))
    return pesan


def _angka(v, default=None):
    try:
        if v is None:
            return default
        f = float(v)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def _waktu_meta(meta: dict):
    """``time_utc`` aisstream berbentuk '2024-01-01 12:34:56.123456789 +0000 UTC'; ambil detiknya saja."""
    teks = str(meta.get("time_utc", ""))[:19]
    try:
        waktu = pd.Timestamp(teks, tz="UTC")
    except (ValueError, TypeError):
        return None
    return None if pd.isna(waktu) else waktu  # teks kosong menghasilkan NaT, bukan error


def _mmsi_pesan(pesan: dict) -> str:
    """MMSI dari MetaData, atau dari UserID di isi pesan bila MetaData tidak membawanya.

    Sama seperti ``urai_posisi``; sebelumnya ``dengarkan`` hanya melihat MetaData sehingga posisi
    kapal target yang hanya membawa UserID ikut terbuang.
    """
    meta = pesan.get("MetaData") or {}
    isi = (pesan.get("Message") or {}).get(pesan.get("MessageType")) or {}
    mmsi = meta.get("MMSI") or (isi.get("UserID") if isinstance(isi, dict) else None)
    return _teks_mmsi(mmsi)


def _teks_mmsi(mmsi) -> str:
    """MMSI sebagai teks digit. Float 273126430.0 dulu jadi "273126430.0" dan tidak pernah cocok dengan target."""
    if not mmsi:
        return ""
    if isinstance(mmsi, float) and mmsi.is_integer():
        return str(int(mmsi))
    teks = str(mmsi).strip()
    return teks[:-2] if teks.endswith(".0") and teks[:-2].isdigit() else teks


def urai_posisi(pesan: dict) -> dict | None:
    """Satu pesan aisstream -> baris posisi, atau None bila bukan laporan posisi yang valid.

    Nilai "tidak tersedia" menurut standar AIS (SOG 102,3; COG 360; lat 91; lon 181) diubah
    menjadi None agar tidak merusak peta.
    """
    tipe = pesan.get("MessageType")
    if tipe not in TIPE_PESAN:
        return None
    meta = pesan.get("MetaData") or {}
    isi = (pesan.get("Message") or {}).get(tipe) or {}
    mmsi = _teks_mmsi(meta.get("MMSI") or isi.get("UserID"))
    if not mmsi:
        return None
    # Pesan bisa membawa "Latitude": null; saat itu pakai koordinat dari MetaData.
    lat = _angka(isi.get("Latitude"), _angka(meta.get("latitude")))
    lon = _angka(isi.get("Longitude"), _angka(meta.get("longitude")))
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        return None
    if lat == 0 and lon == 0:  # "Null Island": transponder belum dapat GPS, bukan posisi sungguhan
        return None
    sog = _angka(isi.get("Sog"))
    cog = _angka(isi.get("Cog"))
    status = _angka(isi.get("NavigationalStatus")) if tipe == "PositionReport" else None
    return {
        "mmsi": mmsi,
        "nama_ais": str(meta.get("ShipName") or "").replace("@", "").strip(),
        "lat": lat,
        "lon": lon,
        # Di luar rentang standar (SOG 0-102,2; COG 0-359,9; status 0-15) = data rusak, bukan nilai.
        "sog_knot": None if sog is None or not 0 <= sog < 102.3 else sog,
        "cog": None if cog is None or not 0 <= cog < 360 else cog,
        "status_nav": _status_nav(status),
        "waktu_pesan": _waktu_meta(meta),
    }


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


def dengarkan(api_key: str, mmsi_target: list[str] | set[str], durasi: int = DURASI_DEFAULT,
              maks_pesan: int = 400_000) -> tuple[pd.DataFrame, int, int]:
    """Dengarkan aisstream selama ``durasi`` detik untuk MMSI dalam ``mmsi_target`` (maksimum 200, sisanya diabaikan).

    Mengembalikan (DataFrame kapal target yang terdengar, jumlah pesan diterima, jumlah MMSI unik terdengar).
    """
    try:
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import connect
    except ImportError as exc:  # pragma: no cover
        raise AisError("Paket 'websockets' belum terpasang.") from exc

    # Himpunan tidak punya urutan; diurutkan dulu supaya 200 MMSI yang terpilih (batas server)
    # selalu sama, bukan bergantung pada urutan hash yang acak tiap proses.
    daftar = pilih_mmsi(sorted(mmsi_target, key=str) if isinstance(mmsi_target, (set, frozenset)) else list(mmsi_target))
    if not daftar:
        raise AisError("Tidak ada MMSI valid (9 digit) untuk dipantau.")
    target = set(daftar)
    posisi: dict[str, dict] = {}
    terdengar: set[str] = set()
    jumlah = 0
    batas = time.monotonic() + durasi
    try:
        with connect(URL_STREAM, compression="deflate", open_timeout=15, close_timeout=3) as ws:
            ws.send(json.dumps(pesan_langganan(api_key, mmsi=daftar)))
            while True:
                sisa = batas - time.monotonic()
                if sisa <= 0 or jumlah >= maks_pesan:
                    break
                try:
                    mentah = ws.recv(timeout=min(sisa, 5))
                except TimeoutError:
                    continue
                try:
                    pesan = json.loads(mentah)
                except json.JSONDecodeError:
                    continue
                # JSON yang sah tetapi bukan objek ("[]", "null", "\"ok\"") dulu mematikan sesi
                # dengan AttributeError di pesan.get; lewati seperti pesan rusak lainnya.
                if not isinstance(pesan, dict):
                    continue
                if "error" in pesan and "MessageType" not in pesan:
                    raise AisError(f"aisstream.io menolak: {pesan['error']}")
                if pesan.get("MessageType") == "SubscriptionConfirmation":
                    continue
                jumlah += 1
                mmsi = _mmsi_pesan(pesan)
                if not mmsi:
                    continue
                terdengar.add(mmsi)
                if mmsi not in target:
                    continue
                baris = urai_posisi(pesan)
                if baris:
                    posisi[mmsi] = baris
    except AisError:
        raise
    except (WebSocketException, OSError, TimeoutError) as exc:
        if jumlah == 0:
            raise AisError(
                f"Koneksi ke aisstream.io ditutup ({type(exc).__name__}: {exc}). Server memutus koneksi tanpa pesan "
                "persis seperti ini bila kunci API salah; periksa kembali kunci di Secrets (bagian [aisstream], "
                "api_key) atau buat kunci baru di aisstream.io. Penyebab lain: sudah ada 3 koneksi aktif untuk akun yang sama."
            ) from exc
    # jumlah == 0 itu normal bila tidak ada kapal target yang memancar selama rentang ini;
    # pemanggil cukup menampilkan 0.
    return ke_dataframe(posisi), jumlah, len(terdengar)


def ke_dataframe(posisi: dict[str, dict]) -> pd.DataFrame:
    if not posisi:
        return pd.DataFrame(columns=KOLOM)
    df = pd.DataFrame(list(posisi.values()), columns=KOLOM)
    df["waktu_pesan"] = pd.to_datetime(df["waktu_pesan"], utc=True, errors="coerce")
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
