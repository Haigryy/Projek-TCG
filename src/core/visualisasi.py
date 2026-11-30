import plotly.graph_objects as go

from .cards import SUMBU_RADAR, WARNA_TIPE, hitung_statistik_radar

# Pilihan warna batang/garis pada grafik
WARNA_SERI = ["#3B8FD9", "#E8602C", "#4FA64F", "#B05BC4"]


def grafik_donat_rarity(jumlah_per_rarity, judul="Distribusi rarity"):
    """Membuat grafik lingkaran berlubang tengah (donat) untuk melihat porsi tiap rarity."""
    pass

def apakah_angka_kecil(data_seri):
    """Mengecek apakah angka tertinggi <= 10 supaya garis angka di sumbu Y berjarak 1, 2, 3."""
    pass


def grafik_batang_tipe(data_seri, judul="Jumlah kartu per tipe"):
    """Membuat grafik batang berkelompok untuk membandingkan Koleksi dan Deck per tipe."""
    pass


def grafik_radar_kartu(daftar_kartu, judul="Perbandingan kartu di deck"):
    """Membuat grafik radar (jaring laba-laba) skala 0-100 untuk membandingkan kartu di deck."""
    pass


def grafik_garis_hp(riwayat_hp, judul="Total HP kedua tim per giliran"):
    pass