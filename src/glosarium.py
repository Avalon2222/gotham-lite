"""Glosarium istilah analisis graf jaringan.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'Graf': (
        'Kumpulan simpul yang dihubungkan relasi; cara alami untuk melihat siapa terhubung dengan siapa.'
    ),
    'Simpul (node)': (
        'Satu entitas di graf, misalnya kapal, perusahaan, atau orang.'
    ),
    'Relasi (edge)': (
        "Hubungan antara dua simpul, misalnya 'memiliki', 'mengoperasikan', atau 'berbendera'."
    ),
    'Derajat': (
        'Jumlah relasi yang dimiliki sebuah simpul. Simpul berderajat tinggi sering menjadi penghubung penting.'
    ),
    'Ego network': (
        'Graf kecil di sekitar satu simpul pusat beserta tetangganya sampai kedalaman tertentu.'
    ),
    'Kedalaman (hop)': (
        'Berapa langkah relasi dari simpul pusat. Kedalaman 2 berarti tetangga dari tetangga.'
    ),
    'Jalur terpendek': (
        'Rangkaian relasi paling sedikit yang menghubungkan dua simpul.'
    ),
    'Komponen terhubung': (
        'Kelompok simpul yang saling bisa dicapai; komponen terpisah tidak punya relasi ke kelompok lain.'
    ),
    'Rantai kepemilikan': (
        'Urutan perusahaan yang saling memiliki sampai ke pemilik akhir; sering dipakai untuk menyembunyikan pemilik kapal.'
    ),
    'Sanksi': (
        'Daftar entitas yang dikenai pembatasan oleh pemerintah atau lembaga internasional.'
    ),
    'AIS': (
        'Sinyal identitas dan posisi yang dipancarkan kapal; dipakai untuk melihat kapal di peta.'
    ),
    'MMSI': (
        'Nomor sembilan digit identitas radio kapal.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti


def glosarium_markdown(glosarium: Mapping[str, str] | None = None, judul: str = "Glosarium istilah") -> str:
    """Seluruh glosarium sebagai Markdown (urut abjad), siap diunduh atau ditempel ke catatan."""
    baris = [f"# {judul}", ""]
    for istilah, arti in cari_istilah("", glosarium):
        baris.append(f"- **{istilah}**: {arti}")
    return "\n".join(baris) + "\n"
