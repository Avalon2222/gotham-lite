import pandas as pd
import pytest

from src import graf


def test_bangun_graf_ukuran(G, H):
    assert G.number_of_nodes() == 8
    assert G.number_of_edges() == 7
    assert H.number_of_edges() == 7
    assert G.nodes["V1"]["tipe"] == "Vessel"
    assert G.nodes["C2"]["tersanksi"] == 0


def test_relasi_tanpa_simpul_diabaikan(simpul_kecil, relasi_kecil):
    r = pd.concat([relasi_kecil, pd.DataFrame([{"id": "rx", "sumber": "P1", "tujuan": "TIDAK-ADA", "tipe": "Ownership",
                                                 "peran": "", "mulai": "", "selesai": "", "dataset": "", "persen": None}])])
    G2 = graf.bangun_graf(simpul_kecil, r)
    assert G2.number_of_edges() == 7


def test_cari_nama_alias_imo_mmsi(simpul_kecil, H):
    deg = graf.derajat(H)
    assert graf.cari(simpul_kecil, "oligarki", deg).index[0] == "P1"          # diawali teks -> paling atas
    assert "P2" in graf.cari(simpul_kecil, "oligarki", deg).index               # 'Anak Oligarki' juga cocok
    assert graf.cari(simpul_kecil, "o. besar", deg).index.tolist() == ["P1"]   # alias
    assert graf.cari(simpul_kecil, "9000001", deg).index.tolist() == ["V1"]    # IMO
    assert graf.cari(simpul_kecil, "538000002", deg).index.tolist() == ["V2"]  # MMSI
    assert graf.cari(simpul_kecil, "x", deg).empty                             # terlalu pendek
    assert graf.cari(simpul_kecil, "tidak ada sama sekali", deg).empty


def test_cari_saring_tipe(simpul_kecil, H):
    hasil = graf.cari(simpul_kecil, "ka", graf.derajat(H), tipe="Vessel")
    assert set(hasil["tipe"]) == {"Vessel"}


def test_tetangga_arah_dan_urutan(G):
    t = graf.tetangga(G, "C1")
    assert len(t) == 3
    arah = {(b["id"], b["arah"]) for b in t}
    assert ("P1", "masuk") in arah and ("V1", "keluar") in arah and ("C2", "keluar") in arah
    # tersanksi dahulu, lalu kapal sebelum orang, orang sebelum perusahaan
    assert [b["id"] for b in t][:2] == ["V1", "P1"]
    assert graf.tetangga(G, "TIDAK-ADA") == []


def test_ego_radius_dan_batas(H):
    assert graf.ego(H, "P1", 1)[0] == "P1"
    assert set(graf.ego(H, "P1", 1)) == {"P1", "C1", "P2", "O1"}
    assert set(graf.ego(H, "P1", 2)) == {"P1", "C1", "P2", "O1", "V1", "C2"}
    terbatas = graf.ego(H, "P1", 1, maks_simpul=3)
    assert len(terbatas) == 3 and terbatas[0] == "P1"
    assert "C1" in terbatas and "O1" in terbatas    # yang tersanksi diprioritaskan daripada P2
    assert graf.ego(H, "TIDAK-ADA") == []


def test_perluas_dan_tersembunyi(H):
    tampil = graf.ego(H, "P1", 1)
    assert graf.jumlah_tersembunyi(H, tampil)["C1"] == 2
    tampil2 = graf.perluas(H, tampil, "C1")
    assert set(tampil2) == set(tampil) | {"V1", "C2"}
    assert graf.jumlah_tersembunyi(H, tampil2)["C1"] == 0
    assert graf.perluas(H, tampil, "C1", maks_tambahan=1) == tampil + ["V1"]   # kapal diprioritaskan


def test_elemen_cytoscape(G, simpul_kecil, H):
    ids = graf.ego(H, "P1", 1)
    el = graf.elemen_cytoscape(G, simpul_kecil, ids, graf.jumlah_tersembunyi(H, ids), pusat="P1")
    assert {n["data"]["id"] for n in el["nodes"]} == set(ids)
    assert len(el["edges"]) == 3
    data_p1 = next(n["data"] for n in el["nodes"] if n["data"]["id"] == "P1")
    assert data_p1["label"] == "Person" and data_p1["pusat"] == "ya" and data_p1["negara"] == "Rusia"
    data_p2 = next(n["data"] for n in el["nodes"] if n["data"]["id"] == "P2")
    assert data_p2["label"] == "Person_luar" and data_p2["tersanksi"] == "tidak"
    sisi = next(e["data"] for e in el["edges"] if e["data"]["source"] == "P1" and e["data"]["target"] == "C1")
    assert sisi["keterangan"] == "memiliki 60% · Shareholder"
    # sisi yang salah satu ujungnya tidak ditampilkan tidak ikut
    assert all(e["data"]["source"] in ids and e["data"]["target"] in ids for e in el["edges"])


def test_teks_relasi():
    assert graf.teks_relasi({"tipe": "Ownership", "persen": 51.0, "peran": ""}) == "memiliki 51%"
    assert graf.teks_relasi({"tipe": "Family", "persen": None, "peran": "spouse"}) == "keluarga dari · spouse"
    assert graf.teks_relasi({"tipe": "UnknownLink"}) == "terkait dengan"


def test_jalur_terpendek_dan_cerita(G, H):
    jalur = graf.jalur_terpendek(H, "P1", "V1")
    assert jalur[0] == ["P1", "C1", "V1"]
    cerita = graf.ceritakan_jalur(G, jalur[0])
    assert cerita == ["Oligarki Besar memiliki 60% · Shareholder Holding Utama", "Holding Utama memiliki · Registered owner Tanker Alpha"]
    # dua jalur ke Toko Roti: lewat Holding dan lewat Anak
    assert len(graf.jalur_terpendek(H, "P1", "C2", maks_jalur=3)) == 2
    assert graf.jalur_terpendek(H, "P1", "V2") == []          # komponen berbeda
    assert graf.jalur_terpendek(H, "P1", "P1") == []
    assert graf.jalur_terpendek(H, "P1", "V1", maks_panjang=1) == []


def test_rantai_pemilik(G):
    rantai = graf.rantai_pemilik(G, "V1")
    assert rantai == [[("C1", "Ownership"), ("P1", "Ownership")]]
    assert graf.rantai_pemilik(G, "P1") == []
    assert graf.rantai_pemilik(G, "V1", maks_hop=1) == [[("C1", "Ownership")]]


def test_tabel_kapal(G, simpul_kecil):
    k = graf.tabel_kapal(G, simpul_kecil).set_index("id")
    assert set(k.index) == {"V1", "V2"}
    assert k.loc["V1", "pemilik"] == "Holding Utama"
    assert k.loc["V1", "nama_bendera"] == "Panama"
    assert k.loc["V1", "jumlah_relasi"] == 1


def test_statistik(H, simpul_kecil, relasi_kecil):
    assert graf.ukuran_komponen(H) == [6, 2]
    assert graf.komponen_dari(H, "V2") == {"C3", "V2"}
    r = graf.ringkasan(H, simpul_kecil, relasi_kecil)
    assert r["simpul"] == 8 and r["relasi"] == 7 and r["kapal"] == 2 and r["komponen"] == 2 and r["komponen_terbesar"] == 6
    assert r["tersanksi"] == 6 and r["derajat_maks"] == 3
    hub = graf.peringkat_hub(H, simpul_kecil, "Person", 5)
    assert hub.index[0] == "P1" and hub.iloc[0]["derajat"] == 3
    hub_luar = graf.peringkat_hub(H, simpul_kecil, n=5, hanya_tersanksi=False)
    assert set(hub_luar.index) == {"P2", "C2"}


def test_paparan(H, simpul_kecil):
    p = graf.paparan(H, simpul_kecil)
    assert p.iloc[0]["id"] in {"P2", "C2"}
    assert set(p["id"]) == {"P2", "C2"}
    assert int(p.set_index("id").loc["C2", "tetangga_tersanksi"]) == 1


def test_hitung_negara_program_dataset_derajat(H, simpul_kecil):
    neg = graf.hitung_per_negara(simpul_kecil)
    assert neg.iloc[0]["negara"] == "Rusia" and neg.iloc[0]["jumlah"] == 4
    prog = graf.hitung_program(simpul_kecil)
    assert prog.iloc[0].tolist() == ["EU-RUS", 2]
    dist = graf.distribusi_derajat(H)
    assert dist["jumlah"].sum() == 8
    assert graf.label_gaya("Vessel", 1) == "Vessel" and graf.label_gaya("Vessel", 0) == "Vessel_luar"


def test_hitung_dataset_dan_daftar_kotor():
    simpul = pd.DataFrame({
        "negara": ["ru; cy", "ru;cy ", "", None, "ru; ru"],
        "program": ["A", "A; B", "", "", "B"],
        "tersanksi": [1, 1, 1, 0, 0],
        "dataset": ["eu_fsf; us_ofac", "us_ofac", "", None, "eu_fsf"],
    })
    neg = graf.hitung_per_negara(simpul)
    # spasi dan sel kosong/None tidak jadi negara sendiri, 'ru; ru' dihitung sekali
    assert dict(zip(neg["kode"], neg["jumlah"])) == {"ru": 3, "cy": 2}
    prog = graf.hitung_program(simpul)
    assert dict(zip(prog["program"], prog["jumlah"])) == {"A": 2, "B": 1}   # B kedua tidak tersanksi
    ds = graf.hitung_dataset(simpul, {"us_ofac": "OFAC SDN"})
    assert ds.set_index("dataset")["judul"].to_dict() == {"eu_fsf": "eu_fsf", "us_ofac": "OFAC SDN"}
    assert ds["jumlah"].tolist() == [2, 2]


def test_relasi_antara_dua_arah(G):
    r = graf.relasi_antara(G, "C1", "P1")
    assert r and all((x["dari"], x["ke"]) == ("P1", "C1") for x in r)   # arah asli dipertahankan
    assert graf.relasi_antara(G, "P1", "C1") == r
    assert graf.relasi_antara(G, "V2", "P1") == []


def test_warna_tipe_cadangan():
    assert graf.warna_tipe("TipeAneh") == "#9ca3af"


def test_label_tipe_semua_berupa_salinan():
    label = graf.label_tipe_semua()
    assert label["Vessel"] == "Kapal"
    label["Vessel"] = "diubah"
    assert graf.label_tipe_semua()["Vessel"] == "Kapal"   # kamus asli tidak ikut berubah


def test_prioritas_tersanksi_lalu_kapal_lalu_derajat(H):
    urut = sorted(["C2", "V1", "P2", "O1", "C1"], key=lambda n: graf._prioritas(H, n))
    # Tersanksi dulu (kapal, organisasi, perusahaan), baru yang tidak tersanksi (orang sebelum perusahaan).
    assert urut == ["V1", "O1", "C1", "P2", "C2"]


def test_hitung_daftar_abaikan_kosong_dan_duplikat_dalam_sel():
    kolom = pd.Series(["ru; cy", "ru;ru", None, "", " pa ", "cy"])
    assert sorted(graf._hitung_daftar(kolom, 2)) == [("cy", 2), ("ru", 2)]
    assert dict(graf._hitung_daftar(kolom, 10))["pa"] == 1


def test_cari_imo_mmsi_dengan_awalan(simpul_kecil, H):
    deg = graf.derajat(H)
    assert graf.cari(simpul_kecil, "IMO 9000001", deg).index.tolist() == ["V1"]
    assert graf.cari(simpul_kecil, "imo9000001", deg).index.tolist() == ["V1"]
    assert graf.cari(simpul_kecil, "MMSI: 538000002", deg).index.tolist() == ["V2"]


def test_distribusi_derajat_hub_sangat_besar_tetap_terhitung():
    import networkx as nx
    H = nx.star_graph(10_500)  # satu hub dengan 10.500 tetangga
    dist = graf.distribusi_derajat(H).set_index("derajat")["jumlah"]
    assert dist.sum() == H.number_of_nodes()
    assert dist[">100"] == 1


def test_hitung_per_negara_kode_huruf_besar_tidak_jadi_baris_ganda():
    simpul = pd.DataFrame({"negara": ["ru; RU", "RU", "ru", "Cy"]})
    neg = graf.hitung_per_negara(simpul)
    assert dict(zip(neg["kode"], neg["jumlah"])) == {"ru": 3, "cy": 1}
    assert neg["negara"].is_unique


def test_bangun_graf_nama_dan_sanksi_kosong():
    simpul = pd.DataFrame({"id": ["A", "B", "C"], "tipe": ["Company", "Person", "Person"],
                           "nama": ["Induk", None, "Budi"], "tersanksi": [1, None, 0]})
    relasi = pd.DataFrame({"id": ["r1", "r2"], "sumber": ["B", "C"], "tujuan": ["A", "A"],
                           "tipe": ["Ownership", "Ownership"], "peran": ["", ""], "mulai": ["", ""],
                           "selesai": ["", ""], "dataset": ["uji", "uji"], "persen": [None, None]})
    G = graf.bangun_graf(simpul, relasi)
    assert G.nodes["B"]["nama"] == "B" and G.nodes["B"]["tersanksi"] == 0
    assert [t["id"] for t in graf.tetangga(G, "A")] == ["B", "C"]


def test_elemen_cytoscape_nama_sanksi_program_kosong():
    simpul = pd.DataFrame({"id": ["A", "B"], "tipe": ["Company", "Person"], "nama": ["Induk", None],
                           "tersanksi": [1, None], "negara": ["ru", None], "program": ["EU-RUS", None]}).set_index("id", drop=False)
    relasi = pd.DataFrame({"id": ["r1"], "sumber": ["B"], "tujuan": ["A"], "tipe": ["Ownership"], "peran": [""],
                           "mulai": [""], "selesai": [""], "dataset": ["uji"], "persen": [None]})
    G = graf.bangun_graf(simpul, relasi)
    el = graf.elemen_cytoscape(G, simpul, ["A", "B"])
    b = next(n["data"] for n in el["nodes"] if n["data"]["id"] == "B")
    assert b["nama"] == "B" and b["tersanksi"] == "tidak" and b["label"] == "Person_luar"
    assert b["program"] == ""


def test_teks_relasi_persen_tak_hingga_diabaikan():
    assert graf.teks_relasi({"tipe": "Ownership", "persen": float("inf"), "peran": ""}) == "memiliki"


def test_batas_negatif_tidak_membalik_potongan(H, simpul_kecil):
    assert graf.perluas(H, ["P1"], "P1", maks_tambahan=-1) == ["P1"]
    assert graf.cari(simpul_kecil, "oligarki", maks=-1).empty


def test_jalur_terpendek_maks_nol(H):
    assert graf.jalur_terpendek(H, "P1", "V1", maks_jalur=0) == []
    assert graf.jalur_terpendek(H, "P1", "V1", maks_jalur=-2) == []


def test_peringkat_hub_n_negatif(H, simpul_kecil):
    assert graf.peringkat_hub(H, simpul_kecil, n=-1).empty
    assert graf.peringkat_hub(H, simpul_kecil, n=0).empty


def test_paparan_n_negatif(H, simpul_kecil):
    assert graf.paparan(H, simpul_kecil, n=-1).empty


def test_hitung_daftar_seri_urut_abjad_dan_n_negatif():
    kode = [f"k{i:02d}" for i in range(30)]
    kolom = pd.Series(["; ".join(kode), "; ".join(kode[::-1])])
    assert [k for k, _ in graf._hitung_daftar(kolom, 5)] == kode[:5]
    assert graf._hitung_daftar(kolom, -1) == []


def test_peringkat_hub_derajat_seri_urut_nama():
    import networkx as nx

    H = nx.Graph()
    simpul = {}
    for i in range(60):
        pusat = f"S{i:02d}"
        simpul[pusat] = {"nama": f"Nama {i:02d}", "tipe": "Company", "negara": "ru", "tersanksi": 0, "program": ""}
        for k in range(i % 3 + 1):
            daun = f"D{i:02d}{k}"
            simpul[daun] = {"nama": f"Daun {i:02d}{k}", "tipe": "Person", "negara": "ru", "tersanksi": 0, "program": ""}
            H.add_edge(pusat, daun)
    df = pd.DataFrame.from_dict(simpul, orient="index")
    hub = graf.peringkat_hub(H, df, tipe="Company", n=20)
    assert (hub["derajat"] == 3).all()
    assert hub["nama"].tolist() == sorted(hub["nama"])


def test_elemen_cytoscape_id_ganda_sekali_saja(G, simpul_kecil, H):
    ids = graf.ego(H, "P1", 1)
    el = graf.elemen_cytoscape(G, simpul_kecil, ids + ids[:2])
    nodes = [n["data"]["id"] for n in el["nodes"]]
    assert len(nodes) == len(set(nodes)) == len(ids)


def test_tabel_kapal_pemilik_panjang_diberi_elipsis():
    simpul = pd.DataFrame({
        "id": ["V", "A", "B"], "tipe": ["Vessel", "Company", "Company"],
        "nama": ["Kapal", "A" * 80, "B" * 80], "tersanksi": [1, 0, 0],
        "negara": ["", "", ""], "program": ["", "", ""], "bendera": ["pa", "", ""],
    }).set_index("id", drop=False)
    relasi = pd.DataFrame({"id": ["r1", "r2"], "sumber": ["A", "B"], "tujuan": ["V", "V"],
                           "tipe": ["Ownership", "Ownership"], "peran": ["", ""], "mulai": ["", ""],
                           "selesai": ["", ""], "dataset": ["", ""], "persen": [None, None]})
    G = graf.bangun_graf(simpul, relasi)
    pemilik = graf.tabel_kapal(G, simpul).set_index("id").loc["V", "pemilik"]
    assert len(pemilik) == 120 and pemilik.endswith("…")


def test_paparan_seri_urut_nama():
    import networkx as nx

    H = nx.Graph()
    simpul = {"X": {"nama": "Pusat", "tipe": "Company", "negara": "ru", "tersanksi": 1}}
    for nama in ["Zeta", "Alfa", "Mike", "Bravo"]:
        simpul[nama] = {"nama": nama, "tipe": "Person", "negara": "ru", "tersanksi": 0}
    for v, d in simpul.items():
        H.add_node(v, **d)
    for nama in ["Zeta", "Alfa", "Mike", "Bravo"]:
        H.add_edge("X", nama)
    df = pd.DataFrame.from_dict(simpul, orient="index")
    p = graf.paparan(H, df)
    assert p["nama"].tolist() == ["Alfa", "Bravo", "Mike", "Zeta"]


def test_teks_relasi_persen_berupa_teks():
    assert graf.teks_relasi({"tipe": "Ownership", "persen": "51"}).endswith(" 51%")
    assert "%" not in graf.teks_relasi({"tipe": "Ownership", "persen": "n/a"})
    assert "%" not in graf.teks_relasi({"tipe": "Ownership", "persen": ""})


def test_cari_imo_dengan_nol_di_depan(simpul_kecil, H):
    deg = graf.derajat(H)
    simpul = simpul_kecil.copy()
    simpul.loc["V1", "imo"] = "0004034"
    assert graf.cari(simpul, "IMO 4034", deg).index.tolist() == ["V1"]
    assert graf.cari(simpul, "0004034", deg).index.tolist() == ["V1"]
    assert graf.cari(simpul, "00", deg).empty


def test_cari_mmsi_berspasi_atau_desimal(simpul_kecil, H):
    deg = graf.derajat(H)
    simpul = simpul_kecil.copy()
    simpul.loc["V1", "mmsi"] = " 351000001.0"
    assert graf.cari(simpul, "MMSI 351000001", deg).index.tolist() == ["V1"]


def test_cari_spasi_ganda_tetap_ketemu(simpul_kecil, H):
    deg = graf.derajat(H)
    assert graf.cari(simpul_kecil, "holding   utama", deg).index.tolist() == ["C1"]
    simpul = simpul_kecil.copy()
    simpul.loc["C1", "nama"] = "Holding  Utama"
    assert graf.cari(simpul, "holding utama", deg).index.tolist() == ["C1"]


def test_tabel_kapal_bendera_ganda_diterjemahkan_semua(G, simpul_kecil):
    simpul = simpul_kecil.copy()
    simpul.loc["V1", "bendera"] = "pa; lr"
    tabel = graf.tabel_kapal(G, simpul)
    assert tabel.loc["V1", "nama_bendera"] == "Panama, Liberia"
    assert tabel.loc["V2", "nama_bendera"] == "Kepulauan Marshall"


def test_umur_kapal_membuang_tahun_tidak_masuk_akal():
    tahun = pd.Series([2000, 1999, 0, 2099, None, 1890], dtype="Int64")
    assert list(graf.umur_kapal(tahun, 2026)) == [26, 27]
    assert list(graf.umur_kapal(pd.Series(["2010", "abc"]), 2026)) == [16]


def test_umur_kapal_bawaan_memakai_tahun_berjalan():
    tahun_ini = pd.Timestamp.now(tz="UTC").year
    assert list(graf.umur_kapal(pd.Series([tahun_ini - 5]))) == [5]


def test_ekspor_kapal_csv_judul_dan_bom():
    df = pd.DataFrame({"nama": ["Сибирь"], "imo": ["9123456"], "mmsi": [""], "kolom_lain": [1]})
    isi = graf.ekspor_kapal_csv(df)
    assert isi.startswith(b"\xef\xbb\xbf")
    teks = isi.decode("utf-8-sig").splitlines()
    assert teks[0] == "Kapal,IMO,MMSI"
    assert teks[1].startswith("Сибирь,9123456")


def test_sebaran_umur_empat_kelas():
    hasil = graf.sebaran_umur(pd.Series([3, 10, 19, 24, 25, 40, None, -2]))
    assert list(hasil["kelas"]) == ["< 10 tahun", "10–19 tahun", "20–24 tahun", "≥ 25 tahun"]
    assert list(hasil["jumlah"]) == [1, 2, 1, 2]
    assert hasil["persen"].sum() == pytest.approx(100.0)


def test_sebaran_umur_kosong():
    hasil = graf.sebaran_umur(pd.Series(dtype=float))
    assert hasil["jumlah"].sum() == 0 and (hasil["persen"] == 0).all()


def test_pemilik_armada_menghitung_kapal_per_pemilik(G):
    hasil = graf.pemilik_armada(G)
    assert list(hasil["nama"]) == ["Holding Utama", "Pulau Terpencil"]
    assert list(hasil["kapal"]) == [1, 1]
    assert hasil.loc[0, "kapal_tersanksi"] == 1
    assert graf.pemilik_armada(G, n=0).empty


def test_temuan_cepat_graf_kecil(H, simpul_kecil):
    kalimat = graf.temuan_cepat(H, simpul_kecil)
    assert kalimat[0].startswith("6 dari 8 entitas (75%) tersanksi langsung")
    assert kalimat[1].startswith("Negara dengan entitas tersanksi terbanyak: ")
    assert kalimat[2] == "Program sanksi paling sering: EU-RUS."
    # Holding Utama dan Oligarki Besar sama-sama punya 3 relasi; seri diputus menurut abjad.
    assert kalimat[3] == "Hub terbesar: Holding Utama dengan 3 relasi."
    assert graf.temuan_cepat(H, simpul_kecil.iloc[0:0]) == []
