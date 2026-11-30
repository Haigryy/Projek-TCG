import time
from collections import Counter

import streamlit as st

from core import gacha, visualisasi

from .animation import (
    buat_html_hasil_gacha,
    buat_html_pokeball,
    pasang_css_animasi_gacha,
)
from .common import tampilkan_grafik, tampilkan_tabel

BONUS_KOIN_GRATIS = 100


def proses_tarik_gacha(data_app, jumlah_tarik, biaya_koin):
    """
    Menjalankan transaksi tarik gacha:
    1. Ambil kartu acak sesuai peluang kelangkaan.
    2. Kurangi koin pemain & masukkan kartu ke koleksi.
    3. Simpan progres ke file komputer.
    4. Ingat hasil tarikan terakhir agar tetap terlihat di layar.
    """
    semua_kartu = list(data_app.katalog_kartu.values())
    kartu_didapat = gacha.tarik_kartu_gacha(semua_kartu, jumlah_tarik)

    data_app.progres.koin = data_app.progres.koin - biaya_koin
    status_baru = data_app.progres.tambah_kartu_hasil_gacha(kartu_didapat)
    data_app.simpan_progres()

    daftar_hasil = []
    catatan_terakhir = []
    for nomor in range(len(kartu_didapat)):
        kartu = kartu_didapat[nomor]
        apakah_baru = status_baru[nomor]
        daftar_hasil.append((kartu, apakah_baru))
        catatan_terakhir.append((kartu["id"], apakah_baru))

    st.session_state["tarikan_terakhir"] = catatan_terakhir
    return daftar_hasil


def putar_animasi_gacha(panggung, daftar_hasil):
    """Menampilkan Pokeball bergoyang selama 1,5 detik lalu memunculkan kartu hasil gacha."""
    panggung.markdown(buat_html_pokeball(), unsafe_allow_html=True)
    time.sleep(1.5)
    panggung.markdown(buat_html_hasil_gacha(daftar_hasil, pakai_animasi=True), unsafe_allow_html=True)


def tampilkan_halaman(data_app):
    """Menampilkan seluruh isi halaman Gacha."""
    pasang_css_animasi_gacha()
    st.header("🎰 Gacha")

    # Tempat menampilkan angka koin (pakai st.empty agar bisa langsung di-update di tempat)
    kotak_koin = st.empty()
    kotak_koin.metric("Koin kamu", data_app.progres.koin)

    pakai_animasi = st.toggle("Animasi gacha", value=True)

    # Baris 3 tombol aksi: Tarik 1x, Tarik 5x, dan Klaim Koin Gratis
    jumlah_diminta = 0
    biaya_diminta = 0
    koin_sekarang = data_app.progres.koin

    kolom_1, kolom_2, kolom_3 = st.columns(3)

    tombol_1x = kolom_1.button(
        f"Tarik 1× ({gacha.HARGA_TARIK_1X} koin)",
        disabled=koin_sekarang < gacha.HARGA_TARIK_1X,
        width="stretch",
    )
    if tombol_1x:
        jumlah_diminta = 1
        biaya_diminta = gacha.HARGA_TARIK_1X

    tombol_5x = kolom_2.button(
        f"Tarik 5× ({gacha.HARGA_TARIK_5X} koin)",
        disabled=koin_sekarang < gacha.HARGA_TARIK_5X,
        width="stretch",
    )
    if tombol_5x:
        jumlah_diminta = 5
        biaya_diminta = gacha.HARGA_TARIK_5X

    if kolom_3.button(f"Klaim koin gratis (+{BONUS_KOIN_GRATIS})", width="stretch"):
        data_app.progres.koin = data_app.progres.koin + BONUS_KOIN_GRATIS
        data_app.simpan_progres()
        st.rerun()

    # Area panggung tempat Pokeball atau kartu hasil tarikan muncul
    panggung = st.empty()

    if jumlah_diminta > 0 and data_app.progres.koin >= biaya_diminta:
        daftar_hasil = proses_tarik_gacha(data_app, jumlah_diminta, biaya_diminta)
        kotak_koin.metric("Koin kamu", data_app.progres.koin)

        if pakai_animasi:
            putar_animasi_gacha(panggung, daftar_hasil)
        else:
            panggung.markdown(
                buat_html_hasil_gacha(daftar_hasil, pakai_animasi=False),
                unsafe_allow_html=True,
            )

    elif "tarikan_terakhir" in st.session_state:
        # Tampilkan kembali hasil gacha terakhir saat layar di-refresh (tanpa animasi ulang)
        hasil_terakhir = []
        for id_kartu, apakah_baru in st.session_state["tarikan_terakhir"]:
            if id_kartu in data_app.katalog_kartu:
                hasil_terakhir.append((data_app.katalog_kartu[id_kartu], apakah_baru))

        panggung.markdown(
            buat_html_hasil_gacha(hasil_terakhir, pakai_animasi=False),
            unsafe_allow_html=True,
        )

    st.divider()

    # Bagian bawah: Grafik riwayat gacha (kiri) & Tabel peluang rarity (kanan)
    kolom_kiri, kolom_kanan = st.columns(2)

    with kolom_kiri:
        if data_app.progres.riwayat_gacha:
            hitungan_rarity = dict(Counter(data_app.progres.riwayat_gacha))
            grafik = visualisasi.grafik_donat_rarity(hitungan_rarity, "Rarity hasil gacha kamu")
            tampilkan_grafik(grafik)
        else:
            st.info("Belum ada tarikan. Donut chart muncul setelah kamu gacha.")

    with kolom_kanan:
        st.subheader("Peluang per rarity")
        semua_kartu = list(data_app.katalog_kartu.values())
        tampilkan_tabel(gacha.buat_tabel_peluang_gacha(semua_kartu))
        st.caption("Peluang dihitung dari bobot rarity, bukan dari jumlah kartunya.")
