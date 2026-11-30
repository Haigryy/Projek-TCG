import plotly.graph_objects as go

from .cards import SUMBU_RADAR, WARNA_TIPE, hitung_statistik_radar

# Pilihan warna batang/garis pada grafik
WARNA_SERI = ["#3B8FD9", "#E8602C", "#4FA64F", "#B05BC4"]


def grafik_donat_rarity(jumlah_per_rarity, judul="Distribusi rarity"):
    """Membuat grafik lingkaran berlubang tengah (donat) untuk melihat porsi tiap rarity."""
    daftar_nama = list(jumlah_per_rarity.keys())
    daftar_angka = []
    for nama in daftar_nama:
        daftar_angka.append(jumlah_per_rarity[nama])

    grafik = go.Figure(
        go.Pie(
            labels=daftar_nama,
            values=daftar_angka,
            hole=0.55,
            textinfo="label+percent",
            hovertemplate="%{label}: %{value} kartu<extra></extra>",
        )
    )
    grafik.update_layout(
        title=judul,
        height=340,
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return grafik


def apakah_angka_kecil(data_seri):
    """Mengecek apakah angka tertinggi <= 10 supaya garis angka di sumbu Y berjarak 1, 2, 3."""
    angka_terbesar = 0
    for hitungan in data_seri.values():
        for jumlah in hitungan.values():
            if jumlah > angka_terbesar:
                angka_terbesar = jumlah
    return angka_terbesar <= 10


def grafik_batang_tipe(data_seri, judul="Jumlah kartu per tipe"):
    """Membuat grafik batang berkelompok untuk membandingkan Koleksi dan Deck per tipe."""
    # Kumpulkan semua nama tipe yang muncul lalu urutkan abjad
    kumpulan_tipe = set()
    for hitungan in data_seri.values():
        for tipe in hitungan:
            kumpulan_tipe.add(tipe)
    daftar_tipe = sorted(kumpulan_tipe)

    grafik = go.Figure()
    nomor_seri = 0

    for nama_seri, hitungan in data_seri.items():
        daftar_tinggi = []
        for tipe in daftar_tipe:
            daftar_tinggi.append(hitungan.get(tipe, 0))

        warna = WARNA_SERI[nomor_seri % len(WARNA_SERI)]
        grafik.add_bar(
            name=nama_seri,
            x=daftar_tipe,
            y=daftar_tinggi,
            marker_color=warna,
            hovertemplate="%{x}: %{y} kartu<extra>" + nama_seri + "</extra>",
        )
        nomor_seri = nomor_seri + 1

    if apakah_angka_kecil(data_seri):
        jarak_angka_y = 1
    else:
        jarak_angka_y = None

    grafik.update_layout(
        title=judul,
        barmode="group",
        height=340,
        margin=dict(l=10, r=10, t=40, b=10),
        yaxis=dict(title="Jumlah kartu", dtick=jarak_angka_y),
        xaxis=dict(title="Tipe"),
        legend=dict(orientation="h", y=-0.25),
    )
    return grafik


def grafik_radar_kartu(daftar_kartu, judul="Perbandingan kartu di deck"):
    """Membuat grafik radar (jaring laba-laba) skala 0-100 untuk membandingkan kartu di deck."""
    grafik = go.Figure()
    hitungan_nama = {}

    for kartu in daftar_kartu:
        # Jika ada kartu kembar di deck, beri angka di belakangnya, misal "Pikachu (2)"
        nama_kartu = kartu["name"]
        hitungan_nama[nama_kartu] = hitungan_nama.get(nama_kartu, 0) + 1
        if hitungan_nama[nama_kartu] == 1:
            label = nama_kartu
        else:
            label = f"{nama_kartu} ({hitungan_nama[nama_kartu]})"

        statistik = hitung_statistik_radar(kartu)
        daftar_skor = []
        daftar_nilai_asli = []
        for sumbu in SUMBU_RADAR:
            skor, teks_asli = statistik[sumbu]
            daftar_skor.append(skor)
            daftar_nilai_asli.append(teks_asli)

        # Tambahkan titik pertama lagi di akhir agar garis radar menutup sempurna
        warna_garis = WARNA_TIPE.get(kartu["type"], "#9AA0A6")
        grafik.add_trace(
            go.Scatterpolar(
                r=daftar_skor + [daftar_skor[0]],
                theta=SUMBU_RADAR + [SUMBU_RADAR[0]],
                name=label,
                fill="toself",
                opacity=0.45,
                line=dict(color=warna_garis),
                customdata=daftar_nilai_asli + [daftar_nilai_asli[0]],
                hovertemplate="%{theta}: %{customdata} (skor %{r})<extra>" + label + "</extra>",
            )
        )

    grafik.update_layout(
        title=judul,
        height=420,
        margin=dict(l=40, r=40, t=50, b=30),
        polar=dict(
            radialaxis=dict(
                range=[0, 100],
                showticklabels=True,
                tickvals=[25, 50, 75, 100],
            )
        ),
        legend=dict(orientation="h", y=-0.1),
    )
    return grafik


def grafik_garis_hp(riwayat_hp, judul="Total HP kedua tim per giliran"):
    """Membuat grafik garis penurunan total HP tim Pemain vs Bot dari awal sampai selesai."""
    daftar_giliran = []
    daftar_hp_pemain = []
    daftar_hp_bot = []

    for catatan in riwayat_hp:
        daftar_giliran.append(catatan["turn"])
        daftar_hp_pemain.append(catatan["player"])
        daftar_hp_bot.append(catatan["bot"])

    grafik = go.Figure()
    grafik.add_scatter(
        x=daftar_giliran,
        y=daftar_hp_pemain,
        name="Kamu",
        mode="lines+markers",
        line=dict(color=WARNA_SERI[0], shape="hv"),
    )
    grafik.add_scatter(
        x=daftar_giliran,
        y=daftar_hp_bot,
        name="Bot",
        mode="lines+markers",
        line=dict(color=WARNA_SERI[1], shape="hv"),
    )

    if len(daftar_giliran) <= 20:
        jarak_giliran = 1
    else:
        jarak_giliran = None

    grafik.update_layout(
        title=judul,
        height=340,
        margin=dict(l=10, r=10, t=40, b=10),
        xaxis=dict(title="Giliran", dtick=jarak_giliran),
        yaxis=dict(title="Total HP tim", rangemode="tozero"),
        legend=dict(orientation="h", y=-0.25),
        hovermode="x unified",
    )
    return grafik