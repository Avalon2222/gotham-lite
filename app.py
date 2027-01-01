"""
app.py - Gotham Lite
====================
Jalankan dengan:   streamlit run app.py

Alur besar file ini (baca dari atas ke bawah):
  1. Import library + konfigurasi halaman
  2. Muat snapshot graf OpenSanctions (src/muat_data.py) dan bangun graf networkx (src/graf.py)
  3. Sidebar: pencarian entitas, kasus siap pakai, pengaturan graf, learning mode
  4. Ringkasan angka
  5. Tab: explorer -> connections -> shadow fleet -> network stats -> data -> cara kerja

Logika yang bisa diuji ada di src/ (graf, pencarian, jalur, AIS); file ini hanya menyusun UI.
Setiap bagian diberi komentar "APA" dan "MENGAPA". Penjelasan istilah ada di docs/BELAJAR.md.
"""

from __future__ import annotations

import base64
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from st_link_analysis import EdgeStyle, Event, NodeStyle, st_link_analysis

from src import (
    ais, ais_browser, aksesibel, cuplikan, dua_periode, ekspor_excel, glosarium, graf, halaman_cetak,
    kamus_data, kesegaran, klasemen, konsentrasi, laporan, muat_data, mulai_cepat, paket_data, panduan,
    pencarian, penyaring, sebaran, sitasi, tabel_silang, tautan, tren_periode,
)
from src.muat_data import LABEL_TIPE, WARNA_RELASI, WARNA_TIPE, label_relasi, label_tipe, nama_negara

# ----------------------------------------------------------------------------
# 0. KONFIGURASI HALAMAN
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Gotham Lite", page_icon="🕸️", layout="wide")

TEMPLATE = "plotly_dark"
EMAS = "#fbbf24"
BIRU = "#60a5fa"
ABU = "#5b6b82"
MERAH = "#ff2d55"
DISCLAIMER = (
    "ℹ️ Seluruh entitas dan relasi berasal dari **OpenSanctions**, agregator terbuka atas daftar sanksi dan "
    "daftar pengawasan resmi (OFAC, Uni Eropa, Inggris, PBB, Ukraina, dan lain-lain) beserta pengayaan dari "
    "register perusahaan publik. Keberadaan sebuah nama di graf ini **bukan** bukti pelanggaran; entitas yang "
    "tidak tersanksi tampil semata karena punya relasi tercatat dengan entitas tersanksi. Proyek ini edukatif "
    "dan portofolio pribadi, bukan alat kepatuhan."
)

# Ikon per tipe. Nama ikon Material tersedia di st-link-analysis; kapal memakai SVG sendiri.
_SVG_KAPAL = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='48' height='48' viewBox='0 0 24 24' fill='%s'>"
    "<path d='M20 21c-1.4 0-2.7-.5-3.8-1.3-2.3 1.7-5.1 1.7-7.4 0C7.7 20.5 6.4 21 5 21H3v-2h2c1.4 0 2.6-.6 3.6-1.6l.4-.4.4.4c2 2 5.2 2 7.2 0l.4-.4.4.4c1 1 2.2 1.6 3.6 1.6h2v2h-2zM3.9 17.9 2 11.4l1.9-.6L5 14.3V6h4V3h6v3h4v8.3l1.1-3.5 1.9.6-1.9 6.5c-1-.3-1.8-.9-2.5-1.6-2.2 2.1-5 2.1-7.2 0-.7.7-1.5 1.3-2.5 1.6zM7 8v4.9c1.6-.6 3.3-.6 5-.1 1.7-.5 3.4-.5 5 .1V8H7z'/></svg>"
)


def ikon_tipe(tipe: str, warna: str = "#0b0e14") -> str:
    if tipe == "Vessel":
        return "url(data:image/svg+xml;base64," + base64.b64encode((_SVG_KAPAL % warna).encode()).decode() + ")"
    return {"Person": "person", "Company": "business", "Organization": "group", "LegalEntity": "account_balance",
            "PublicBody": "assured_workload", "Airplane": "flight", "CryptoWallet": "wallet"}.get(tipe, "inventory")


def redup(hex_: str, faktor: float = 0.45) -> str:
    """Versi lebih gelap dari sebuah warna heksadesimal (untuk entitas yang tidak tersanksi)."""
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * faktor), int(g * faktor), int(b * faktor))


class GayaSimpul(NodeStyle):
    """NodeStyle bawaan memakai huruf 3,6 px (tidak terbaca); kelas ini menambah ukuran huruf, warna teks, dan ukuran simpul."""

    def dump(self):
        d = super().dump()
        d["style"].update({"font-size": 8, "min-zoomed-font-size": 4, "color": "#e6edf3", "text-wrap": "ellipsis",
                           "text-max-width": 95, "width": 24, "height": 24, "text-margin-y": 4,
                           "text-outline-color": "#0b0e14", "text-outline-width": 1.5, "border-width": 1.2,
                           "border-color": "#0b0e14"})
        return d


class GayaRelasi(EdgeStyle):
    def dump(self):
        d = super().dump()
        d["style"].update({"font-size": 5.5, "min-zoomed-font-size": 5, "color": "#c9d1d9", "text-rotation": "autorotate", "width": 1.2,
                           "text-background-opacity": 0, "text-outline-color": "#0b0e14", "text-outline-width": 1,
                           "arrow-scale": 0.7})
        return d


GAYA_SIMPUL = []
for _t, _w in WARNA_TIPE.items():
    GAYA_SIMPUL.append(GayaSimpul(_t, _w, "nama", ikon_tipe(_t)))
    GAYA_SIMPUL.append(GayaSimpul(f"{_t}_luar", redup(_w), "nama", ikon_tipe(_t, "#c9d1d9")))
GAYA_RELASI = [GayaRelasi(t, w, caption="keterangan", directed=True) for t, w in WARNA_RELASI.items()]
GAYA_RELASI_POLOS = [GayaRelasi(t, w, directed=True) for t, w in WARNA_RELASI.items()]
TATA_LETAK = {"Organik (fcose)": "fcose", "Melingkar": "concentric", "Hierarki": "breadthfirst", "Cose": "cose"}

# Kasus siap pakai: dicari lewat nama saat aplikasi berjalan, agar tetap bekerja walau id berubah
# setelah data diperbarui.
KASUS = [
    ("🇮🇷 Armada bayangan Iran", "Mohammad Hossein Shamkhani", "Person",
     "Putra penasihat Pemimpin Tertinggi Iran; OFAC memetakan puluhan tanker dan perusahaan cangkang di sekitarnya."),
    ("🇰🇵 Kapal Chong Chon Gang", "Chong Chon Gang", "Vessel",
     "Kapal Korea Utara yang tertangkap membawa senjata Kuba (2013); laporan RUSI mencatat awak, operator, dan pemiliknya."),
    ("🇷🇺 Jaringan Prigozhin", "Yevgeny Prigozhin", "Person",
     "Pendiri Wagner; perusahaan katering, media, dan tambang yang terhubung kepadanya."),
    ("🇾🇪 Jaringan Al-Jamal (Houthi)", "Sa'id Ahmad Muhammad Al-Jamal", "Person",
     "Pemodal Houthi berbasis Iran; jaringan kapal dan perusahaan pengiriman minyaknya."),
    ("🇷🇺 Keluarga Rotenberg", "Arkady Romanovich Rotenberg", "Person",
     "Sahabat masa kecil Putin; saudara, anak, dan puluhan perusahaan."),
    ("🇷🇺 Usmanov & keluarga", "Alisher Usmanov", "Person",
     "Oligarki yang asetnya banyak dialihkan ke kerabat; relasi keluarga dari Wikidata."),
]


def rapikan(fig: go.Figure, tinggi: int = 400) -> go.Figure:
    """Gaya seragam untuk semua grafik Plotly: latar gelap, grid tipis, legenda di atas."""
    fig.update_layout(
        template=TEMPLATE, height=tinggi, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=20, t=60, b=10),
        title=dict(y=0.98, yanchor="top", x=0, xanchor="left", font=dict(size=15)),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None),
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif"),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, title=None)
    fig.update_yaxes(gridcolor="#243044", zeroline=False, title=None)
    return fig


def angka(n) -> str:
    """1234 -> '1.234' (format Indonesia)."""
    return f"{int(n):,}".replace(",", ".")


# ----------------------------------------------------------------------------
# 1. MUAT DATA + BANGUN GRAF (sekali per proses, dibagi semua pengguna)
# ----------------------------------------------------------------------------
@st.cache_resource(show_spinner="Memuat graf OpenSanctions (±85 ribu entitas)...")
def muat():
    data = muat_data.muat_semua()
    G = graf.bangun_graf(data.simpul, data.relasi)
    H = graf.tak_berarah(G)
    return data, G, H, graf.derajat(H)


data, G, H, DERAJAT = muat()
simpul, relasi, meta = data.simpul, data.relasi, data.meta
JUDUL_DATASET = muat_data.judul_dataset(data.dataset)


@st.cache_data(show_spinner="Memuat semua berkas data…")
def muat_tabel_pencarian():
    """Semua berkas tabel di data/ sebagai teks, dimuat sekali untuk kotak 🔍 Cari di semua data."""
    return pencarian.muat_semua()


@st.cache_data(show_spinner="Memuat berkas data berwaktu…")
def muat_tabel_periode():
    """Berkas data yang punya kolom waktu, dimuat sekali untuk 📆 Bandingkan dua periode dan 📈 Tren per periode."""
    return dua_periode.muat_berkas_waktu()

@st.cache_data(show_spinner="Memuat berkas data berkategori…")
def muat_tabel_klasemen():
    """Berkas data yang punya kolom kategori, dimuat sekali untuk 🏆 Klasemen."""
    return klasemen.muat_berkas_kategori()


@st.cache_data(show_spinner="Memuat berkas data untuk disaring…")
def muat_tabel_penyaring():
    """Berkas data yang punya kolom yang bisa disaring, dimuat sekali untuk 🎛️ Saring tabel per kolom."""
    return penyaring.muat_berkas_tabel()

@st.cache_data(show_spinner="Memuat berkas data untuk tabel silang…")
def muat_tabel_silang():
    """Berkas data yang punya minimal dua sumbu kategori, dimuat sekali untuk 🧮 Tabel silang."""
    return tabel_silang.muat_berkas_silang()


@st.cache_data(show_spinner="Memuat berkas data untuk sebaran…")
def muat_tabel_sebaran():
    """Berkas data yang punya kolom angka, dimuat sekali untuk 📐 Sebaran & pencilan."""
    return sebaran.muat_berkas_sebaran()


@st.cache_data(show_spinner="Menyiapkan paket data…")
def muat_paket_data(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + ZIP paket data; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    isi = paket_data.daftar_isi()
    return isi, paket_data.buat_zip(isi)


@st.cache_data(show_spinner="Memuat berkas data untuk dicetak…")
def muat_tabel_cetak(tanda: tuple) -> dict[str, pd.DataFrame]:
    """Semua berkas tabel di data/ untuk 🖨️ Halaman cetak; ``tanda`` berubah begitu isi foldernya berubah."""
    return ekspor_excel.muat_tabel_semua()


@st.cache_data(show_spinner="Menyusun halaman cetak…", max_entries=20)
def susun_halaman_cetak(tanda: tuple, berkas: str, kolom: tuple[str, ...], baris: int, tanggal) -> str:
    """HTML halaman cetak; disimpan supaya ringkasan kolomnya tidak dihitung ulang di setiap klik."""
    return halaman_cetak.buat_html(berkas, muat_tabel_cetak(tanda)[berkas], list(kolom), baris, tanggal)


@st.cache_data(show_spinner="Menyusun buku kerja Excel…")
def muat_ekspor_excel(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + buku kerja Excel semua tabel; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    tabel = ekspor_excel.muat_tabel_semua()
    return ekspor_excel.daftar_isi(tabel), ekspor_excel.buat_excel(tabel)


@st.cache_data(show_spinner="Menyusun kamus data…")
def muat_kamus_data():
    """Ringkasan setiap kolom di semua berkas data, dibuat sekali untuk 📒 Kamus data."""
    return kamus_data.buat_kamus()


@st.cache_data(show_spinner=False)
def ringkasan_cache():
    return graf.ringkasan(H, simpul, relasi)


@st.cache_data(show_spinner=False)
def kapal_cache():
    return graf.tabel_kapal(G, simpul)


@st.cache_data(show_spinner=False)
def armada_cache(n: int = 15):
    return graf.pemilik_armada(G, n)


@st.cache_data(show_spinner=False)
def paparan_cache(n: int):
    return graf.paparan(H, simpul, n)


@st.cache_data(show_spinner=False)
def komponen_cache():
    return graf.ukuran_komponen(H)


def cari_id(nama: str, tipe: str | None = None) -> str | None:
    hasil = graf.cari(simpul, nama, DERAJAT, 5, tipe)
    cocok = hasil[hasil["nama"].str.lower() == nama.lower()]
    if not cocok.empty:
        return cocok.index[0]
    return hasil.index[0] if not hasil.empty else None


def label_hasil(id_: str) -> str:
    s = simpul.loc[id_]
    negara = ", ".join(muat_data.daftar_negara(s["negara"], maks=2))
    tanda = "●" if s["tersanksi"] else "○"
    ekstra = f" · {negara}" if negara else ""
    return f"{tanda} {s['nama'][:48]} · {label_tipe(s['tipe'])}{ekstra} · {int(DERAJAT.get(id_, 0))} relasi"


def kotak_cari(label: str, kunci: str, bantuan: str = "", tipe: str | None = None) -> str | None:
    """Kotak teks + selectbox hasil; mengembalikan id entitas terpilih atau None."""
    teks = st.text_input(label, key=f"{kunci}_teks", placeholder="nama, alias, IMO, atau MMSI", help=bantuan)
    if len(teks.strip()) < 2:
        return None
    hasil = graf.cari(simpul, teks, DERAJAT, 25, tipe)
    if hasil.empty:
        st.caption("Tidak ada yang cocok. Coba ejaan Latin atau nama belakang saja.")
        return None
    return st.selectbox("Hasil", hasil.index.tolist(), format_func=label_hasil, key=f"{kunci}_pilih",
                        label_visibility="collapsed")


# ----------------------------------------------------------------------------
# 2. STATE EXPLORER
# ----------------------------------------------------------------------------
ss = st.session_state
# APA: pengaturan awal bisa datang dari URL, dibaca sekali per sesi. MENGAPA: tautan yang dibagikan membuka
# jaringan yang sama, dan URL rusak cukup diabaikan.
ss.setdefault("params_awal", st.query_params.to_dict())
params_url = ss.params_awal
ss.setdefault("pusat", None)
ss.setdefault("tampil", [])
ss.setdefault("terpilih", None)
ss.setdefault("radius", tautan.baca_pilihan(params_url, "kedalaman", [1, 2], 1))
ss.setdefault("maks_simpul", tautan.baca_angka(params_url, "maks", 20, 250, 80))


def mulai_dari(id_: str) -> None:
    """Jadikan satu entitas pusat explorer dan hitung ego-graf di sekelilingnya."""
    ss.pusat = id_
    ss.terpilih = id_
    ss.tampil = graf.ego(H, id_, ss.radius, ss.maks_simpul)


# APA: entitas di URL (?entitas=<id>) langsung dijadikan pusat explorer, sekali per sesi.
if not ss.get("entitas_url_dipakai"):
    ss.entitas_url_dipakai = True
    id_url = str(params_url.get("entitas", "")).strip()
    if id_url and id_url in H:
        mulai_dari(id_url)


def perluas_simpul(id_: str) -> None:
    ss.tampil = graf.perluas(H, ss.tampil, id_, 40)
    ss.terpilih = id_


def sembunyikan(ids: list[str]) -> None:
    buang = set(ids) - {ss.pusat}
    ss.tampil = [i for i in ss.tampil if i not in buang]
    if ss.terpilih in buang:
        ss.terpilih = ss.pusat


def aksi_graf() -> None:
    """Callback komponen Cytoscape: klik simpul -> pilih; dua kali klik/expand -> perluas; delete -> sembunyikan."""
    nilai = ss.get("graf_utama") or {}
    aksi, isi = nilai.get("action"), nilai.get("data") or {}
    if aksi == "klik_simpul" and isi.get("target_group") == "nodes":
        ss.terpilih = isi.get("target_id")
    elif aksi == "expand":
        for i in isi.get("node_ids", []):
            perluas_simpul(i)
    elif aksi == "remove":
        sembunyikan(isi.get("node_ids", []))


# ----------------------------------------------------------------------------
# 3. SIDEBAR
# ----------------------------------------------------------------------------
with st.sidebar:
    st.title("🕸️ Gotham Lite")
    st.caption("Link analysis atas data sanksi publik: orang, perusahaan, kapal, dan siapa terhubung ke siapa.")

    st.subheader("🔍 Cari entitas")
    id_cari = kotak_cari("Nama, alias, IMO, atau MMSI", "cari_utama",
                         "● = ada di daftar sanksi, ○ = hanya terhubung. Minimal 2 huruf.")
    if id_cari and st.button("Tampilkan jaringannya", type="primary", width="stretch"):
        mulai_dari(id_cari)

    st.subheader("🎯 Kasus siap pakai")
    for judul, nama, tipe, keterangan in KASUS:
        if st.button(judul, width="stretch", help=keterangan):
            id_kasus = cari_id(nama, tipe)
            if id_kasus:
                mulai_dari(id_kasus)
            else:
                st.warning(f"'{nama}' tidak ditemukan di snapshot ini.")

    st.subheader("⚙️ Pengaturan graf")
    radius_baru = st.radio("Kedalaman awal", [1, 2], index=ss.radius - 1, horizontal=True,
                           format_func=lambda r: f"{r} lompatan", help="Berapa lompatan dari pusat yang langsung ditampilkan.")
    maks_baru = st.slider("Maksimum simpul", 20, 250, ss.maks_simpul, 10,
                          help="Bila tetangga lebih banyak dari ini, yang tersanksi dan kapal/orang diprioritaskan.")
    if (radius_baru, maks_baru) != (ss.radius, ss.maks_simpul):
        ss.radius, ss.maks_simpul = radius_baru, maks_baru
        if ss.pusat:
            mulai_dari(ss.pusat)
    tata_letak = st.selectbox("Tata letak", list(TATA_LETAK), list(TATA_LETAK.values()).index(
        tautan.baca_pilihan(params_url, "tata_letak", list(TATA_LETAK.values()), "fcose")))
    tampil_label_sisi = st.toggle("Tulis jenis relasi di garis", value=False,
                                  help="Berguna untuk graf kecil; pada graf besar tulisan saling tumpang tindih.")

    st.divider()
    mode_belajar = st.toggle("🎓 Learning mode", value=False,
                             help="Tampilkan penjelasan konsep graf dan potongan kode di setiap tab.")
    st.caption(f"Snapshot OpenSanctions {meta.get('dibangun_pada', '')[:10]} · "
               f"{angka(meta['jumlah_simpul'])} simpul · {angka(meta['jumlah_relasi'])} relasi")


def belajar(judul: str, isi: str) -> None:
    if mode_belajar:
        with st.expander(f"🎓 Learning mode: {judul}", expanded=False):
            st.markdown(isi)


# ----------------------------------------------------------------------------
# 4. JUDUL + RINGKASAN ANGKA
# ----------------------------------------------------------------------------
st.title("🕸️ Gotham Lite")
st.markdown(
    "**Everyone is connected to someone.** Versi mini perangkat analisis keterkaitan ala intelijen: "
    f"**{angka(meta['jumlah_simpul'])} entitas** dan **{angka(meta['jumlah_relasi'])} relasi** dari OpenSanctions, "
    "dirangkai menjadi satu graf. Cari satu nama, klik simpulnya, perluas tetangganya, dan temukan jalur antara "
    "dua entitas yang tampak tidak berhubungan."
)
R = ringkasan_cache()
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Entitas", angka(R["simpul"]))
k2.metric("Relasi", angka(R["relasi"]))
k3.metric("Tersanksi", angka(R["tersanksi"]), help="Entitas bertopik sanction / sanction.linked / export.control.")
k4.metric("Kapal", angka(R["kapal"]))
k5.metric("Komponen terhubung", angka(R["komponen"]), help="Kelompok entitas yang saling terhubung, terpisah dari kelompok lain.")
k6.metric("Komponen terbesar", angka(R["komponen_terbesar"]), help="Jumlah entitas dalam gugus terbesar.")

# APA: tanggal terakhir tiap dataset + umurnya, ringkasannya tampil di sidebar.
# MENGAPA: pembaca langsung tahu seberapa baru data yang dilihat, dan pipeline pembaruan
# yang macet cepat terlihat.
KESEGARAN = [
    kesegaran.ringkas_dataset("Graf OpenSanctions", [meta["dibangun_pada"]], "bulanan", baris=len(simpul)),
]
st.sidebar.caption(kesegaran.teks_lencana(KESEGARAN[0]))
tampil_tips = st.sidebar.toggle("💡 Tips per tab", value=True,
                                 help="Satu tips singkat di atas setiap tab, berganti setiap hari.")


def tampilkan_tip(label: str) -> None:
    """Satu tips singkat di atas tab, berganti setiap hari (lihat src/panduan.py)."""
    tip = panduan.tip_hari_ini(label) if tampil_tips else None
    if tip:
        st.caption(panduan.teks_tip(tip))


LABEL_TAB = ["🕸️ Explorer", "🔗 Connections", "🚢 Shadow fleet", "📊 Network stats", "📋 Data & Sources", "🧭 How it works"]
# APA: tiga langkah pertama untuk pengunjung baru (lihat src/mulai_cepat.py). MENGAPA: aplikasi ini punya
# banyak tab; pengunjung yang baru datang langsung tahu harus mulai dari mana.
with st.expander(mulai_cepat.JUDUL, expanded=False):
    st.markdown(mulai_cepat.teks_mulai(LABEL_TAB))
tab_explorer, tab_jalur, tab_kapal, tab_stat, tab_data, tab_cara = st.tabs(LABEL_TAB)

# ----------------------------------------------------------------------------
# 5. TAB EXPLORER
# ----------------------------------------------------------------------------
with tab_explorer:
    tampilkan_tip(LABEL_TAB[0])
    if not ss.pusat:
        st.info("Mulai dari sidebar: ketik nama (misalnya *Prigozhin*, *Rotenberg*, *Shamkhani*) atau pilih salah satu "
                "kasus siap pakai. Lalu klik simpul untuk melihat detailnya, klik dua kali untuk memperluas tetangganya.")
        st.markdown("**Legenda warna**")
        kol = st.columns(len(WARNA_TIPE) - 2)
        for kolom, (t, w) in zip(kol, [(t, w) for t, w in WARNA_TIPE.items() if t not in ("CryptoWallet", "Asset")]):
            kolom.markdown(f"<span style='color:{w};font-size:22px'>●</span> {label_tipe(t)}", unsafe_allow_html=True)
        st.caption("Warna terang = ada di daftar sanksi; warna redup = tidak tersanksi, hanya terhubung. ★ = pusat graf.")
    else:
        tersembunyi = graf.jumlah_tersembunyi(H, ss.tampil)
        elemen = graf.elemen_cytoscape(G, simpul, ss.tampil, tersembunyi, ss.pusat)
        for n in elemen["nodes"]:
            d = n["data"]
            if d["id"] == ss.pusat:
                d["nama"] = "★ " + d["nama"]
            elif d["tetangga_tersembunyi"]:
                d["nama"] = f"{d['nama']} (+{d['tetangga_tersembunyi']})"
        gaya_sisi = GAYA_RELASI if tampil_label_sisi else GAYA_RELASI_POLOS

        kiri, kanan = st.columns([2.1, 1])
        with kiri:
            pusat = simpul.loc[ss.pusat]
            st.markdown(f"#### Jaringan di sekitar **{pusat['nama']}** · {len(ss.tampil)} simpul · {len(elemen['edges'])} relasi")
            st.caption("Klik simpul = detail · klik dua kali atau tombol ⤢ = perluas tetangga · Delete = sembunyikan · "
                       "angka (+n) = tetangga yang belum ditampilkan.")
            st_link_analysis(
                elemen, layout=TATA_LETAK[tata_letak], node_styles=GAYA_SIMPUL, edge_styles=gaya_sisi, height=620,
                key="graf_utama", on_change=aksi_graf, node_actions=["remove", "expand"],
                events=[Event("klik_simpul", "tap", "node")],
            )
            # Legenda ringkas di bawah graf.
            leg = " &nbsp; ".join(
                f"<span style='color:{w}'>●</span> {label_tipe(t)}" for t, w in WARNA_TIPE.items() if t not in ("CryptoWallet", "Asset")
            )
            leg_sisi = " &nbsp; ".join(
                f"<span style='color:{WARNA_RELASI[t]}'>━</span> {label_relasi(t)}"
                for t in ("Ownership", "Directorship", "Membership", "Family", "Representation", "UnknownLink")
            )
            st.markdown(f"<div style='font-size:13px;color:#9ca3af'>{leg} &nbsp;·&nbsp; redup = tidak tersanksi<br>{leg_sisi}</div>",
                        unsafe_allow_html=True)

        with kanan:
            id_t = ss.terpilih if ss.terpilih in simpul.index else ss.pusat
            s = simpul.loc[id_t]
            warna = WARNA_TIPE.get(s["tipe"], "#9ca3af")
            status = ("<span style='background:#7f1d1d;color:#fecaca;padding:2px 8px;border-radius:10px;font-size:12px'>TERSANKSI</span>"
                      if s["tersanksi"] else
                      "<span style='background:#1f2937;color:#d1d5db;padding:2px 8px;border-radius:10px;font-size:12px'>TIDAK DALAM DAFTAR</span>")
            st.markdown(
                f"<div style='border-left:4px solid {warna};padding-left:10px'>"
                f"<div style='font-size:12px;color:{warna};text-transform:uppercase;letter-spacing:.08em'>{label_tipe(s['tipe'])}</div>"
                f"<div style='font-size:20px;font-weight:700;line-height:1.2'>{s['nama']}</div>"
                f"<div style='margin-top:6px'>{status}</div></div>", unsafe_allow_html=True)

            baris = []
            if s["alias"]:
                baris.append(("Alias", s["alias"]))
            negara = ", ".join(muat_data.daftar_negara(s["negara"]))
            if negara:
                baris.append(("Negara", negara))
            if s["tipe"] == "Person" and s["tanggal"]:
                baris.append(("Lahir", s["tanggal"]))
            elif s["tipe"] in ("Company", "Organization", "LegalEntity") and s["tanggal"]:
                baris.append(("Berdiri", s["tanggal"]))
            if s["jabatan"]:
                baris.append(("Jabatan", s["jabatan"][:160] + ("…" if len(s["jabatan"]) > 160 else "")))
            if s["tipe"] == "Vessel":
                baris += [("Bendera", nama_negara(s["bendera"]) or "-"), ("IMO", s["imo"] or "-"),
                          ("MMSI", s["mmsi"] or "-"), ("Jenis", s["jenis_kapal"] or "-"),
                          ("Dibangun", s["tanggal"][:4] if s["tanggal"] else "-")]
            if s["program"]:
                baris.append(("Program sanksi", s["program"]))
            daftar_ds = [JUDUL_DATASET.get(d_, d_) for d_ in str(s["dataset"]).split("; ") if d_][:5]
            if daftar_ds:
                baris.append(("Sumber", "; ".join(daftar_ds)))
            if s["terakhir_berubah"]:
                baris.append(("Diperbarui", s["terakhir_berubah"]))
            st.markdown("\n".join(f"- **{k}:** {v}" for k, v in baris))
            if s["catatan"]:
                st.caption(s["catatan"])
            st.markdown(f"[Profil lengkap di OpenSanctions ↗]({muat_data.url_opensanctions(id_t)})")

            b1, b2, b3 = st.columns(3)
            sisa = tersembunyi.get(id_t, 0)
            if b1.button("★ Jadikan pusat", width="stretch", disabled=id_t == ss.pusat):
                mulai_dari(id_t)
                st.rerun()
            if b2.button(f"⤢ Perluas (+{sisa})", width="stretch", disabled=sisa == 0):
                perluas_simpul(id_t)
                st.rerun()
            if b3.button("✕ Sembunyikan", width="stretch", disabled=id_t == ss.pusat):
                sembunyikan([id_t])
                st.rerun()

            tetangga = graf.tetangga(G, id_t)
            st.markdown(f"**Relasi ({len(tetangga)})**")
            if tetangga:
                df_t = pd.DataFrame(tetangga)
                df_t["Relasi"] = [
                    (f"{label_relasi(r)} →" if a == "keluar" else f"← {label_relasi(r)}") for r, a in zip(df_t["relasi"], df_t["arah"])
                ]
                df_t["Entitas"] = ["● " + n if t else "○ " + n for n, t in zip(df_t["nama"], df_t["tersanksi"])]
                df_t["Tipe"] = df_t["tipe"].map(label_tipe)
                df_t["Peran"] = df_t["peran"].str.slice(0, 60)
                st.dataframe(df_t[["Relasi", "Entitas", "Tipe", "Peran"]], hide_index=True, width="stretch", height=300)
                st.caption("→ dibaca dari entitas ini ke tetangga (misalnya *memiliki →* = entitas ini pemiliknya); "
                           "← sebaliknya.")

    belajar("ego-graf dan BFS", """
Yang kamu lihat di tab ini adalah **ego-graf**: satu simpul pusat ditambah semua simpul yang bisa dicapai dalam *k*
lompatan. Cara menghitungnya adalah **penelusuran melebar (breadth-first search, BFS)**: mulai dari pusat, ambil semua
tetangganya (lapis 1), lalu semua tetangga dari lapis 1 yang belum pernah dilihat (lapis 2), dan seterusnya.

```python
def ego(H, pusat, radius=1, maks_simpul=120):
    terpilih, terlihat, lapis = [pusat], {pusat}, [pusat]
    for _ in range(radius):
        kandidat = {v for n in lapis for v in H.neighbors(n) if v not in terlihat}
        lapis = sorted(kandidat, key=prioritas)[:maks_simpul - len(terpilih)]
        terpilih.extend(lapis); terlihat.update(lapis)
    return terpilih
```

Masalah klasik analisis keterkaitan adalah **simpul hub**: satu kementerian bisa punya ribuan anak perusahaan. Kalau semua
ditampilkan, graf menjadi "bola rambut" yang tidak terbaca. Karena itu ada batas `maks_simpul` dan urutan prioritas:
entitas tersanksi dahulu, lalu kapal dan orang, lalu yang paling banyak relasinya. Tetangga yang tidak ikut ditampilkan
dihitung dan ditulis sebagai `(+n)`, dan bisa dibuka dengan tombol perluas.

Grafnya digambar oleh **Cytoscape.js** lewat komponen `st-link-analysis`. Setiap klik di kanvas dikirim kembali ke Python
sebagai `{"action": "klik_simpul", "data": {"target_id": ...}}`, lalu `st.session_state` diperbarui dan halaman dirender ulang.
Itulah pola umum komponen interaktif Streamlit: JavaScript menggambar, Python memegang keadaan.
""")

# ----------------------------------------------------------------------------
# 6. TAB CONNECTIONS (jalur antara dua entitas)
# ----------------------------------------------------------------------------
with tab_jalur:
    tampilkan_tip(LABEL_TAB[1])
    st.markdown("#### Apakah A terhubung ke B? Lewat siapa?")
    st.caption("Mencari sampai tiga jalur terpendek di graf tak berarah, lalu membacakannya sebagai kalimat.")
    PASANGAN = [("Vladimir Putin", "Igor Sechin"), ("Yevgeny Prigozhin", "Kim Jong-un"),
                ("Sa'id Ahmad Muhammad Al-Jamal", "Ali Khamenei"), ("Sa'id Ahmad Muhammad Al-Jamal", "Vladimir Putin")]
    pilih = st.radio("Contoh pasangan", ["Pilih sendiri"] + [f"{a} ↔ {b}" for a, b in PASANGAN], horizontal=True,
                     label_visibility="collapsed")
    ca, cb = st.columns(2)
    if pilih == "Pilih sendiri":
        with ca:
            id_a = kotak_cari("Entitas A", "jalur_a")
        with cb:
            id_b = kotak_cari("Entitas B", "jalur_b")
    else:
        nama_a, nama_b = PASANGAN[[f"{a} ↔ {b}" for a, b in PASANGAN].index(pilih)]
        id_a, id_b = cari_id(nama_a), cari_id(nama_b)
        ca.info(f"A: {simpul.loc[id_a, 'nama'] if id_a else nama_a}")
        cb.info(f"B: {simpul.loc[id_b, 'nama'] if id_b else nama_b}")

    maks_panjang = st.slider("Panjang jalur maksimum (relasi)", 2, 8, 6, help="Jalur yang lebih panjang dari ini tidak dicari; "
                             "makin panjang, makin lemah maknanya.")
    if id_a and id_b:
        if id_a == id_b:
            st.warning("Pilih dua entitas yang berbeda.")
        else:
            jalur = graf.jalur_terpendek(H, id_a, id_b, maks_jalur=3, maks_panjang=maks_panjang)
            if not jalur:
                st.error(f"Tidak ada jalur (sampai {maks_panjang} relasi) antara keduanya di snapshot ini. "
                         "Keduanya mungkin berada di komponen terhubung yang berbeda, atau jalurnya lebih panjang.")
            else:
                st.success(f"Ditemukan {len(jalur)} jalur; yang terpendek {len(jalur[0]) - 1} relasi.")
                gabung: list[str] = []
                for j in jalur:
                    for n in j:
                        if n not in gabung:
                            gabung.append(n)
                kj, kk = st.columns([1.6, 1])
                with kj:
                    el = graf.elemen_cytoscape(G, simpul, gabung, pusat=id_a)
                    for n in el["nodes"]:
                        if n["data"]["id"] in (id_a, id_b):
                            n["data"]["nama"] = ("A: " if n["data"]["id"] == id_a else "B: ") + n["data"]["nama"]
                    st_link_analysis(el, layout="dagre", node_styles=GAYA_SIMPUL, edge_styles=GAYA_RELASI,
                                     height=520, key="graf_jalur")
                with kk:
                    for i, j in enumerate(jalur, 1):
                        st.markdown(f"**Jalur {i}** · {len(j) - 1} relasi")
                        for kalimat in graf.ceritakan_jalur(G, j):
                            st.markdown(f"- {kalimat}")
                    if st.button("Buka jalur ini di Explorer", key="buka_jalur"):
                        ss.pusat, ss.terpilih, ss.tampil = id_a, id_a, gabung
                        st.toast("Jalur dimuat ke tab Explorer.")
    belajar("jalur terpendek", """
Pertanyaan "lewat siapa A terhubung ke B" adalah soal **jalur terpendek** di graf tak berbobot. networkx menyelesaikannya
dengan BFS dua arah (`nx.shortest_path`), dan untuk beberapa jalur alternatif ada `nx.shortest_simple_paths` (algoritma
Yen) yang menghasilkan jalur dari yang terpendek ke yang lebih panjang satu per satu.

```python
for jalur in nx.shortest_simple_paths(H, a, b):
    if len(jalur) - 1 > 6:
        break           # terlalu panjang untuk dibaca; berhenti
    hasil.append(jalur)
    if len(hasil) == 3:
        break
```

Dua catatan penting. Pertama, jalur dicari di graf **tak berarah**: "A memiliki B" dan "B dimiliki A" sama saja untuk
pertanyaan keterhubungan. Kedua, jalur pendek **bukan bukti**: dua orang bisa "terhubung" hanya karena sama-sama anggota
satu partai. Karena itu setiap langkah dibacakan lengkap dengan jenis relasinya, supaya pembaca bisa menilai sendiri.
""")

# ----------------------------------------------------------------------------
# 7. TAB SHADOW FLEET (kapal)
# ----------------------------------------------------------------------------
with tab_kapal:
    tampilkan_tip(LABEL_TAB[2])
    kapal = kapal_cache()
    kapal_s = kapal[kapal["tersanksi"] == 1]
    foc = kapal_s["bendera"].isin(muat_data.BENDERA_KEMUDAHAN).mean() if len(kapal_s) else 0
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Kapal tersanksi", angka(len(kapal_s)))
    m2.metric("Punya MMSI", angka((kapal_s["mmsi"] != "").sum()), help="Bisa dicocokkan dengan siaran AIS.")
    tanker = kapal_s["jenis_kapal"].str.contains("Tanker", case=False).mean() if len(kapal_s) else 0
    m3.metric("Tanker", f"{tanker:.0%}", help="Porsi kapal tersanksi yang berjenis tanker minyak/kimia/gas.")
    m4.metric("Bendera kemudahan", f"{foc:.0%}", help="Terdaftar di negara 'flag of convenience' menurut daftar ITF (Panama, Liberia, Kamerun, Gabon, ...).")
    umur = graf.umur_kapal(kapal_s["tahun"])
    m5.metric("Umur median", f"{int(umur.median())} tahun" if len(umur) else "-", help="Armada bayangan identik dengan tanker tua.")

    with st.expander("🏢 Siapa yang memegang kapal terbanyak?"):
        armada = armada_cache(15).copy()
        if armada.empty:
            st.caption("Belum ada relasi kepemilikan kapal di data.")
        else:
            armada["Pemilik"] = ["● " + n if t else "○ " + n for n, t in zip(armada["nama"], armada["tersanksi"])]
            armada["Tipe"] = armada["tipe"].map(label_tipe)
            st.dataframe(armada[["Pemilik", "Tipe", "kapal", "kapal_tersanksi"]]
                         .rename(columns={"kapal": "Kapal", "kapal_tersanksi": "…tersanksi"}),
                         hide_index=True, width="stretch")
            st.caption("● = pemilik ikut tersanksi. Dihitung dari relasi langsung (pemilik, operator, perwakilan) ke kapal.")

    su = graf.sebaran_umur(umur)
    fig_umur = px.bar(su, x="kelas", y="jumlah", text="jumlah", title="Umur kapal tersanksi",
                      color="kelas", color_discrete_map={"≥ 25 tahun": EMAS}, color_discrete_sequence=[BIRU] * 3,
                      custom_data=["persen"])
    fig_umur.update_traces(hovertemplate="%{x}: %{y} kapal (%{customdata[0]}%)<extra></extra>", marker_line_width=0,
                           textposition="outside", cliponaxis=False)
    fig_umur.update_layout(showlegend=False, xaxis_title=None, yaxis_title="kapal")
    aksesibel.tampilkan_grafik(st, "g1", rapikan(fig_umur, 300), width="stretch")
    st.caption("Emas = 25 tahun ke atas, usia ketika tanker biasanya sudah pensiun dari pasar resmi.")

    g1, g2 = st.columns(2)
    with g1:
        bendera = kapal_s["nama_bendera"].replace("", "Tidak tercatat").value_counts().head(15).reset_index()
        bendera.columns = ["bendera", "jumlah"]
        fig = px.bar(bendera.sort_values("jumlah"), x="jumlah", y="bendera", orientation="h",
                     title="Bendera kapal tersanksi (15 teratas)", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{y}: %{x} kapal<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g2", rapikan(fig, 440), width="stretch")
    with g2:
        jenis = kapal_s["jenis_kapal"].replace("", "Tidak tercatat").value_counts().head(12).reset_index()
        jenis.columns = ["jenis", "jumlah"]
        fig = px.bar(jenis.sort_values("jumlah"), x="jumlah", y="jenis", orientation="h",
                     title="Jenis kapal", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{y}: %{x} kapal<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g3", rapikan(fig, 440), width="stretch")

    g3, g4 = st.columns(2)
    with g3:
        otoritas = graf.hitung_dataset(kapal_s, JUDUL_DATASET, 10)
        otoritas["judul"] = otoritas["judul"].str.slice(0, 48)
        fig = px.bar(otoritas.sort_values("jumlah"), x="jumlah", y="judul", orientation="h",
                     title="Siapa yang mendaftarkan (dataset sumber)", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{y}: %{x} kapal<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g4", rapikan(fig, 400), width="stretch")
    with g4:
        th = kapal_s["tahun"].dropna().astype(int)
        th = th[(th > 1950) & (th <= pd.Timestamp.now(tz="UTC").year)]
        fig = px.histogram(th, nbins=30, title="Tahun pembuatan kapal tersanksi", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{x}: %{y} kapal<extra></extra>", marker_line_width=0)
        fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="kapal", bargap=0.08)
        aksesibel.tampilkan_grafik(st, "g5", rapikan(fig, 400), width="stretch")

    st.markdown("#### Daftar kapal")
    f1, f2, f3 = st.columns([1, 1, 2])
    pil_bendera = f1.multiselect("Bendera", sorted(kapal_s["nama_bendera"].replace("", "Tidak tercatat").unique()))
    pil_jenis = f2.multiselect("Jenis", sorted(kapal_s["jenis_kapal"].replace("", "Tidak tercatat").unique()))
    teks_kapal = f3.text_input("Cari nama / IMO / MMSI / pemilik", key="cari_kapal")
    tampil_kapal = kapal_s.copy()
    tampil_kapal["nama_bendera"] = tampil_kapal["nama_bendera"].replace("", "Tidak tercatat")
    tampil_kapal["jenis_kapal"] = tampil_kapal["jenis_kapal"].replace("", "Tidak tercatat")
    if pil_bendera:
        tampil_kapal = tampil_kapal[tampil_kapal["nama_bendera"].isin(pil_bendera)]
    if pil_jenis:
        tampil_kapal = tampil_kapal[tampil_kapal["jenis_kapal"].isin(pil_jenis)]
    if teks_kapal.strip():
        q = teks_kapal.strip().lower()
        tampil_kapal = tampil_kapal[
            tampil_kapal["nama"].str.lower().str.contains(q, regex=False) | tampil_kapal["imo"].str.contains(q, regex=False)
            | tampil_kapal["mmsi"].str.contains(q, regex=False) | tampil_kapal["pemilik"].str.lower().str.contains(q, regex=False)
        ]
    st.dataframe(
        tampil_kapal.sort_values("jumlah_relasi", ascending=False)[
            ["nama", "nama_bendera", "jenis_kapal", "imo", "mmsi", "tahun", "program", "pemilik", "jumlah_relasi"]
        ].rename(columns={"nama": "Kapal", "nama_bendera": "Bendera", "jenis_kapal": "Jenis", "imo": "IMO", "mmsi": "MMSI",
                          "tahun": "Dibangun", "program": "Program", "pemilik": "Pemilik / operator tercatat",
                          "jumlah_relasi": "Relasi"}),
        hide_index=True, width="stretch", height=380,
    )
    st.caption(f"{angka(len(tampil_kapal))} kapal ditampilkan. Klik judul kolom untuk mengurutkan.")
    st.download_button("⬇️ Download daftar kapal (CSV)", graf.ekspor_kapal_csv(tampil_kapal.sort_values("jumlah_relasi", ascending=False)),
                       "kapal_tersanksi.csv", "text/csv")

    st.markdown("#### Rantai kepemilikan sebuah kapal")
    pilihan_kapal = kapal_s[kapal_s["jumlah_relasi"] > 0].sort_values("jumlah_relasi", ascending=False)
    id_kapal = st.selectbox("Pilih kapal (diurutkan dari yang paling banyak relasinya)", pilihan_kapal.index.tolist(),
                            format_func=lambda i: f"{simpul.loc[i, 'nama']} · {nama_negara(simpul.loc[i, 'bendera']) or '?'} · "
                                                  f"IMO {simpul.loc[i, 'imo'] or '-'} · {int(DERAJAT.get(i, 0))} relasi")
    if id_kapal:
        rantai = graf.rantai_pemilik(G, id_kapal, maks_hop=4)
        rk1, rk2 = st.columns([1.4, 1])
        with rk1:
            ids_rantai = [id_kapal] + [n for r in rantai for n, _ in r]
            ids_rantai = list(dict.fromkeys(ids_rantai))[:60]
            st_link_analysis(graf.elemen_cytoscape(G, simpul, ids_rantai, pusat=id_kapal), layout="breadthfirst",
                             node_styles=GAYA_SIMPUL, edge_styles=GAYA_RELASI, height=420, key="graf_kapal")
        with rk2:
            if not rantai:
                st.info("Tidak ada relasi 'masuk' (pemilik/operator) yang tercatat untuk kapal ini.")
            for r in rantai[:8]:
                teks = " ← ".join(f"**{simpul.loc[n, 'nama'][:40]}** ({label_relasi(t)})" for n, t in r)
                st.markdown(f"- {simpul.loc[id_kapal, 'nama']} ← {teks}")
            if len(rantai) > 8:
                st.caption(f"... dan {len(rantai) - 8} rantai lain.")
            if st.button("Buka kapal ini di Explorer", key="buka_kapal"):
                mulai_dari(id_kapal)
                st.toast("Dimuat ke tab Explorer.")

    st.markdown("#### 📡 Live AIS: kapal tersanksi mana yang sedang memancar?")
    kapal_mmsi = kapal_s[kapal_s["mmsi"].str.fullmatch(r"\d{9}")]
    KELOMPOK_AIS = {
        "Paling banyak relasi di graf": kapal_mmsi.sort_values("jumlah_relasi", ascending=False),
        "Bendera Rusia": kapal_mmsi[kapal_mmsi["bendera"] == "ru"],
        "Bendera Iran": kapal_mmsi[kapal_mmsi["bendera"] == "ir"],
        "Bendera Korea Utara": kapal_mmsi[kapal_mmsi["bendera"] == "kp"],
        "Bendera kemudahan (Panama, Gabon, Kamerun, ...)": kapal_mmsi[kapal_mmsi["bendera"].isin(muat_data.BENDERA_KEMUDAHAN)],
        "Tanker": kapal_mmsi[kapal_mmsi["jenis_kapal"].str.contains("Tanker", case=False)],
        "Terbaru masuk daftar": kapal_mmsi.sort_values("pertama_terlihat", ascending=False),
    }
    with st.expander("Cari posisi terakhir kapal tersanksi", expanded=True):
        st.markdown(
            "AIS adalah sinyal identitas dan posisi yang wajib dipancarkan kapal besar. Browser kamu menanyakan posisi terakhir "
            "kapal-kapal tersanksi ke [Open Waters AIS](https://openwaters.io/ais/), tanpa kunci "
            f"(paling banyak **{ais.MAKS_MMSI} kapal per menit**, dari {angka(len(kapal_mmsi))} kapal tersanksi yang punya MMSI). "
            "Kapal yang mematikan AIS (praktik umum armada bayangan) tidak akan muncul, dan itu sendiri sebuah temuan."
        )
        ka1, ka2 = st.columns([2, 1])
        nama_kelompok = ka1.selectbox("Kelompok kapal yang dipantau", list(KELOMPOK_AIS))
        umur = ka2.select_slider("Laporan paling lama", list(ais.UMUR_LAPORAN), value="24 jam")
        kelompok = KELOMPOK_AIS[nama_kelompok]
        daftar_mmsi = ais.pilih_mmsi(kelompok["mmsi"].tolist())
        st.caption(f"{len(daftar_mmsi)} MMSI ditanyakan" +
                   (f" (dari {angka(len(kelompok))} kapal di kelompok ini; sisanya di luar batas)." if len(kelompok) > len(daftar_mmsi) else "."))
        if st.button("📡 Cari posisi sekarang", type="primary", disabled=not daftar_mmsi):
            # Permintaan disimpan supaya mengganti kelompok sesudahnya tidak mengubah pencarian yang sedang berjalan.
            ss["ais_minta"] = (ss.get("ais_minta", (0,))[0] + 1, daftar_mmsi, umur, nama_kelompok)
        if "ais_minta" in ss:
            nomor, mmsi_minta, umur_minta, kel_minta = ss["ais_minta"]
            jawaban = ais_browser.ambil(ais.url_mmsi(mmsi_minta, ais.UMUR_LAPORAN[umur_minta]), nomor)
            if ss.get("ais_diolah") != nomor:
                if jawaban is None:
                    st.info(f"Menanyakan posisi {len(mmsi_minta)} kapal ke {ais.NAMA_SUMBER}...")
                else:
                    ss["ais_diolah"] = nomor
                    try:
                        df_pos, n_gagal = ais.baca_jawaban(jawaban, mmsi_minta)
                        ss["ais_hasil"] = (ais.gabung_dengan_kapal(df_pos, kapal_s), n_gagal, ais.sekarang_utc(),
                                           kel_minta, len(mmsi_minta), umur_minta)
                    except ais.AisError as exc:
                        st.error(str(exc))
        if "ais_hasil" in ss:
            df_pos, n_gagal, waktu, kel_hasil, n_dipantau, umur_hasil = ss["ais_hasil"]
            a1, a2, a3 = st.columns(3)
            a1.metric("MMSI dipantau", angka(n_dipantau), help=kel_hasil)
            a2.metric("Laporan paling lama", umur_hasil)
            a3.metric("Kapal tersanksi terdengar", angka(len(df_pos)))
            if n_gagal:
                st.warning(f"{n_gagal} permintaan gagal, jadi sebagian kapal belum ditanyakan. Tunggu semenit, lalu coba lagi.")
            if df_pos.empty:
                st.info("Tidak ada kapal dalam kelompok ini yang terdengar selama rentang itu. Coba kelompok lain atau rentang "
                        "yang lebih panjang; penerima sukarelawan tidak ada di semua laut, dan banyak kapal tersanksi memang "
                        "mematikan AIS.")
            else:
                fig = go.Figure(go.Scattergeo(
                    lat=df_pos["lat"], lon=df_pos["lon"], mode="markers",
                    marker=dict(size=10, color=MERAH, line=dict(width=1, color="#ffffff")),
                    text=[ais.teks_hover(b, nama_negara) for _, b in df_pos.iterrows()],
                    hovertemplate="%{text}<extra></extra>",
                ))
                fig.update_geos(projection_type="natural earth", showcountries=True, countrycolor="#243044",
                                showland=True, landcolor="#151a24", showocean=True, oceancolor="#0b0e14",
                                coastlinecolor="#2b3a55", bgcolor="rgba(0,0,0,0)")
                fig.update_layout(title=f"Kapal tersanksi yang memancar AIS · {kel_hasil} · {waktu:%d %b %Y %H:%M} UTC")
                aksesibel.tampilkan_grafik(st, "g6", rapikan(fig, 480), width="stretch")
                st.caption("Data: [Open Waters AIS](https://openwaters.io/ais/). Bukan untuk navigasi.")
                st.dataframe(df_pos[["nama", "nama_ais", "bendera", "imo", "mmsi", "lat", "lon", "sog_knot", "status_nav", "waktu_pesan", "program"]]
                             .rename(columns={"nama": "Nama di daftar", "nama_ais": "Nama di AIS", "bendera": "Bendera",
                                              "sog_knot": "Kecepatan (knot)", "status_nav": "Status", "waktu_pesan": "Dilaporkan (UTC)", "program": "Program"}),
                             hide_index=True, width="stretch")
    belajar("armada bayangan dan AIS", """
"**Armada bayangan**" (shadow fleet) adalah sebutan untuk ratusan tanker tua yang mengangkut minyak Rusia, Iran, dan
Venezuela sambil menghindari sanksi: berbendera kemudahan (Panama, Gabon, Kamerun), berpindah pemilik lewat perusahaan
cangkang, asuransi tidak jelas, dan sering mematikan AIS. Tiga pola itu semuanya bisa dilihat di data:

- **Bendera**: bandingkan grafik bendera dengan daftar *flag of convenience* ITF (`BENDERA_KEMUDAHAN` di `src/muat_data.py`).
- **Umur**: tanker komersial normal dipensiunkan sekitar 20 tahun; lihat median umur di atas.
- **Pemilik berlapis**: `rantai_pemilik()` menelusuri relasi masuk (Ownership, Directorship, Representation, UnknownLink)
  sampai empat lapis, dengan DFS sederhana yang menyimpan jejak.

```python
def telusur(n, jejak, terlihat):
    atas = [(u, d["tipe"]) for u, _, d in G.in_edges(n, data=True) if d["tipe"] in DIIKUTI and u not in terlihat]
    if not atas or len(jejak) >= maks_hop:
        rantai.append(jejak); return
    for u, t in atas:
        telusur(u, jejak + [(u, t)], terlihat | {u})
```

Untuk AIS: setiap kapal punya **MMSI** (identitas radio 9 digit) dan **IMO** (nomor lambung seumur hidup). Daftar sanksi
mencatat keduanya, sehingga posisi AIS bisa dicocokkan langsung lewat MMSI. Open Waters AIS menerima 10 MMSI per permintaan dan
20 permintaan per menit, karena itu kapal dipilih per kelompok dan dibatasi 200. Yang mengirim permintaannya browser
pengunjung (`src/ais_browser.py`), supaya batas itu tidak dipakai bersama semua pengunjung aplikasi.
""")

# ----------------------------------------------------------------------------
# 8. TAB NETWORK STATS
# ----------------------------------------------------------------------------
with tab_stat:
    tampilkan_tip(LABEL_TAB[3])
    temuan = graf.temuan_cepat(H, simpul)
    if temuan:
        st.markdown("**Temuan cepat:**\n" + "\n".join(f"- {k}" for k in temuan))
    s1, s2 = st.columns(2)
    with s1:
        tipe_df = simpul.groupby(["tipe", "tersanksi"]).size().reset_index(name="jumlah")
        tipe_df["Tipe"] = tipe_df["tipe"].map(label_tipe)
        tipe_df["Status"] = tipe_df["tersanksi"].map({1: "Tersanksi", 0: "Hanya terhubung"})
        fig = px.bar(tipe_df, x="jumlah", y="Tipe", color="Status", orientation="h", barmode="stack",
                     title="Entitas per tipe dan status", color_discrete_map={"Tersanksi": EMAS, "Hanya terhubung": ABU},
                     category_orders={"Tipe": [label_tipe(t) for t in ["Company", "Person", "Vessel", "Organization", "Airplane", "LegalEntity", "PublicBody", "Asset"]]})
        fig.update_traces(hovertemplate="%{y} · %{x}<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g7", rapikan(fig, 380), width="stretch")
    with s2:
        rel_df = relasi["tipe"].value_counts().reset_index()
        rel_df.columns = ["tipe", "jumlah"]
        rel_df["Relasi"] = rel_df["tipe"].map(lambda t: f"{t} ({label_relasi(t)})")
        fig = px.bar(rel_df.sort_values("jumlah"), x="jumlah", y="Relasi", orientation="h", title="Jenis relasi",
                     color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{y}: %{x}<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g8", rapikan(fig, 380), width="stretch")

    s3, s4 = st.columns(2)
    with s3:
        dist = graf.distribusi_derajat(H)
        fig = px.bar(dist, x="derajat", y="jumlah", title="Distribusi derajat (jumlah relasi per entitas)",
                     color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{x} relasi: %{y} entitas<extra></extra>", marker_line_width=0)
        fig.update_layout(xaxis_title="relasi per entitas", yaxis_title=None)
        aksesibel.tampilkan_grafik(st, "g9", rapikan(fig, 360), width="stretch")
        st.caption(f"Median {R['derajat_median']:.0f} relasi, rata-rata {R['derajat_rata']:.1f}, maksimum {angka(R['derajat_maks'])}. "
                   "Sebagian kecil simpul memegang sebagian besar relasi, pola 'ekor panjang' yang khas jaringan sosial.")
    with s4:
        komp = komponen_cache()
        kd = pd.DataFrame({"peringkat": [f"#{i + 1}" for i in range(min(12, len(komp)))], "ukuran": komp[:12]})
        fig = px.bar(kd, x="peringkat", y="ukuran", title="12 komponen terhubung terbesar", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{x}: %{y} entitas<extra></extra>", marker_line_width=0)
        fig.update_layout(xaxis_title=None, yaxis_title="entitas", yaxis_type="log")
        aksesibel.tampilkan_grafik(st, "g10", rapikan(fig, 360), width="stretch")
        st.caption(f"Komponen terbesar memuat {komp[0] / R['simpul']:.0%} entitas; {angka(len(komp))} komponen lain terpisah "
                   "(skala logaritmik).")

    st.markdown("#### Simpul paling terhubung")
    h1, h2, h3 = st.columns(3)
    for kolom, tipe, judul in ((h1, "Person", "Orang"), (h2, "Company", "Perusahaan"), (h3, "Vessel", "Kapal")):
        with kolom:
            hub = graf.peringkat_hub(H, simpul, tipe, 10)
            hub["Negara"] = hub["negara"].map(lambda t: ", ".join(muat_data.daftar_negara(t, maks=2)))
            hub["Nama"] = ["● " + n if t else "○ " + n for n, t in zip(hub["nama"], hub["tersanksi"])]
            st.markdown(f"**{judul}**")
            st.dataframe(hub[["Nama", "Negara", "derajat"]].rename(columns={"derajat": "Relasi"}), hide_index=True,
                         width="stretch", height=390)

    st.markdown("#### Tidak dalam daftar, tetapi dekat")
    st.caption("Entitas yang tidak tersanksi, diurutkan dari yang paling banyak bertetangga langsung dengan entitas tersanksi. "
               "Pola khas analisis keterkaitan; sering berisi pihak netral (badan klasifikasi kapal, partai, bank) yang "
               "kebetulan menyentuh banyak nama.")
    pap = paparan_cache(20)
    if not pap.empty:
        pap["Tipe"] = pap["tipe"].map(label_tipe)
        pap["Negara"] = pap["negara"].map(lambda t: ", ".join(muat_data.daftar_negara(t, maks=2)))
        st.dataframe(pap[["nama", "Tipe", "Negara", "tetangga_tersanksi", "derajat"]]
                     .rename(columns={"nama": "Entitas", "tetangga_tersanksi": "Tetangga tersanksi", "derajat": "Total relasi"}),
                     hide_index=True, width="stretch", height=380)

    s5, s6 = st.columns(2)
    with s5:
        neg = graf.hitung_per_negara(simpul[simpul["tersanksi"] == 1], 15)
        fig = px.bar(neg.sort_values("jumlah"), x="jumlah", y="negara", orientation="h",
                     title="Negara entitas tersanksi (15 teratas)", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{y}: %{x}<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g11", rapikan(fig, 440), width="stretch")
    with s6:
        prog = graf.hitung_program(simpul, 15)
        fig = px.bar(prog.sort_values("jumlah"), x="jumlah", y="program", orientation="h",
                     title="Program sanksi terbanyak", color_discrete_sequence=[BIRU])
        fig.update_traces(hovertemplate="%{y}: %{x}<extra></extra>", marker_line_width=0)
        aksesibel.tampilkan_grafik(st, "g12", rapikan(fig, 440), width="stretch")
    belajar("ukuran-ukuran jaringan", """
Beberapa istilah yang dipakai di tab ini:

- **Derajat** (degree): jumlah relasi sebuah simpul. Simpul berderajat tinggi disebut **hub**.
- **Komponen terhubung**: kelompok simpul yang saling bisa dicapai. Graf sanksi ternyata sangat terfragmentasi: ada
  ribuan komponen kecil (satu orang dan dua perusahaannya) dan satu komponen raksasa yang menyatukan Rusia, Iran, dan
  Korea Utara lewat perusahaan perantara.
- **Paparan** (exposure): untuk simpul yang tidak tersanksi, berapa tetangganya yang tersanksi. Ini versi paling
  sederhana dari "risiko menular" yang dipakai perangkat kepatuhan; versi lanjutannya memakai PageRank berpersonalisasi.

```python
deg = pd.Series(dict(H.degree()))
komponen = sorted((len(c) for c in nx.connected_components(H)), reverse=True)
paparan = {v: sum(H.nodes[u]["tersanksi"] for u in H.neighbors(v)) for v in H if not H.nodes[v]["tersanksi"]}
```

Grafik komponen memakai **skala logaritmik** karena komponen #1 ribuan kali lebih besar dari #12; pada skala biasa
sebelas batang lainnya tidak akan terlihat.
""")

# ----------------------------------------------------------------------------
# 9. TAB DATA & SOURCES
# ----------------------------------------------------------------------------
with tab_data:
    tampilkan_tip(LABEL_TAB[4])
    st.markdown(f"""
#### Sumber
- **[OpenSanctions](https://www.opensanctions.org)**, koleksi *default*: gabungan {angka(meta.get('jumlah_dataset', 0))}+ dataset
  resmi (OFAC AS, Uni Eropa, OFSI Inggris, DK PBB, NSDC Ukraina, SECO Swiss, dan lain-lain) ditambah pengayaan dari
  register perusahaan publik (EGRUL Rusia, Companies House, GLEIF, ICIJ Offshore Leaks) dan Wikidata. Data dalam format
  **FollowTheMoney (FtM)**, lisensi **CC BY-NC 4.0** (bebas untuk penggunaan non-komersial dengan atribusi).
- **[Open Waters AIS](https://openwaters.io/ais/)**: posisi AIS terakhir, dicocokkan lewat MMSI kapal tersanksi. Gratis untuk
  penggunaan non-komersial.

#### Cara data dipangkas
Koleksi *default* berisi ±3,9 juta entitas (2,5 GB). `scripts/bangun_data.py` menyimpan hanya yang relevan untuk
analisis keterkaitan:

1. **Benih** = entitas bertopik `sanction`, `sanction.linked`, `sanction.counter`, atau `export.control`
   ({angka(meta.get('benih_tersanksi', 0))} entitas).
2. **Relasi** disimpan bila menyentuh minimal satu benih. Relasi dari register perusahaan (`ext_*`) hanya disimpan bila
   salah satu ujungnya **orang atau kapal** tersanksi, karena lembaga negara yang disanksi tercatat memiliki ribuan badan
   usaha yang tidak menambah cerita. Setiap benih menyimpan paling banyak 60 tetangga yang tidak tersanksi.
3. **Simpul** = benih yang punya relasi + semua tetangganya. Entitas tersanksi yang tidak punya relasi tercatat
   (mayoritas daftar) tidak dimuat.

Hasil: **{angka(meta['jumlah_simpul'])} simpul** dan **{angka(meta['jumlah_relasi'])} relasi**, dibangun {meta.get('dibangun_pada', '')}.
GitHub Actions membangun ulang snapshot ini setiap awal bulan.

#### Keterbatasan
- Nama di graf **bukan bukti pelanggaran**. Entitas yang tidak tersanksi tampil karena punya relasi tercatat.
- OpenSanctions menggabungkan banyak sumber dengan kualitas berbeda; duplikat dan nama transliterasi ganda masih ada.
- Relasi `UnknownLink` berarti sumber menyebut keterkaitan tanpa merinci jenisnya.
- Pemangkasan 60 tetangga per benih membuat hub besar (kementerian, konglomerat) tampak lebih kecil dari aslinya.
- Jalur terpendek dicari di graf tak berarah, sehingga "A memiliki B" dan "B memiliki A" diperlakukan sama.
""")
    st.markdown("#### Dataset sumber yang muncul di graf")
    ds = data.dataset.head(40).copy()
    ds["judul"] = ds.apply(lambda r: f"[{r['judul']}]({r['url']})" if r["url"] else r["judul"], axis=1)
    ds["negara_penerbit"] = ds["negara_penerbit"].map(nama_negara)
    st.dataframe(ds[["judul", "penerbit", "negara_penerbit", "jumlah_simpul", "jumlah_relasi"]]
                 .rename(columns={"judul": "Dataset", "penerbit": "Penerbit", "negara_penerbit": "Negara",
                                  "jumlah_simpul": "Entitas", "jumlah_relasi": "Relasi"}),
                 hide_index=True, width="stretch", height=420,
                 column_config={"Dataset": st.column_config.LinkColumn("Dataset", display_text=r"\[(.*)\]")})
    d1, d2, d3 = st.columns(3)
    with open(Path(muat_data.DIR_DATA) / "simpul.csv.gz", "rb") as f:
        d1.download_button("⬇️ simpul.csv.gz", f.read(), "simpul.csv.gz", "application/gzip", width="stretch")
    with open(Path(muat_data.DIR_DATA) / "relasi.csv.gz", "rb") as f:
        d2.download_button("⬇️ relasi.csv.gz", f.read(), "relasi.csv.gz", "application/gzip", width="stretch")
    d3.download_button("⬇️ kapal_tersanksi.csv", kapal_cache().to_csv(index=False).encode(), "kapal_tersanksi.csv", "text/csv",
                       width="stretch")
    st.download_button("📝 Unduh laporan Markdown", laporan.laporan_markdown(H, simpul, relasi).encode("utf-8"),
                       "laporan_graf_sanksi.md", "text/markdown",
                       help="Angka utama graf, negara dan program sanksi teratas, serta hub terbesar dalam format Markdown.")
    with st.expander("📣 Teks ringkas untuk dibagikan"):
        st.caption("Satu paragraf (maks. 280 karakter) yang merangkum graf saat ini. Salin dari kotak di bawah.")
        st.code(laporan.teks_bagikan(H, simpul, relasi), language=None)
    with st.expander("🩺 Cek kualitas data"):
        st.caption("Pemeriksaan otomatis: ID ganda, nama kosong, relasi ke simpul yang tidak ada, kapal tanpa IMO/MMSI, "
                   "persen kepemilikan tidak wajar. Baris berstatus *perhatian* perlu dicek sebelum angka dikutip.")
        st.dataframe(laporan.cek_kualitas(simpul, relasi), width="stretch", hide_index=True)
    st.info(DISCLAIMER)

# ----------------------------------------------------------------------------
# 10. TAB HOW IT WORKS
# ----------------------------------------------------------------------------
with tab_cara:
    tampilkan_tip(LABEL_TAB[5])
    # APA: cakupan dan umur setiap dataset. MENGAPA: rincian dari lencana 🕒 di sidebar.
    with st.expander("📅 Cakupan & kesegaran data"):
        st.caption("Tanggal terakhir tiap dataset dibanding hari ini. Status mengikuti jadwal pembaruan sumbernya: "
                   "🟢 sesuai jadwal, 🟡 mulai terlambat, 🔴 jauh lewat jadwal, ⚪ arsip yang memang tidak diperbarui.")
        st.dataframe(kesegaran.tabel_kesegaran(KESEGARAN), hide_index=True, width="stretch")
    # APA: kamus data per berkas dan kolom. MENGAPA: jenis, isi kosong, dan rentang tiap kolom kelihatan tanpa membuka
    # berkasnya; dokumen Markdown-nya bisa diunduh.
    with st.expander(kamus_data.JUDUL):
        st.caption(kamus_data.PENGANTAR)
        kamus = muat_kamus_data()
        if not kamus:
            st.info(kamus_data.TANPA_DATA)
        else:
            st.caption(kamus_data.teks_ringkasan(kamus))
            st.dataframe(pd.DataFrame(kamus_data.tabel_berkas(kamus)), hide_index=True, width="stretch")
            pilihan_kamus = st.selectbox("Berkas", [b.nama for b in kamus], key="kamus_berkas")
            berkas_kamus = next(b for b in kamus if b.nama == pilihan_kamus)
            st.dataframe(pd.DataFrame(kamus_data.tabel_kolom(berkas_kamus)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh kamus data (.md)", kamus_data.teks_markdown(kamus),
                               kamus_data.NAMA_BERKAS, "text/markdown", key="unduh_kamus")
    # APA: sebaran satu kolom angka dan baris yang menyimpang. MENGAPA: satu nilai ekstrem cukup untuk menggeser rata-rata
    # dan skala grafik; median, kuartil, dan daftar pencilan menunjukkan baris mana yang perlu dicek lebih dulu.
    with st.expander(sebaran.JUDUL):
        st.caption(sebaran.PENGANTAR)
        sb_tabel = muat_tabel_sebaran()
        if not sb_tabel:
            st.info(sebaran.TANPA_DATA)
        else:
            sb_nama = list(sb_tabel)
            sb_berkas = st.selectbox(
                "Berkas data", sb_nama, key="sebaran_berkas",
                index=sb_nama.index(sebaran.BERKAS_CONTOH) if sebaran.BERKAS_CONTOH in sb_nama else 0,
            )
            sb_df = sb_tabel[sb_berkas]
            sb_opsi = sebaran.kolom_angka(sb_df)
            sb_awal = sebaran.kolom_bawaan(sb_df)
            sb_kiri, sb_kanan = st.columns(2)
            sb_kolom = sb_kiri.selectbox("Kolom angka", sb_opsi, key="sebaran_kolom",
                                         index=sb_opsi.index(sb_awal) if sb_awal in sb_opsi else 0)
            sb_pengali = sb_kanan.radio("Batas pencilan", sebaran.PILIHAN_PENGALI, horizontal=True,
                                        key="sebaran_pengali", format_func=sebaran.format_pengali)
            sb_hasil = sebaran.ringkas(sb_df, sb_kolom, sb_pengali)
            st.caption(sebaran.teks_ringkasan(sb_hasil))
            aksesibel.tampilkan_grafik(st, "sebaran", sebaran.grafik(sb_df, sb_hasil, template=TEMPLATE),
                                       width="stretch", key="grafik_sebaran")
            st.dataframe(pd.DataFrame(sebaran.tabel_statistik(sb_hasil)), hide_index=True, width="stretch")
            sb_luar = sebaran.pencilan(sb_df, sb_hasil)
            if sb_luar.empty:
                st.info(sebaran.TANPA_PENCILAN)
            else:
                st.dataframe(sb_luar, hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh baris pencilan (.csv)", sebaran.csv_pencilan(sb_df, sb_hasil),
                                   sebaran.nama_berkas_csv(sb_berkas, sb_hasil), "text/csv", key="unduh_pencilan")
    # APA: tabel silang dua kolom kategori. MENGAPA: "berapa per X per Y?" butuh dua sumbu sekaligus, dan di spreadsheet
    # ini berarti pivot table manual yang mudah salah; di sini jumlah di tepi selalu utuh walau kategorinya dilipat.
    with st.expander(tabel_silang.JUDUL):
        st.caption(tabel_silang.PENGANTAR)
        ts_tabel = muat_tabel_silang()
        if not ts_tabel:
            st.info(tabel_silang.TANPA_DATA)
        else:
            ts_nama = list(ts_tabel)
            ts_berkas = st.selectbox(
                "Berkas data", ts_nama, key="silang_berkas",
                index=ts_nama.index(tabel_silang.BERKAS_CONTOH) if tabel_silang.BERKAS_CONTOH in ts_nama else 0,
            )
            ts_df = ts_tabel[ts_berkas]
            ts_baris_awal, ts_kolom_awal, ts_ukuran_awal, ts_angka_awal = tabel_silang.bawaan(ts_df)
            ts_sumbu = tabel_silang.kolom_silang(ts_df)
            ts_kiri, ts_kanan = st.columns(2)
            ts_baris = ts_kiri.selectbox("Baris", ts_sumbu, key="silang_baris", index=ts_sumbu.index(ts_baris_awal))
            ts_opsi_kolom = [s for s in ts_sumbu if s != ts_baris]
            ts_kolom = ts_kanan.selectbox("Kolom", ts_opsi_kolom, key="silang_kolom",
                                          index=ts_opsi_kolom.index(ts_kolom_awal) if ts_kolom_awal in ts_opsi_kolom else 0)
            ts_opsi_ukuran = tabel_silang.ukuran_tersedia(ts_df)
            ts_ukuran = ts_kiri.selectbox("Isi sel", ts_opsi_ukuran, key="silang_ukuran",
                                          index=ts_opsi_ukuran.index(ts_ukuran_awal))
            ts_angka = None
            if ts_ukuran != tabel_silang.BARIS:
                ts_opsi_angka = tabel_silang.kolom_angka(ts_df)
                ts_angka = ts_kanan.selectbox("Kolom angka", ts_opsi_angka, key="silang_angka",
                                              index=ts_opsi_angka.index(ts_angka_awal) if ts_angka_awal in ts_opsi_angka else 0)
            ts_maks = st.radio("Kategori per sumbu", tabel_silang.PILIHAN_MAKS, horizontal=True, key="silang_maks",
                               index=tabel_silang.PILIHAN_MAKS.index(tabel_silang.MAKS_KATEGORI))
            ts_hasil = tabel_silang.hitung(ts_df, ts_baris, ts_kolom, ts_ukuran, ts_angka, ts_maks)
            st.caption(tabel_silang.teks_ringkasan(ts_hasil))
            ts_mode = st.radio("Tampilan", tabel_silang.tampilan_tersedia(ts_hasil), horizontal=True, key="silang_tampilan")
            st.dataframe(tabel_silang.tabel_teks(ts_hasil, ts_mode), hide_index=True, width="stretch")
            if ts_hasil.jumlah_data:
                aksesibel.tampilkan_grafik(st, "silang", tabel_silang.grafik(ts_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_silang")
            st.download_button("⬇️ Unduh tabel silang (.csv)", tabel_silang.csv_silang(ts_hasil, ts_mode),
                               tabel_silang.nama_berkas_csv(ts_berkas, ts_hasil, ts_mode), "text/csv", key="unduh_silang")
    # APA: saring baris satu berkas data dengan syarat per kolom. MENGAPA: "tunjukkan hanya baris yang ..." adalah langkah
    # pertama sebelum menghitung apa pun, dan hasilnya harus bisa dibawa pulang sebagai CSV, bukan hanya dilihat di layar.
    with st.expander(penyaring.JUDUL):
        st.caption(penyaring.PENGANTAR)
        ps_tabel = muat_tabel_penyaring()
        if not ps_tabel:
            st.info(penyaring.TANPA_DATA)
        else:
            ps_nama = list(ps_tabel)
            ps_berkas = st.selectbox(
                "Berkas data", ps_nama, key="saring_berkas",
                index=ps_nama.index(penyaring.BERKAS_CONTOH) if penyaring.BERKAS_CONTOH in ps_nama else 0,
            )
            ps_df = ps_tabel[ps_berkas]
            ps_jenis = penyaring.jenis_kolom(ps_df)
            ps_kolom = st.multiselect("Kolom yang disaring", list(ps_jenis), key="saring_kolom",
                                      placeholder="pilih satu kolom atau lebih")
            ps_syarat = []
            for ps_k in ps_kolom:
                ps_seri = ps_df[ps_k]
                if ps_jenis[ps_k] == penyaring.ANGKA:
                    ps_bawah, ps_atas = penyaring.rentang(ps_seri)
                    if penyaring.bulat(ps_seri):
                        ps_bawah, ps_atas = int(ps_bawah), int(ps_atas)
                    if ps_bawah == ps_atas:
                        st.caption(f"{ps_k}: semua nilainya {penyaring.format_angka(ps_bawah)}, tidak perlu disaring.")
                        continue
                    ps_pilih = st.slider(f"{ps_k} (angka)", ps_bawah, ps_atas, (ps_bawah, ps_atas),
                                         key=f"saring_nilai_{ps_k}")
                    ps_syarat.append(penyaring.syarat_rentang(ps_k, *ps_pilih))
                elif ps_jenis[ps_k] == penyaring.KATEGORI:
                    ps_pilih = st.multiselect(f"{ps_k} (kategori)", penyaring.pilihan(ps_seri),
                                              key=f"saring_nilai_{ps_k}", placeholder="semua nilai")
                    if ps_pilih:
                        ps_syarat.append(penyaring.syarat_pilihan(ps_k, ps_pilih))
                else:
                    ps_kata = st.text_input(f"{ps_k} (teks)", key=f"saring_nilai_{ps_k}", placeholder="potongan kata")
                    if ps_kata.strip():
                        ps_syarat.append(penyaring.syarat_teks(ps_k, ps_kata))
            ps_hasil = penyaring.terapkan(ps_df, ps_syarat)
            st.caption(penyaring.teks_ringkasan(len(ps_df), len(ps_hasil), ps_syarat))
            if ps_syarat:
                st.dataframe(pd.DataFrame(penyaring.tabel_syarat(ps_syarat)), hide_index=True, width="stretch")
            st.dataframe(penyaring.tabel_tampil(ps_hasil), hide_index=True, width="stretch")
            if len(ps_hasil) > penyaring.MAKS_TAMPIL:
                st.caption(f"Hanya {penyaring.MAKS_TAMPIL} baris pertama yang tampil; berkas unduhannya memuat semua baris.")
            st.download_button("⬇️ Unduh hasil saringan (.csv)", penyaring.csv_hasil(ps_hasil),
                               penyaring.nama_berkas_csv(ps_berkas, ps_syarat), "text/csv", key="unduh_saringan")
    # APA: seberapa terpusat satu ukuran di segelintir kategori. MENGAPA: klasemen menunjukkan siapa yang terbesar, tetapi
    # belum menjawab apakah yang terbesar itu menguasai semuanya; diagram Pareto dan HHI menjawabnya dengan angka.
    with st.expander(konsentrasi.JUDUL):
        st.caption(konsentrasi.PENGANTAR)
        ks_tabel = muat_tabel_klasemen()
        if not ks_tabel:
            st.info(konsentrasi.TANPA_DATA)
        else:
            ks_nama = list(ks_tabel)
            ks_berkas = st.selectbox(
                "Berkas data", ks_nama, key="konsentrasi_berkas",
                index=ks_nama.index(konsentrasi.BERKAS_CONTOH) if konsentrasi.BERKAS_CONTOH in ks_nama else 0,
            )
            ks_df = ks_tabel[ks_berkas]
            ks_kategori_awal, ks_ukuran_awal, ks_angka_awal = konsentrasi.bawaan(ks_df)
            ks_opsi_kategori = klasemen.kolom_kategori(ks_df)
            ks_opsi_ukuran = [u for u in konsentrasi.UKURAN if u in klasemen.ukuran_tersedia(ks_df)]
            ks_kiri, ks_kanan = st.columns(2)
            ks_kategori = ks_kiri.selectbox("Kolom kategori", ks_opsi_kategori, key="konsentrasi_kategori",
                                            index=ks_opsi_kategori.index(ks_kategori_awal))
            ks_ukuran = ks_kanan.selectbox("Ukuran", ks_opsi_ukuran, key="konsentrasi_ukuran",
                                           index=ks_opsi_ukuran.index(ks_ukuran_awal))
            ks_angka = None
            if ks_ukuran == konsentrasi.TOTAL:
                ks_opsi_angka = klasemen.kolom_angka(ks_df)
                ks_angka = st.selectbox("Kolom angka", ks_opsi_angka, key="konsentrasi_angka",
                                        index=ks_opsi_angka.index(ks_angka_awal) if ks_angka_awal in ks_opsi_angka else 0)
            ks_target = st.radio("Target pangsa kumulatif (%)", konsentrasi.PILIHAN_TARGET, horizontal=True,
                                 key="konsentrasi_target", index=konsentrasi.PILIHAN_TARGET.index(konsentrasi.TARGET))
            try:
                ks_hasil = konsentrasi.hitung(ks_df, ks_kategori, ks_ukuran, ks_angka, ks_target)
            except ValueError as e:
                st.info(f"Konsentrasi tidak bisa dihitung: {e}.")
            else:
                st.caption(konsentrasi.teks_ringkasan(ks_hasil))
                aksesibel.tampilkan_grafik(st, "konsentrasi", konsentrasi.grafik(ks_hasil, template=TEMPLATE),
                                           deskripsi=konsentrasi.deskripsi(ks_hasil), width="stretch",
                                           key="grafik_konsentrasi")
                st.dataframe(pd.DataFrame(konsentrasi.tabel_kunci(ks_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua kategori (.csv)", konsentrasi.csv_konsentrasi(ks_hasil),
                                   "konsentrasi.csv", "text/csv", key="unduh_konsentrasi")
    # APA: klasemen kategori menurut satu ukuran. MENGAPA: "siapa yang paling besar?" adalah pertanyaan pertama pada
    # tabel apa pun, dan jawabannya tidak boleh bergantung pada pengurutan manual di spreadsheet.
    with st.expander(klasemen.JUDUL):
        st.caption(klasemen.PENGANTAR)
        kl_tabel = muat_tabel_klasemen()
        if not kl_tabel:
            st.info(klasemen.TANPA_DATA)
        else:
            kl_nama = list(kl_tabel)
            kl_berkas = st.selectbox(
                "Berkas data", kl_nama, key="klasemen_berkas",
                index=kl_nama.index(klasemen.BERKAS_CONTOH) if klasemen.BERKAS_CONTOH in kl_nama else 0,
            )
            kl_df = kl_tabel[kl_berkas]
            kl_kategori_awal, kl_ukuran_awal, kl_angka_awal = klasemen.bawaan(kl_df)
            kl_opsi_kategori = klasemen.kolom_kategori(kl_df)
            kl_opsi_ukuran = klasemen.ukuran_tersedia(kl_df)
            kl_kiri, kl_kanan = st.columns(2)
            kl_kategori = kl_kiri.selectbox("Kolom kategori", kl_opsi_kategori, key="klasemen_kategori",
                                            index=kl_opsi_kategori.index(kl_kategori_awal))
            kl_ukuran = kl_kanan.selectbox("Ukuran", kl_opsi_ukuran, key="klasemen_ukuran",
                                           index=kl_opsi_ukuran.index(kl_ukuran_awal))
            kl_angka = None
            if kl_ukuran != klasemen.BARIS:
                kl_opsi_angka = klasemen.kolom_angka(kl_df)
                kl_angka = st.selectbox("Kolom angka", kl_opsi_angka, key="klasemen_angka",
                                        index=kl_opsi_angka.index(kl_angka_awal) if kl_angka_awal in kl_opsi_angka else 0)
            kl_kiri, kl_kanan = st.columns(2)
            kl_n = kl_kiri.radio("Tampilkan", klasemen.PILIHAN_N, horizontal=True, key="klasemen_n",
                                 index=klasemen.PILIHAN_N.index(klasemen.N_BAWAAN))
            kl_arah = kl_kanan.radio("Urutan", klasemen.ARAH, horizontal=True, key="klasemen_arah")
            kl_hasil = klasemen.susun(kl_df, kl_kategori, kl_ukuran, kl_angka, kl_n, kl_arah)
            st.caption(klasemen.teks_ringkasan(kl_hasil))
            if kl_hasil.baris:
                aksesibel.tampilkan_grafik(st, "klasemen", klasemen.grafik(kl_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_klasemen")
                st.dataframe(pd.DataFrame(klasemen.tabel_klasemen(kl_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh klasemen (.csv)", klasemen.csv_klasemen(kl_hasil),
                                   klasemen.nama_berkas_csv(kl_berkas, kl_hasil), "text/csv", key="unduh_klasemen")
    # APA: naik turunnya satu ukuran dari periode pertama sampai terakhir. MENGAPA: membandingkan dua periode bisa
    # menyesatkan kalau salah satunya kebetulan ekstrem; di sini kelihatan juga jeda data dan periode yang belum penuh.
    with st.expander(tren_periode.JUDUL):
        st.caption(tren_periode.PENGANTAR)
        tp_tabel = muat_tabel_periode()
        if not tp_tabel:
            st.info(tren_periode.TANPA_DATA)
        else:
            tp_nama = list(tp_tabel)
            tp_berkas = st.selectbox(
                "Berkas data", tp_nama, key="tren_berkas",
                index=tp_nama.index(tren_periode.BERKAS_CONTOH) if tren_periode.BERKAS_CONTOH in tp_nama else 0,
            )
            tp_df = tp_tabel[tp_berkas]
            tp_jenis = dua_periode.kolom_waktu(tp_df)
            tp_ukuran_awal, tp_angka_awal = tren_periode.bawaan(tp_df)
            tp_kiri, tp_kanan = st.columns(2)
            tp_waktu = tp_kiri.selectbox("Kolom waktu", list(tp_jenis), key="tren_waktu")
            tp_opsi_ukuran = tren_periode.ukuran_tersedia(tp_df)
            tp_ukuran = tp_kanan.selectbox("Ukuran", tp_opsi_ukuran, key="tren_ukuran",
                                           index=tp_opsi_ukuran.index(tp_ukuran_awal))
            tp_angka = None
            if tp_ukuran != tren_periode.BARIS:
                tp_opsi_angka = dua_periode.kolom_angka(tp_df)
                tp_angka = st.selectbox("Kolom angka", tp_opsi_angka, key="tren_angka",
                                        index=tp_opsi_angka.index(tp_angka_awal) if tp_angka_awal in tp_opsi_angka else 0)
            tp_kelompok, tp_isi = tren_periode.KELOMPOK_BAWAAN.get(tp_berkas, (tren_periode.SEMUA, None))
            tp_opsi_kelompok = [tren_periode.SEMUA, *klasemen.kolom_kategori(tp_df)]
            tp_kiri, tp_kanan = st.columns(2)
            tp_kelompok = tp_kiri.selectbox("Persempit menurut", tp_opsi_kelompok, key="tren_kelompok",
                                            index=tp_opsi_kelompok.index(tp_kelompok))
            if tp_kelompok != tren_periode.SEMUA:
                tp_opsi_isi = tren_periode.nilai_kelompok(tp_df, tp_kelompok)
                tp_isi = tp_kanan.selectbox("Hanya", tp_opsi_isi, key="tren_isi",
                                            index=tp_opsi_isi.index(tp_isi) if tp_isi in tp_opsi_isi else 0)
                tp_df = tren_periode.pilih_kelompok(tp_df, tp_kelompok, tp_isi)
            tp_satuan_awal = dua_periode.satuan_bawaan(dua_periode.ke_waktu(tp_df[tp_waktu], tp_jenis[tp_waktu]),
                                                       tp_jenis[tp_waktu])
            tp_opsi_satuan = tren_periode.satuan_tersedia(tp_jenis[tp_waktu])
            tp_kiri, tp_kanan = st.columns(2)
            tp_satuan = tp_kiri.radio("Satuan periode", tp_opsi_satuan, horizontal=True, key="tren_satuan",
                                      index=tp_opsi_satuan.index(tp_satuan_awal))
            tp_jendela = tp_kanan.radio("Rata-rata bergerak (periode)", tren_periode.PILIHAN_JENDELA, horizontal=True,
                                        key="tren_jendela", index=tren_periode.PILIHAN_JENDELA.index(tren_periode.JENDELA),
                                        help="1 berarti tanpa rata-rata bergerak")
            try:
                tp_hasil = tren_periode.susun(tp_df, tp_waktu, tp_satuan, tp_ukuran, tp_angka, tp_jendela)
            except ValueError as e:
                st.info(f"Tren tidak bisa dihitung: {e}.")
            else:
                st.caption(tren_periode.teks_ringkasan(tp_hasil))
                aksesibel.tampilkan_grafik(st, "tren_periode", tren_periode.grafik(tp_hasil, template=TEMPLATE),
                                           deskripsi=tren_periode.deskripsi(tp_hasil), width="stretch",
                                           key="grafik_tren_periode")
                st.dataframe(pd.DataFrame(tren_periode.tabel_tren(tp_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua periode (.csv)", tren_periode.csv_tren(tp_hasil),
                                   "tren_per_periode.csv", "text/csv", key="unduh_tren")
    # APA: dua periode dari satu berkas data berdampingan. MENGAPA: pertanyaan "dibanding periode sebelumnya naik
    # atau turun?" bisa dijawab langsung dari data yang ada, tanpa mengunduh dan mengolahnya di spreadsheet.
    with st.expander(dua_periode.JUDUL):
        st.caption(dua_periode.PENGANTAR)
        bp_tabel = muat_tabel_periode()
        if not bp_tabel:
            st.info(dua_periode.TANPA_DATA)
        else:
            bp_nama = list(bp_tabel)
            bp_berkas = st.selectbox(
                "Berkas data", bp_nama, key="periode_berkas",
                index=bp_nama.index(dua_periode.BERKAS_CONTOH) if dua_periode.BERKAS_CONTOH in bp_nama else 0,
            )
            bp_df = bp_tabel[bp_berkas]
            bp_jenis = dua_periode.kolom_waktu(bp_df)
            bp_kolom = st.selectbox("Kolom waktu", list(bp_jenis), key="periode_kolom")
            bp_waktu = dua_periode.ke_waktu(bp_df[bp_kolom], bp_jenis[bp_kolom])
            bp_satuan = st.radio(
                "Satuan periode", dua_periode.SATUAN, horizontal=True, key="periode_satuan",
                index=dua_periode.SATUAN.index(dua_periode.satuan_bawaan(bp_waktu, bp_jenis[bp_kolom])),
            )
            bp_daftar = dua_periode.daftar_periode(bp_waktu, bp_satuan)
            bp_bawaan = dua_periode.periode_bawaan(bp_daftar)
            if bp_bawaan is None:
                st.info(dua_periode.TANPA_DATA)
            else:
                bp_label = [p.label for p in bp_daftar]
                bp_kiri, bp_kanan = st.columns(2)
                bp_a = dua_periode.cari_periode(bp_daftar, bp_kiri.selectbox(
                    "Periode A", bp_label, index=bp_label.index(bp_bawaan[0].label), key="periode_a"))
                bp_b = dua_periode.cari_periode(bp_daftar, bp_kanan.selectbox(
                    "Periode B", bp_label, index=bp_label.index(bp_bawaan[1].label), key="periode_b"))
                bp_baris = dua_periode.bandingkan(bp_df, bp_kolom, bp_a, bp_b)
                st.caption(dua_periode.teks_ringkasan(bp_baris, bp_a.label, bp_b.label))
                st.dataframe(pd.DataFrame(dua_periode.tabel_banding(bp_baris, bp_a.label, bp_b.label)),
                             hide_index=True, width="stretch")
                st.download_button(
                    "⬇️ Unduh perbandingan (.csv)", dua_periode.csv_banding(bp_baris, bp_a.label, bp_b.label),
                    dua_periode.nama_berkas_csv(bp_berkas, bp_a, bp_b), "text/csv", key="unduh_periode",
                )
    # APA: satu kotak pencarian untuk semua berkas data. MENGAPA: pertanyaan "kata ini ada di berkas mana?" tidak perlu
    # membuka berkas satu per satu.
    with st.expander(pencarian.JUDUL):
        st.caption(pencarian.PENGANTAR)
        kata_cari = st.text_input("Kata kunci", placeholder=f"contoh: {pencarian.CONTOH}", key="cari_data")
        if kata_cari.strip():
            tabel_cari = muat_tabel_pencarian()
            hasil_cari = pencarian.cari(tabel_cari, kata_cari)
            (st.success if hasil_cari else st.info)(pencarian.teks_ringkasan(hasil_cari, kata_cari, len(tabel_cari)))
            if hasil_cari:
                st.dataframe(pd.DataFrame(pencarian.tabel_hasil(hasil_cari)), hide_index=True, width="stretch")
                for cocokan in hasil_cari:
                    st.markdown(pencarian.contoh_markdown(cocokan, kata_cari))
                st.download_button("⬇️ Unduh hasil pencarian (.csv)", pencarian.hasil_csv(hasil_cari),
                                   pencarian.nama_berkas_hasil(kata_cari), "text/csv", key="unduh_hasil_cari")
    with st.expander(cuplikan.JUDUL):
        st.caption(cuplikan.PENGANTAR)
        cuplikan_lama = cuplikan.muat_cuplikan()
        if cuplikan_lama is None:
            st.info(cuplikan.TANPA_CUPLIKAN)
        else:
            daftar_perubahan = cuplikan.bandingkan(cuplikan_lama, cuplikan.buat_cuplikan())
            pesan = st.warning if cuplikan.ada_perubahan(daftar_perubahan) else st.success
            pesan(cuplikan.teks_ringkasan(daftar_perubahan, cuplikan_lama.get("dibuat")))
            st.dataframe(pd.DataFrame(cuplikan.tabel_perubahan(daftar_perubahan)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh laporan perubahan (.md)",
                               cuplikan.laporan_markdown(daftar_perubahan, cuplikan_lama.get("dibuat"), sitasi.PROYEK.judul),
                               cuplikan.nama_berkas_laporan(), "text/markdown", key="unduh_perubahan")

    # APA: satu berkas data sebagai halaman HTML A4 yang siap dicetak. MENGAPA: mencetak aplikasinya langsung ikut
    # membawa menu dan tombol, dan tabelnya terpotong di tepi layar.
    with st.expander(halaman_cetak.JUDUL):
        st.caption(halaman_cetak.PENGANTAR)
        tabel_cetak = muat_tabel_cetak(paket_data.tanda_isi())
        if not tabel_cetak:
            st.info(halaman_cetak.TANPA_DATA)
        else:
            hc_nama = list(tabel_cetak)
            hc_berkas = st.selectbox(
                "Berkas data", hc_nama, key="cetak_berkas",
                index=hc_nama.index(halaman_cetak.BERKAS_CONTOH) if halaman_cetak.BERKAS_CONTOH in hc_nama else 0,
            )
            hc_df = tabel_cetak[hc_berkas]
            hc_kolom = st.multiselect("Kolom yang dicetak", list(hc_df.columns), halaman_cetak.kolom_bawaan(hc_df),
                                      key="cetak_kolom")
            hc_baris = st.radio("Baris pertama yang dicetak", halaman_cetak.PILIHAN_BARIS, horizontal=True,
                                index=halaman_cetak.PILIHAN_BARIS.index(halaman_cetak.BARIS_BAWAAN), key="cetak_baris")
            try:
                hc_cetak = halaman_cetak.siapkan(hc_df, hc_kolom, hc_baris)
            except ValueError as e:
                st.info(f"Halaman belum bisa dibuat: {e}.")
            else:
                st.caption(halaman_cetak.teks_ringkasan(hc_df, hc_cetak))
                st.download_button("⬇️ Unduh halaman cetak (.html)",
                                   susun_halaman_cetak(paket_data.tanda_isi(), hc_berkas, tuple(hc_kolom), hc_baris,
                                                       sitasi.hari_ini()),
                                   halaman_cetak.nama_berkas_html(hc_berkas), "text/html", key="unduh_cetak")

    # APA: semua berkas tabel di data/ dalam satu buku kerja Excel, satu lembar per berkas plus lembar Daftar isi.
    # MENGAPA: banyak orang lebih nyaman mengolah angka di spreadsheet daripada membuka belasan CSV satu per satu.
    with st.expander(ekspor_excel.JUDUL):
        st.caption(ekspor_excel.PENGANTAR)
        daftar_excel, buku_excel = muat_ekspor_excel(paket_data.tanda_isi())
        st.caption(ekspor_excel.teks_ringkasan(daftar_excel))
        if daftar_excel:
            st.dataframe(ekspor_excel.tabel_daftar(daftar_excel), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh semua tabel (.xlsx)", buku_excel, ekspor_excel.nama_berkas_excel(),
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="unduh_excel")

    # APA: semua berkas data plus kamus, sumber, sitasi, dan lisensi dalam satu ZIP. MENGAPA: orang yang ingin
    # mengolah ulang angkanya cukup mengunduh sekali, lalu bisa mengecek keasliannya lewat MANIFEST.csv.
    with st.expander(paket_data.JUDUL):
        st.caption(paket_data.PENGANTAR)
        isi_paket, zip_paket = muat_paket_data(paket_data.tanda_isi())
        st.caption(paket_data.teks_ringkasan(isi_paket))
        st.dataframe(pd.DataFrame(paket_data.tabel_isi(isi_paket)), hide_index=True, width="stretch")
        if isi_paket:
            st.download_button("⬇️ Unduh paket data (.zip)", zip_paket, paket_data.nama_berkas_zip(), "application/zip",
                               key="unduh_paket_data")

    # APA: glosarium yang bisa dicari. MENGAPA: banyak singkatan teknis; pembaca baru bisa langsung mencari artinya.
    with st.expander(sitasi.JUDUL):
        st.markdown(sitasi.PENGANTAR)
        gaya_sitasi = st.radio("Gaya kutipan", sitasi.GAYA, horizontal=True, key="gaya_sitasi")
        tanggal_akses = sitasi.hari_ini()
        st.code(sitasi.sitasi_proyek(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.markdown("**Sumber data asli**")
        st.dataframe(pd.DataFrame(sitasi.tabel_sumber()), hide_index=True, width="stretch",
                     column_config={"Tautan": st.column_config.LinkColumn("Tautan")})
        st.code(sitasi.sitasi_sumber(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.download_button("⬇️ Unduh semua kutipan (.bib)", sitasi.berkas_bib(tanggal_akses),
                           sitasi.nama_berkas_bib(), "application/x-bibtex", key="unduh_bib")
    with st.expander("💡 Semua tips"):
        st.caption("Tips yang sama tampil bergiliran di atas setiap tab, satu per hari.")
        st.markdown(panduan.tips_markdown(LABEL_TAB))
    with st.expander("📖 Glosarium istilah"):
        kueri_istilah = st.text_input("Cari istilah", placeholder="contoh: derajat", key="cari_istilah")
        hasil_istilah = glosarium.cari_istilah(kueri_istilah)
        if not hasil_istilah:
            st.caption("Istilah tidak ditemukan. Coba kata lain.")
        for istilah, arti in hasil_istilah:
            st.markdown(f"**{istilah}**: {arti}")
        st.download_button("⬇️ Unduh glosarium (.md)", glosarium.glosarium_markdown(), "glosarium.md", "text/markdown",
                           key="unduh_glosarium")

    st.markdown("#### Alur data")
    st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#151a24", color="#2b3a55", fontcolor="#e6edf3", fontname="Helvetica", fontsize=11];
  edge [color="#5b6b82", fontcolor="#9ca3af", fontname="Helvetica", fontsize=10];
  A [label="OpenSanctions\\nentities.ftm.json\\n3,9 juta entitas · 2,5 GB"];
  B [label="scripts/bangun_data.py\\nlintasan 1: benih + relasi\\nlintasan 2: simpul"];
  C [label="data/\\nsimpul.csv.gz · relasi.csv.gz\\ndataset.csv · META.json", fillcolor="#1f2937"];
  D [label="src/muat_data.py\\npandas + kamus label"];
  E [label="src/graf.py\\nnetworkx: ego, perluas,\\njalur, rantai, statistik"];
  F [label="app.py\\nStreamlit + Cytoscape\\n(st-link-analysis) + Plotly", fillcolor="#3b2f0b", color="#fbbf24"];
  G [label="Open Waters AIS\\nposisi terakhir per MMSI"];
  H [label="src/ais_browser.py\\nbrowser menanyakan\\nMMSI tersanksi"];
  A -> B -> C -> D -> E -> F;
  G -> H -> F;
}
""", width="stretch")
    st.markdown("""
| Modul | Yang dilakukan |
|---|---|
| `scripts/bangun_data.py` | Unduh koleksi *default* OpenSanctions, pilih benih bertopik sanksi, saring relasi, tulis CSV ringkas |
| `src/muat_data.py` | Baca CSV dengan tipe yang benar; kamus tipe entitas, jenis relasi, nama negara, bendera kemudahan |
| `src/graf.py` | Bangun `MultiDiGraph`, pencarian, ego-graf dengan prioritas, perluasan, jalur terpendek, rantai pemilik kapal, paparan, statistik |
| `src/ais.py` | Permintaan ke Open Waters AIS dan pencocokan MMSI |
| `app.py` | Sidebar, enam tab, komponen Cytoscape, grafik Plotly, learning mode |
| `tests/` | Pengujian pytest atas graf buatan kecil dan atas snapshot asli |

#### Model data: FollowTheMoney
OpenSanctions memakai skema **FollowTheMoney (FtM)**. Setiap baris adalah satu entitas dengan `schema` dan `properties`.
Yang membuat analisis keterkaitan mungkin: **relasi juga entitas**. Sebuah `Ownership` punya properti `owner` dan `asset`
yang masing-masing berisi id entitas lain; `Directorship` punya `director` dan `organization`; `Family` punya `person`
dan `relative`. Skrip pembangun mengubah setiap entitas relasi menjadi satu sisi berarah `sumber -> tujuan`.

```json
{"id": "NK-...", "schema": "Ownership", "properties": {"owner": ["NK-orang"], "asset": ["NK-perusahaan"], "percentage": ["51"]}}
```

#### Mengapa Cytoscape, bukan Plotly?
Plotly bisa menggambar graf statis, tetapi tidak mengembalikan "simpul mana yang diklik" dan tidak punya tata letak
gaya (force-directed) yang dihitung di browser. Cytoscape.js dibuat untuk graf: tata letak fcose, seleksi, klik dua
kali, dan hapus simpul semuanya berjalan di sisi klien, dan `st-link-analysis` meneruskan peristiwanya ke Python.
""")
    belajar("mengulang proyek ini sendiri", """
Urutan yang disarankan kalau kamu ingin membangun ulang dari nol:

1. Unduh satu dataset kecil dulu, misalnya `us_ofac_sdn/entities.ftm.json` (±50 MB), dan hitung jumlah entitas per `schema`.
2. Ubah entitas `Ownership`/`Directorship` menjadi sisi, masukkan ke `networkx`, cetak 10 simpul berderajat tertinggi.
3. Tampilkan ego-graf satu nama dengan `st_link_analysis`; tambahkan klik simpul -> `st.session_state`.
4. Baru kemudian: pemangkasan hub, jalur terpendek, tab kapal, dan AIS.

Latihan bertingkat ada di `docs/LATIHAN.md`; penjelasan konsep di `docs/BELAJAR.md`.
""")

st.caption(DISCLAIMER)

# APA: pusat jaringan dan pengaturan graf ditulis ke URL di akhir setiap putaran. MENGAPA: alamat halaman bisa
# disalin untuk membagikan jaringan yang sedang dibuka; nilai bawaan tidak ditulis supaya tautan tetap pendek.
nilai_url = {"entitas": ss.pusat, "kedalaman": ss.radius, "maks": ss.maks_simpul, "tata_letak": TATA_LETAK[tata_letak]}
bawaan_url = {"entitas": None, "kedalaman": 1, "maks": 80, "tata_letak": "fcose"}
tautan.terapkan(st.query_params, tautan.buat_params(nilai_url, bawaan_url), list(bawaan_url))
st.sidebar.caption("🔗 Jaringan yang sedang dibuka tersimpan di alamat halaman. Salin URL untuk membagikannya.")
