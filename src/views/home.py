import streamlit as st

from core import visualisasi
from core.cards import hitung_statistik_kumpulan_kartu

from .common import tampilkan_grafik


def tampilkan_halaman(data_app):
    """Menampilkan seluruh isi halaman Beranda."""
    st.header("🏠 Beranda")
    st.write("Kumpulkan kartu lewat gacha, susun deck, lalu uji di battle melawan bot.")

    progres = data_app.progres
    kartu_dimiliki = data_app.ambil_kartu_dimiliki()

    # Hitung total semua kartu (termasuk kartu yang kembar/duplikat)
    total_semua_kartu = 0
    for jumlah in progres.koleksi.values():
        total_semua_kartu = total_semua_kartu + jumlah

    # Baris 4 kotak statistik utama
    kolom_1, kolom_2, kolom_3, kolom_4 = st.columns(4)
    kolom_1.metric("Koin", progres.koin)
    kolom_2.metric("Kartu unik", len(kartu_dimiliki))
    kolom_3.metric("Total kartu", total_semua_kartu)
    kolom_4.metric("Menang / Kalah", f"{progres.menang} / {progres.kalah}")

    # Kotak panduan yang bisa dibuka/tutup
    with st.expander("Cara bermain"):
        st.markdown(
            "1. **Gacha** kartu memakai koin. Makin langka rarity, makin kecil peluangnya.\n"
            "2. Lihat dan cari kartu di **Koleksi**, minta ringkasan AI kalau bingung.\n"
            "3. Buka **Battle**. Di bagian **Deck** buat satu atau beberapa deck (tiap deck maksimal 6 kartu), susun sendiri atau minta rekomendasi AI. Sebelum bertarung, pilih deck mana yang dipakai.\n"
            "4. Di bagian **Arena**, pilih 3 kartu dan lawan bot easy, medium, atau hard. "
            "Tiap giliran serang atau tukar kartu.\n"
            "5. Di bagian **Ekspor** unduh koleksi, deck, dan laporan battle."
        )
