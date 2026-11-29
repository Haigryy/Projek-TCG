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
    pass


def grafik_batang_tipe(data_seri, judul="Jumlah kartu per tipe"):
    """Membuat grafik batang berkelompok untuk membandingkan Koleksi dan Deck per tipe."""
    # Kumpulkan semua nama tipe yang muncul lalu urutkan abjad
    pass


def grafik_radar_kartu(daftar_kartu, judul="Perbandingan kartu di deck"):
    """Membuat grafik radar (jaring laba-laba) skala 0-100 untuk membandingkan kartu di deck."""
    pass


def grafik_garis_hp(riwayat_hp, judul="Total HP kedua tim per giliran"):
    """Membuat grafik garis penurunan total HP tim Pemain vs Bot dari awal sampai selesai."""
    pass
