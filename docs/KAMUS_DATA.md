# 📒 Kamus data · Gotham Lite

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:05 WIB dengan `python -m src.kamus_data`. 4 berkas data, 47 kolom, 186.396 baris. Jenis kolom: 9 angka bulat, 3 tanggal, 2 kategori, 33 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `dataset.csv` | 225 | 7 | 2 angka bulat, 5 teks |
| `kapal_tersanksi.csv` | 2.050 | 12 | 4 angka bulat, 1 tanggal, 7 teks |
| `relasi.csv.gz` | 97.892 | 9 | 1 kategori, 8 teks |
| `simpul.csv.gz` | 86.229 | 19 | 3 angka bulat, 2 tanggal, 1 kategori, 13 teks |

## `dataset.csv`

225 baris · 7 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `dataset` | teks | 225 | 225 |  |  | ext_ru_egrul · ann_graph_topics · ua_nsdc_sanctions |
| `judul` | teks | 225 | 225 |  |  | Russian Unified State Register of Legal… · Graph-based entity tagging · Ukraine NSDC State Register of Sanctions |
| `penerbit` | teks | 225 | 189 |  |  | Федеральная Налоговая Служба · OpenSanctions · National Security and Defense Council |
| `negara_penerbit` | teks | 214 (95.1%) | 74 |  |  | ru · ua · us |
| `url` | teks | 221 (98.2%) | 218 |  |  | https://egrul.itsoft.ru/ · https://www.opensanctions.org/docs/topi… · https://drs.nsdc.gov.ua/ |
| `jumlah_simpul` | angka bulat | 225 | 126 | 1 | 64408 | 64408 · 29648 · 15204 |
| `jumlah_relasi` | angka bulat | 225 | 52 | 0 | 69178 | 69178 · 0 · 49 |

## `kapal_tersanksi.csv`

2.050 baris · 12 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 2.050 | 2.050 |  |  | NK-deZUfBezUVmSk4jtEAQnuu · NK-StR3JzvAxAQR2um7gNSVjF · NK-DhPRFBUjxbnonTtqsWBQdk |
| `nama` | teks | 2.050 | 2.039 |  |  | Chong Chon Gang · CHAMTANG · DENVER |
| `bendera` | teks | 2.027 (98.9%) | 65 |  |  | kp · pa · sl |
| `jenis_kapal` | teks | 1.994 (97.3%) | 79 |  |  | General Cargo · Chemical/Oil Products Tanker · Oil Tanker |
| `imo` | angka bulat | 2.037 (99.4%) | 2.035 | 1006960 | 9969821 | 7937317 · 9212400 · 9382712 |
| `mmsi` | angka bulat | 1.543 (75.3%) | 1.540 | 6987100 | 3708590000 | 445114000 · 357964000 · 667001964 |
| `tahun_dibangun` | angka bulat | 1.484 (72.4%) | 60 | 1965 | 2027 | 2000 · 2007 · 1992 |
| `program` | teks | 2.050 | 72 |  |  | EU-PRK; US-NK; SECO-NORTHKOREA; UN-SC17… · US-IRAN; UA-WS-MARE · SECO-UKRAINE; EU-RUS; EU-MARE; GB-RUS;… |
| `dataset` | teks | 2.050 | 321 |  |  | ch_seco_sanctions; au_dfat_sanctions; u… · ua_war_sanctions; tokyo_mou_detention;… · gb_fcdo_sanctions; ua_war_sanctions; to… |
| `pemilik` | teks | 2.049 (100%) | 1.377 |  |  | Senat Shipping Limited; Chongchongang S… · Chartchemical SA; IMS Ltd; Nippon Kaiji… · Lumen Ship Management - FZCO; Centauri… |
| `jumlah_relasi` | angka bulat | 2.050 | 14 | 1 | 14 | 14 · 13 · 12 |
| `pertama_terlihat` | tanggal | 2.050 | 141 | 2020-06-04 | 2026-11-26 | 2020-06-04 · 2025-02-24 · 2025-06-08 |

## `relasi.csv.gz`

97.892 baris · 9 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 97.892 | 97.891 |  |  | kprusi-e77fe5a1095ff603ce0a830781c3b517… · kprusi-6b4f3aaec06885023feb5a6b3895a64a… · kprusi-d8eb2c0288546acfee91363b37ad1a40… |
| `sumber` | teks | 97.892 | 28.690 |  |  | NK-8YiYMScAnKemoHgjvhvc4e · NK-9BvJXbY5QCkzHNtJrpodEG · NK-9WVQddJJEFJC2K3ZTEJG9D |
| `tujuan` | teks | 97.892 | 60.153 |  |  | kprusi-d948a6805db80ef3d06b99795e6d0f39… · NK-mM3HEC275bwRBicTBUDw3S · kprusi-48fc78aca0d63d43388c3e70cdbf08ae… |
| `tipe` | kategori | 97.892 | 8 |  |  | Ownership · Directorship · UnknownLink |
| `peran` | teks | 56.185 (57.4%) | 2.550 |  |  | Associated · Djang Tcheul Hy is the mother of Kim Su… · Kim Su Gwang is the father of Kim Yu Jo… |
| `mulai` | teks | 73.570 (75.2%) | 6.888 |  |  | 2026-06 · 2023 · 2013 |
| `selesai` | teks | 26.636 (27.2%) | 4.989 |  |  | 2018 · 1980-03 · 2022-12-06 |
| `dataset` | teks | 97.892 | 56 |  |  | kp_rusi_reports · wikidata · thesentry_atlas |
| `persen` | teks | 30.134 (30.8%) | 2.639 |  |  | 100 · 49 · 50 |

## `simpul.csv.gz`

86.229 baris · 19 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `id` | teks | 86.229 | 86.229 |  |  | ofac-37456 · NK-bPQuf6y4YmPpMsqv34Ztes · NK-MNtrCFjWWiAbi73C7sHRWV |
| `tipe` | kategori | 86.229 | 8 |  |  | Company · Person · Vessel |
| `nama` | teks | 86.229 | 83.151 |  |  | 3A-MGU · Bourkhan · EK-30064 |
| `alias` | teks | 32.999 (38.3%) | 32.965 |  |  | M-IABU · RA-02791 · JSC AVERS |
| `negara` | teks | 83.935 (97.3%) | 1.790 |  |  | im · ru · us |
| `topik` | teks | 59.550 (69.1%) | 666 |  |  | export.control.linked; sanction · sanction · sanction.linked |
| `dataset` | teks | 86.229 | 6.132 |  |  | us_ofac_sdn; ann_graph_topics; us_trade… · us_ofac_sdn; us_trade_csl · thesentry_atlas |
| `program` | teks | 28.725 (33.3%) | 1.585 |  |  | US-RUSHAR · US-TERR · US-IRAN |
| `tanggal` | teks | 69.517 (80.6%) | 16.226 |  |  | 2008-09-17 · 1988-05-17 · 1995-02-28 |
| `jabatan` | teks | 6.061 (7%) | 5.104 |  |  | General Director, Technolab · Financial facilitator for Islamic State… · військовокомандувач угруповання “Аль-Ху… |
| `imo` | angka bulat | 3.845 (4.5%) | 3.835 | 1777 | 9991942 | 4034 · 202023 · 113465 |
| `mmsi` | angka bulat | 1.661 (1.9%) | 1.658 | 6987100 | 3708590000 | 572469210 · 376846000 · 273126430 |
| `bendera` | teks | 2.219 (2.6%) | 66 |  |  | kp · pa · ir |
| `jenis_kapal` | teks | 2.177 (2.5%) | 85 |  |  | Container Ship · Crew/Supply Vessel · Crude/Oil Products Tanker |
| `tersanksi` | angka bulat | 86.229 | 2 | 0 | 1 | 1 · 0 |
| `catatan` | teks | 18.022 (20.9%) | 12.802 |  |  | Media · Дата присвоения государственного регист… · Date of assignment of state registratio… |
| `url_sumber` | teks | 21.292 (24.7%) | 15.846 |  |  | https://sanctionssearch.ofac.treas.gov/… · https://sanctionssearch.ofac.treas.gov/… · https://sanctionssearch.ofac.treas.gov/… |
| `pertama_terlihat` | tanggal | 86.229 | 936 | 2019-05-21 | 2026-12-05 | 2023-04-20 · 2025-11-20 · 2026-04-21 |
| `terakhir_berubah` | tanggal | 86.229 | 329 | 2023-04-20 | 2026-12-06 | 2026-07-13 · 2026-01-06 · 2026-01-26 |
