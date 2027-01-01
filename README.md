# 🕸️ Gotham Lite

[![tests](https://github.com/Avalon2222/gotham-lite/actions/workflows/tests.yml/badge.svg)](https://github.com/Avalon2222/gotham-lite/actions/workflows/tests.yml) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://gotham-lite.streamlit.app)

> Versi mini perangkat analisis keterkaitan (*link analysis*) ala intelijen, dibangun dari data sanksi publik:
> **siapa memiliki apa, siapa keluarga siapa, kapal mana milik siapa**, dalam satu graf interaktif yang bisa diklik,
> diperluas, dan ditelusuri jalurnya. Data dari OpenSanctions (84.735 entitas, 96.661 relasi), digambar dengan
> Cytoscape.js di dalam Streamlit, dianalisis dengan networkx.

## 🇬🇧 In English

**Everyone is connected to someone.** Gotham Lite is a small, open link-analysis workbench in the spirit of the tools
intelligence analysts use: people, companies, vessels and aircraft from public sanctions data, wired into one graph you
can search, click, expand and path-find through.

- **Explore** a network around any name: click a node for details, double-click to pull in its hidden neighbours, delete to prune.
- **Connect** two entities and read the shortest paths between them as plain sentences (*A owns B · B directs C*).
- **Track the shadow fleet**: 2,000+ sanctioned vessels by flag, type, age and listing authority, with ownership chains and a live AIS match.
- **Measure the network**: hubs, connected components, degree distribution, and non-listed entities with the most sanctioned neighbours.

Built with Python, pandas, networkx, Plotly, Streamlit and the `st-link-analysis` Cytoscape component. Data: the
OpenSanctions *default* collection (3.9 M entities, 2.5 GB) pruned to the connected part around sanctioned entities by a
two-pass streaming script; refreshed monthly by GitHub Actions. Engineering: pure logic in `src/` with 34 pytest tests,
UI in `app.py`. *The rest of this README is in Indonesian.*

**🚀 Coba langsung di browser:** [gotham-lite.streamlit.app](https://gotham-lite.streamlit.app)

![Explorer](docs/screenshots/01_explorer.png)

> ℹ️ **Disclaimer.** Seluruh entitas dan relasi berasal dari **OpenSanctions**, agregator terbuka atas daftar sanksi dan
> daftar pengawasan resmi (OFAC AS, Uni Eropa, OFSI Inggris, DK PBB, NSDC Ukraina, SECO Swiss, dan lain-lain) beserta
> pengayaan dari register perusahaan publik dan Wikidata. Keberadaan sebuah nama di graf ini **bukan** bukti pelanggaran;
> entitas yang tidak tersanksi tampil semata karena punya relasi tercatat dengan entitas tersanksi. Proyek ini edukatif dan
> portofolio pribadi, bukan alat kepatuhan, dan tidak berafiliasi dengan instansi mana pun.

## Latar belakang

Perangkat seperti Palantir Gotham atau i2 Analyst's Notebook terkenal karena satu kemampuan: mengambil ribuan catatan
yang berserakan dan menampilkannya sebagai **graf** yang bisa dijelajahi. Analis mengklik satu nama, melihat siapa saja
yang terhubung, memperluas simpul yang mencurigakan, dan bertanya "lewat siapa A sampai ke B?". Perangkatnya mahal dan
tertutup, tetapi idenya tidak rumit: entitas sebagai simpul, relasi sebagai sisi, dan beberapa algoritma graf dasar.

Datanya pun tersedia terbuka. **OpenSanctions** menggabungkan ratusan daftar sanksi resmi ke dalam satu format
(FollowTheMoney), dan yang membuatnya istimewa: **relasi ikut dicatat**. Siapa pemilik tanker yang disanksi, siapa
direktur perusahaan cangkangnya, siapa istri dan anak oligarkinya. Proyek ini menyatukan keduanya: graf dari data
OpenSanctions, kanvas Cytoscape untuk mengkliknya, dan networkx untuk menjawab pertanyaan keterhubungan. Sekaligus
latihan nyata tentang pemrosesan data besar secara streaming, pemangkasan hub, BFS, jalur terpendek, dan komponen
Streamlit berbasis JavaScript.

## 🚀 Mulai dari sini

**Siapa terhubung dengan siapa di jaringan entitas yang terkena sanksi?** Buka aplikasinya, lalu coba tiga langkah ini:

1. **🕸️ Explorer**: Mulai dari satu entitas, lalu klik dua kali simpulnya untuk memunculkan tetangganya.
2. **🔗 Connections**: Pilih dua entitas untuk melihat jalur terpendek yang menghubungkan keduanya.
3. **🚢 Shadow fleet**: Saring kapal armada bayangan menurut bendera dan jenis, lalu buka satu kapal di Explorer.

Langkah yang sama juga tampil di aplikasi, di expander **🚀 Mulai dari sini** di atas deretan tab.

## Fitur

| Tab | Isi |
|---|---|
| 🕸️ Explorer | Cari nama/alias/IMO/MMSI atau pilih kasus siap pakai (armada bayangan Iran, kapal Chong Chon Gang, jaringan Prigozhin, Al-Jamal, Rotenberg, Usmanov). Graf Cytoscape dengan warna per tipe (orang, perusahaan, organisasi, kapal, pesawat) dan terang/redup untuk tersanksi/tidak. Klik simpul = panel detail (alias, negara, program sanksi, sumber, IMO/MMSI, tautan OpenSanctions); klik dua kali = perluas tetangga; Delete = sembunyikan; angka `(+n)` = tetangga yang belum tampil |
| 🔗 Connections | Dua entitas → sampai tiga jalur terpendek (panjang maksimum bisa diatur), digambar sebagai graf dan dibacakan sebagai kalimat per langkah; pasangan contoh: Putin ↔ Sechin, Prigozhin ↔ Kim Jong-un, Al-Jamal ↔ Khamenei |
| 🚢 Shadow fleet | 2.041 kapal tersanksi: bendera, jenis, otoritas pendaftar, tahun pembuatan, porsi tanker dan bendera kemudahan, umur median; tabel dengan filter dan pencarian; rantai kepemilikan sebuah kapal sampai empat lapis; **Live AIS**: pilih kelompok kapal (Rusia, Iran, Korea Utara, tanker, bendera kemudahan, ...), tanyakan posisi terakhir sampai 200 MMSI ke Open Waters AIS, dan tampilkan yang masih memancar di peta |
| 📊 Network stats | Entitas per tipe dan status, jenis relasi, distribusi derajat, komponen terhubung terbesar, hub per tipe, "tidak dalam daftar tetapi dekat" (entitas tak tersanksi dengan tetangga tersanksi terbanyak), negara dan program sanksi |
| 📋 Data & Sources | Sumber, cara pemangkasan, keterbatasan, tabel dataset sumber dengan tautan, tombol download simpul/relasi/kapal |
| 🧭 How it works | Diagram alur data, peran setiap modul, penjelasan skema FollowTheMoney dan alasan memakai Cytoscape |
| 🎓 Learning mode | Toggle di sidebar: setiap tab menampilkan expander berisi penjelasan konsep (BFS, jalur terpendek, komponen, paparan) dan potongan kode |

![Connections](docs/screenshots/03_connections.png)
![Shadow fleet](docs/screenshots/04_shadow_fleet.png)

**💡 Tips per tab.** Setiap tab menampilkan satu tips singkat tentang apa yang bisa dicoba di sana, bergiliran setiap hari (WIB) sehingga pengunjung yang kembali tetap menemukan hal baru. Semua tips terkumpul di expander **💡 Semua tips** di tab **🧭 How it works**, dan tipsnya bisa disembunyikan lewat toggle **💡 Tips per tab** di sidebar. Daftarnya ada di `src/panduan.py` dan diperiksa otomatis oleh tes (setiap tab punya tips, tidak ada yang terlalu panjang atau ganda).

## Temuan menarik dari snapshot ini

- **Graf sanksi sangat terfragmentasi**: 9.769 komponen terhubung, tetapi satu komponen raksasa berisi 22.577 entitas
  (27%) yang menyatukan Rusia, Iran, dan Korea Utara lewat perusahaan perantara. Prigozhin dan Kim Jong-un berjarak lima relasi.
- **Armada bayangan terlihat di angka**: dari 2.041 kapal tersanksi, 48% berbendera kemudahan, umur median 21 tahun,
  dan jenis terbanyak tanker minyak. Bendera terbanyak: Rusia, Panama, Iran, Tiongkok, Kamerun.
- **"Tidak dalam daftar tetapi dekat"** didominasi pihak netral yang menyentuh banyak nama: partai politik Turki, badan
  klasifikasi kapal (Bureau Veritas, Lloyd's Register), dan asosiasi asuransi P&I. Pola ini mengingatkan bahwa jumlah
  tetangga tersanksi bukan ukuran kesalahan.
- Simpul orang paling terhubung bukan nama terkenal, melainkan direktur nominee Rusia yang mengurus puluhan perusahaan
  sekaligus, pola klasik perusahaan cangkang.

## Cara menjalankan

```bash
git clone https://github.com/Avalon2222/gotham-lite.git
cd gotham-lite
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Aplikasi membaca snapshot di `data/` (±10 MB) sehingga berjalan tanpa internet; memuat graf
pertama kali memerlukan ±3 detik. Jalankan pengujian dengan `python -m pytest tests/ -v` (34 tes, tanpa internet).

**Live AIS.** Tidak perlu kunci: browser menanyakan posisi terakhir kapal ke [Open Waters AIS](https://openwaters.io/ais/),
yang gratis untuk penggunaan non-komersial.

**Memperbarui data.** `python scripts/bangun_data.py` mengunduh koleksi *default* OpenSanctions (±2,5 GB) dan membangun
ulang `data/` dalam ±3 menit. GitHub Actions menjalankannya otomatis setiap tanggal 1.

## Cara kerja (ringkas)

```mermaid
flowchart LR
    A[OpenSanctions<br/>entities.ftm.json<br/>3,9 juta entitas · 2,5 GB] --> B[scripts/bangun_data.py<br/>lintasan 1: benih + relasi<br/>lintasan 2: simpul]
    B --> C[(data/<br/>simpul · relasi · dataset · META)]
    C --> D[src/muat_data.py<br/>pandas + kamus label]
    D --> E[src/graf.py<br/>networkx: ego, perluas,<br/>jalur, rantai, statistik]
    E --> F[app.py<br/>Streamlit + Cytoscape + Plotly]
    G[Open Waters AIS<br/>posisi terakhir per MMSI] --> H[src/ais_browser.py<br/>browser menanyakan MMSI tersanksi] --> F
```

| Modul | Yang dilakukan |
|---|---|
| `scripts/bangun_data.py` | Membaca 2,5 GB JSON Lines secara streaming dalam dua lintasan: (1) kumpulkan id entitas bertopik sanksi dan semua relasi, (2) tulis simpul yang dibutuhkan. Relasi dari register perusahaan hanya disimpan bila menyentuh orang/kapal tersanksi, maksimum 60 tetangga luar per benih |
| `src/muat_data.py` | Baca CSV dengan tipe yang benar; kamus tipe entitas, jenis relasi, nama negara, bendera kemudahan |
| `src/graf.py` | `MultiDiGraph` networkx; pencarian berperingkat; ego-graf BFS dengan prioritas; perluasan; elemen Cytoscape; jalur terpendek (Yen); rantai pemilik kapal (DFS); paparan; statistik jaringan |
| `src/ais.py` | Alamat permintaan Open Waters AIS, pengurai posisi, pencocokan MMSI |
| `src/ais_browser.py` | Jembatan ke komponen `src/ambil_ais/`: browser pengunjung yang mengambil data |
| `app.py` | Sidebar, enam tab, komponen `st-link-analysis` dengan callback klik/expand/remove, grafik Plotly, learning mode |
| `tests/` | 34 tes pytest: graf buatan kecil untuk setiap fungsi, pengujian skrip pembangun end-to-end, dan konsistensi snapshot asli |

Penjelasan konsep (FollowTheMoney, BFS, jalur terpendek, komponen terhubung, hub, paparan, AIS) ada di
[docs/BELAJAR.md](docs/BELAJAR.md); latihan bertingkat di [docs/LATIHAN.md](docs/LATIHAN.md); rincian sumber di
[data/SUMBER_DATA.md](data/SUMBER_DATA.md).

## Struktur repo

```
gotham-lite/
├── app.py                     # UI Streamlit
├── src/
│   ├── muat_data.py           # pemuatan data + kamus label
│   ├── graf.py                # inti analisis keterkaitan (networkx)
│   └── ais.py                 # posisi terakhir dari Open Waters AIS
├── scripts/bangun_data.py     # pembangun snapshot dari OpenSanctions
├── data/                      # simpul.csv.gz, relasi.csv.gz, kapal_tersanksi.csv, dataset.csv, META.json
├── tests/                     # pytest
├── docs/                      # BELAJAR.md, LATIHAN.md, screenshots/
└── .github/workflows/         # tests.yml, perbarui-data.yml (bulanan)
```

## Keterbatasan

- Nama di graf bukan bukti pelanggaran; data OpenSanctions menggabungkan banyak sumber dengan kualitas berbeda.
- Entitas tersanksi tanpa relasi tercatat (mayoritas daftar) sengaja tidak dimuat; graf ini tentang keterkaitan, bukan
  penyaringan nama.
- Pemangkasan 60 tetangga per benih membuat hub besar tampak lebih kecil dari aslinya.
- `UnknownLink` berarti sumber menyebut keterkaitan tanpa jenis yang jelas.
- Cakupan penerima sukarelawan tidak merata; kapal yang mematikan AIS tidak akan terdengar.

## Rencana berikutnya

- Skor risiko berbasis PageRank berpersonalisasi dari simpul tersanksi.
- Deteksi komunitas (Louvain) untuk mewarnai gugus di dalam komponen raksasa.
- Linimasa: kapan setiap relasi dan sanksi mulai tercatat.
- Ekspor subgraf ke GraphML/Gephi.

## 📒 Kamus data

Setiap kolom di berkas CSV dan JSON folder `data/` dirangkum otomatis: jenis (angka bulat, angka desimal, tanggal,
boolean, kategori, atau teks), jumlah baris terisi, nilai unik, nilai terkecil dan terbesar, serta beberapa contoh.
Bagian **📒 Kamus data** di tab penjelasan menampilkannya per berkas dan bisa diunduh sebagai Markdown; salinan
yang sudah dibuat tersimpan di [`docs/KAMUS_DATA.md`](docs/KAMUS_DATA.md). Jenisnya ditebak dari isinya, jadi
kolom berisi `ya/tidak` tercatat sebagai boolean dan kolom tanggal berformat ISO 8601 tercatat sebagai tanggal.

Setelah data berubah, perbarui kamusnya:

```bash
python -m src.kamus_data          # tulis ulang docs/KAMUS_DATA.md
python -m src.kamus_data --cek    # pastikan berkas dan kolomnya masih sama (keluar 1 kalau beda)
```

## 📐 Sebaran & pencilan

Di tab penjelasan ada ekspander **📐 Sebaran & pencilan**. Pilih satu berkas data dan satu kolom angka; ringkasannya
memakai minimum, kuartil 1, median, kuartil 3, dan maksimum, yang tidak mudah tergeser satu nilai ekstrem seperti
rata-rata. Baris yang nilainya di bawah `Q1 - k × IQR` atau di atas `Q3 + k × IQR` (aturan Tukey, `k` = 1,5 untuk
pencilan umum atau 3 untuk pencilan ekstrem) ditandai sebagai pencilan, diurutkan dari yang paling jauh dari median,
dan bisa diunduh sebagai CSV untuk dicek satu per satu. Histogramnya menandai median dan kedua pagar.

Dari terminal:

```bash
python -m src.sebaran                                   # berkas dan kolom contoh
python -m src.sebaran data/kapal_tersanksi.csv jumlah_relasi   # kolom lain di berkas mana pun
python -m src.sebaran data/kapal_tersanksi.csv jumlah_relasi --pengali 3
```

Semua logikanya murni di `src/sebaran.py` dan diuji di `tests/test_sebaran.py`. Kuartil dihitung dengan interpolasi
linear seperti bawaan pandas, nilai yang tepat di pagar tidak dihitung sebagai pencilan, dan sel yang kosong atau bukan
angka tidak ikut dihitung tetapi jumlahnya selalu disebut di ringkasan. Pencilan bukan berarti salah: bisa salah ketik,
kejadian luar biasa, atau memang begitu datanya.

## 🧮 Tabel silang

Di tab penjelasan ada ekspander **🧮 Tabel silang**. Pilih satu berkas data lalu dua kolom kategori, satu untuk baris
dan satu untuk kolom; tiap sel berisi jumlah baris, total, atau rata-rata satu kolom angka untuk pasangan kategori itu.
Kolom tanggal ikut ditawarkan sebagai sumbu tahun. Paling banyak 6, 12, atau 25 kategori per sumbu yang dipertahankan;
sisanya dilipat menjadi satu baris atau kolom "lainnya" supaya jumlah di tepi tabel tetap utuh. Angkanya bisa dibaca
sebagai persen dari total, per baris, atau per kolom, digambar sebagai peta panas, dan diunduh sebagai CSV.

Dari terminal:

```bash
python -m src.tabel_silang                      # berkas contoh dengan pasangan kolom contoh
python -m src.tabel_silang data/kapal_tersanksi.csv bendera jenis_kapal  # jumlah baris per pasangan kategori
python -m src.tabel_silang data/kapal_tersanksi.csv bendera jenis_kapal total jumlah_relasi
python -m src.tabel_silang data/kapal_tersanksi.csv bendera jenis_kapal --persen baris
```

Semua logikanya murni di `src/tabel_silang.py` dan diuji di `tests/test_tabel_silang.py`. Sumbu kategori memakai
aturan yang sama dengan 🏆 Klasemen, ditambah kolom angka bulat dengan sedikit nilai berbeda (tahun, kuartal). Sumbu
angka diurutkan menaik dan yang dilipat adalah nilai-nilai paling awal; sumbu lain diurutkan dari jumlah terbesar.
Baris yang salah satu kategorinya kosong tidak dihitung, tetapi jumlahnya selalu disebut di ringkasan.

## 🎛️ Saring tabel per kolom

Di tab penjelasan ada ekspander **🎛️ Saring tabel per kolom**. Pilih satu berkas data lalu kolom yang ingin disaring:
kolom angka disaring dengan penggeser rentang, kolom kategori dengan daftar nilai, dan kolom teks dengan potongan kata.
Semua syarat berlaku sekaligus, jumlah baris yang lolos selalu dilaporkan (juga kalau nol), dan hasilnya bisa diunduh
sebagai CSV lengkap walau layar hanya menampilkan 200 baris pertama.

Dari terminal, syarat ditulis sebagai teks pendek: `kolom=a..b` (rentang angka), `kolom=a|b` (salah satu nilai), dan
`kolom~kata` (mengandung potongan teks):

```bash
python -m src.penyaring                           # berkas contoh dengan syarat contoh
python -m src.penyaring data/kapal_tersanksi.csv  # tanpa syarat: jenis dan isi tiap kolom
python -m src.penyaring data/kapal_tersanksi.csv "bendera~pa" "jumlah_relasi=2..14"
```

Semua logikanya murni di `src/penyaring.py` dan diuji di `tests/test_penyaring.py`. Jenis kolom dikenali dari isinya
(angka kalau 80 % selnya terbaca sebagai angka, kategori kalau nilai berbedanya 30 atau kurang, selebihnya teks), sel
kosong tidak pernah lolos syarat, dan pencocokan teks tidak peka huruf besar maupun aksen, sama seperti pencarian
global.

## ⚖️ Konsentrasi

Di tab penjelasan ada ekspander **⚖️ Konsentrasi**. Klasemen menunjukkan siapa yang terbesar, bagian ini menjawab
seberapa besar kendalinya: berapa bendera yang cukup untuk mencapai 80 % dari total (targetnya bisa diganti 50 atau 90 %),
lengkap dengan diagram Pareto dan unduh CSV. Sebarannya dirangkum dengan indeks Herfindahl-Hirschman (HHI), yaitu jumlah
kuadrat pangsa, dari mendekati 0 (tersebar) sampai 10.000 (semuanya milik satu kategori).

Dari terminal:

```bash
python -m src.konsentrasi                                # berkas dan ukuran bawaan
python -m src.konsentrasi data/kapal_tersanksi.csv bendera   # menurut jumlah baris
python -m src.konsentrasi data/kapal_tersanksi.csv --target 50
```

Semua logikanya murni di `src/konsentrasi.py` dan diuji di `tests/test_konsentrasi.py`. Sebutan "tersebar" (di bawah
1.000), "cukup terpusat", dan "terpusat" (1.800 ke atas) mengikuti patokan pedoman merger Amerika Serikat edisi 2023,
jadi untuk data selain pasar anggap sebagai gambaran kasar. Angkanya hanya menggambarkan isi berkas data di repo ini:
kategori yang tidak tercatat tentu tidak ikut terhitung.

## 🏆 Klasemen

Di tab penjelasan ada ekspander **🏆 Klasemen**. Pilih satu berkas data, kolom kategorinya (misalnya negara atau
provinsi), dan ukurannya: total, rata-rata, atau maksimum satu kolom angka, atau sekadar jumlah baris. Kategori lalu
diurutkan dari yang terbesar (atau terkecil) dalam grafik batang dan tabel, lengkap dengan pangsanya terhadap total;
kategori di luar daftar dilipat menjadi satu baris supaya totalnya tetap utuh.
Bawaannya `bendera` menurut total `jumlah_relasi` pada `kapal_tersanksi.csv`, sepuluh teratas.
Tabelnya bisa diunduh sebagai CSV dengan angka mentah (bukan teks berformat).

Dari terminal:

```bash
python -m src.klasemen                       # berkas contoh, kategori dan ukuran bawaan, 10 teratas
python -m src.klasemen data/kapal_tersanksi.csv bendera "jumlah baris" - 5 terbawah
```

Semua logikanya murni di `src/klasemen.py` dan diuji di `tests/test_klasemen.py`. Kolom kategori dikenali dari isinya
(teks dengan 2–500 nilai berbeda; tautan, pengenal, dan keterangan panjang dilewati), peringkat memakai aturan
kompetisi (nilai sama berbagi posisi dan posisi berikutnya dilompati), dan baris tanpa kategori dihitung lalu
dilaporkan, bukan dibuang diam-diam.

## 📈 Tren per periode

Di tab penjelasan ada ekspander **📈 Tren per periode**. Membandingkan dua periode bisa menyesatkan kalau salah satunya
kebetulan ekstrem, jadi bagian ini menampilkan seluruh perjalanannya: total, rata-rata, atau jumlah baris untuk setiap
tahun, bulan, minggu, hari, atau jam, lengkap dengan rata-rata bergerak dan unduh CSV. Datanya bisa dipersempit ke satu
kelompok saja. Bawaannya total `jumlah_relasi` per tahun pada `kapal_tersanksi.csv`.

Dari terminal:

```bash
python -m src.tren_periode                     # berkas dan ukuran bawaan
python -m src.tren_periode data/kapal_tersanksi.csv tahun_dibangun --ukuran "jumlah baris" --jendela 5
python -m src.tren_periode data/kapal_tersanksi.csv --hanya "bendera=ru"
```

Semua logikanya murni di `src/tren_periode.py` dan diuji di `tests/test_tren_periode.py`. Periode tanpa baris tetap
ditampilkan: nilainya 0 untuk total dan jumlah baris, kosong untuk rata-rata. Kalau data periode terakhir belum sampai
ujung periodenya, periode itu digambar pucat dan tidak ikut dibandingkan, supaya tahun yang baru berjalan tidak terbaca
sebagai penurunan. Untuk kolom yang hanya berisi tahun, penuh tidaknya tahun terakhir tidak bisa diketahui dari datanya.

## 📆 Bandingkan dua periode

Di tab penjelasan ada ekspander **📆 Bandingkan dua periode**. Pilih satu berkas data, kolom waktunya, dan satuan
periode (tahun, bulan, minggu, hari, atau jam), lalu dua periode ditampilkan berdampingan: jumlah baris serta total
dan rata-rata tiap kolom angka, dengan selisih dan persentase perubahannya. Bawaannya dua periode terakhir yang ada
datanya, misalnya `2026` dan `2027` pada `kapal_tersanksi.csv`. Tabelnya bisa diunduh sebagai CSV dengan angka
mentah (bukan teks berformat) supaya mudah diolah lagi.

Dari terminal:

```bash
python -m src.dua_periode                      # berkas contoh, dua periode terakhir
python -m src.dua_periode data/kapal_tersanksi.csv tahun_dibangun tahun 2026 2027
```

Semua logikanya murni di `src/dua_periode.py` dan diuji di `tests/test_dua_periode.py`. Kolom waktu dikenali dari
isinya (tanggal ISO, tahun, atau stempel waktu Unix), kolom pengenal seperti id, kode, IMO, dan MMSI serta koordinat
sengaja tidak dijumlahkan, dan periode yang kosong tidak ditawarkan supaya perbandingannya selalu punya isi.

## 🔍 Cari di semua data

Pertanyaan yang paling sering muncul saat membuka folder `data/` adalah "kata ini ada di berkas mana?". Bagian
**🔍 Cari di semua data** di tab penjelasan menjawabnya dengan satu kotak: ketik kata atau angka (minimal 2
karakter), lalu semua berkas CSV dan JSON di `data/` diperiksa sekaligus tanpa peka huruf besar maupun aksen.
Hasilnya berupa tabel berkas yang cocok (jumlah baris cocok, total baris, kolom tempat kata itu muncul) dan
beberapa contoh baris dengan kata kuncinya ditebalkan. Hasil lengkapnya bisa diunduh sebagai CSV.

Logikanya ada di `src/pencarian.py` dan bisa dipakai langsung dari Python:

```python
from src import pencarian

for cocokan in pencarian.cari_di_data("Indonesia"):
    print(cocokan.berkas, cocokan.baris_cocok, cocokan.nama_kolom)
```

## 🔄 Apa yang berubah sejak cuplikan terakhir

Berkas di `data/` bisa berubah tanpa terasa, apalagi yang diperbarui otomatis. `data/cuplikan_data.json`
menyimpan cuplikan setiap berkas data pada satu titik waktu: jumlah baris, daftar kolom, ukuran, dan sidik
SHA-256 isinya. Bagian **🔄 Apa yang berubah sejak cuplikan terakhir** di tab penjelasan membandingkan data
yang sedang dipakai aplikasi dengan cuplikan itu, lalu menandai berkas yang baru, hilang, bertambah atau
berkurang baris, dan kolom yang berubah.

Setelah data baru diperiksa, perbarui cuplikannya:

```bash
python -m src.cuplikan          # tulis cuplikan baru
python -m src.cuplikan --cek    # hanya tampilkan perbedaan (keluar 1 kalau ada yang berubah)
```

## 🖨️ Halaman cetak

Mencetak aplikasinya langsung dari peramban ikut membawa menu dan tombol. Bagian **🖨️ Halaman cetak** menyusun satu
berkas data menjadi halaman A4 yang bersih: ringkasan setiap kolom, tabel dengan judul kolom yang berulang di setiap
lembar, dan sumber datanya. Kolom dan jumlah barisnya bisa dipilih, dan kertasnya otomatis mendatar untuk tabel lebar.
Unduh berkas `.html`-nya, buka di peramban, lalu cetak atau simpan sebagai PDF.

Dari terminal:

```bash
python -m src.halaman_cetak data/kapal_tersanksi.csv
python -m src.halaman_cetak data/kapal_tersanksi.csv --kolom "nama,bendera,jenis_kapal" --baris 50 --keluar cetak.html
```

Kalau hanya sebagian baris atau kolom yang dicetak, halamannya menyebutkan berapa dari keseluruhannya. Logikanya ada di
`src/halaman_cetak.py` dan diuji di `tests/test_halaman_cetak.py`.

## 📗 Ekspor ke Excel

Lebih nyaman mengolah angka di spreadsheet? Bagian **📗 Ekspor ke Excel** di aplikasi menyediakan satu buku kerja
`.xlsx` berisi semua berkas tabel di `data/`: lembar **Daftar isi** di depan (nama lembar, berkas asal, jumlah baris
dan kolom, lengkap dengan tautan ke tiap lembar), lalu satu lembar per berkas dengan baris judul yang dibekukan dan
lebar kolom yang disesuaikan. Isi JSON bersarang ditulis sebagai teks, dan tabel yang melebihi batas baris Excel
dipotong dengan catatan di daftar isi. Isi yang sama selalu menghasilkan berkas yang sama persis.

Buku kerja yang sama bisa dibuat dan diperiksa dari terminal:

```bash
python -m src.ekspor_excel                       # tulis gotham-lite-semua-tabel.xlsx
python -m src.ekspor_excel --cek gotham-lite-semua-tabel.xlsx   # cocokkan isi lembar dengan data/ saat ini
```

## 📦 Paket data lengkap

Ingin mengolah ulang angkanya sendiri? Bagian **📦 Paket data lengkap** di aplikasi menyediakan satu ZIP berisi
semua berkas di `data/`, ditambah `docs/KAMUS_DATA.md`, `data/SUMBER_DATA.md`, `CITATION.cff`, dan `LICENSE`.
Di dalamnya ada `BACA_DULU.txt` dan `MANIFEST.csv` yang mencatat jumlah baris, ukuran, dan sidik SHA-256 setiap
berkas. Isi yang sama selalu menghasilkan ZIP yang sama persis, jadi dua unduhan mudah dibandingkan.

Paket yang sama bisa dibuat dan diperiksa dari terminal:

```bash
python -m src.paket_data                     # tulis gotham-lite-paket-data.zip
python -m src.paket_data --cek gotham-lite-paket-data.zip   # cocokkan isi ZIP dengan MANIFEST.csv
```

## 📚 Cara mengutip

Kalau angka, grafik, atau kode dari proyek ini kamu pakai di tulisan, presentasi, atau laporan, kutip seperti ini (gaya APA):

> Avalon2222. (2026). Gotham Lite [Perangkat lunak]. GitHub. https://github.com/Avalon2222/gotham-lite. Aplikasi web: https://gotham-lite.streamlit.app.

Versi BibTeX, kutipan untuk setiap sumber data, dan tombol unduh `.bib` ada di aplikasi, bagian **📚 Cara mengutip** (satu tempat dengan glosarium). GitHub juga membaca [`CITATION.cff`](CITATION.cff), jadi tombol **Cite this repository** di sidebar repo langsung memberi format APA dan BibTeX.

Yang paling penting tetap sumber aslinya. Sebutkan juga:

- [OpenSanctions Default dataset](https://www.opensanctions.org/datasets/default/), OpenSanctions. Lisensi: CC BY-NC 4.0
- [Open Waters AIS API](https://openwaters.io/api/ais/), Open Water Software

## 🔢 Format angka ringkas

Angka besar lebih enak dibaca dalam bentuk ringkas. Modul `src/angka_singkat.py` menyediakan helper kecil
yang bisa dipakai di mana saja:

| Fungsi | Contoh | Hasil |
|---|---|---|
| `singkat(nilai)` | `singkat(2_500_000)` | `2,5 jt` |
| `ribuan(nilai, desimal)` | `ribuan(1234.5, 2)` | `1.234,50` |
| `persen_dari(bagian, total)` | `persen_dari(25, 200)` | `12,5%` |
| `format_tabel(df)` | semua kolom angka | teks siap tampil |

Satuan yang dipakai: `rb` (ribu), `jt` (juta), `M` (miliar), `T` (triliun). Nilai kosong ditampilkan sebagai `–`.
Coba langsung dari terminal:

```bash
python -m src.angka_singkat 1234567
# 1,2 jt	1.234.567
```

## Lisensi

Kode: MIT. Data OpenSanctions: [CC BY-NC 4.0](https://www.opensanctions.org/licensing/) (non-komersial dengan atribusi).
