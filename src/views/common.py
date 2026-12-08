import streamlit as st

from core.api import muat_semua_kartu
from core.cards import EMOJI_TIPE, WARNA_TIPE
from core.state import BATAS_KARTU_DECK


class DataAplikasi:
    def __init__(self, katalog_kartu, progres, catatan, lokasi_simpan):
        self.katalog_kartu = katalog_kartu
        self.progres = progres
        self.catatan = catatan
        self.lokasi_simpan = lokasi_simpan

    def simpan_progres(self):
        """Menyimpan perubahan terbaru (koin, kartu, deck) ke file di komputer."""
        self.progres.simpan_ke_file(self.lokasi_simpan)

    def ambil_kartu_dimiliki(self):
        """Mengembalikan daftar lengkap kartu yang dimiliki oleh pemain saat ini."""
        daftar_milik = []
        for id_kartu in self.progres.koleksi:
            if id_kartu in self.katalog_kartu:
                daftar_milik.append(self.katalog_kartu[id_kartu])
        return daftar_milik


@st.cache_resource
def gudang_memori_kartu():
    """Menyimpan katalog kartu di memori agar tidak perlu dibaca ulang setiap ganti halaman."""
    return {}


def muat_katalog_kartu():
    """Memuat seluruh kartu 1 kali saja sambil menampilkan batang kemajuan (progress bar)."""
    gudang = gudang_memori_kartu()

    if "kartu" not in gudang:
        batang_progres = st.progress(
            0.0,
            text="Memuat data kartu (set baru diambil sekali, berikutnya dari cache)...",
        )

        def perbarui_batang(selesai, total, label):
            if total > 0:
                pecahan = min(selesai / total, 0.99)
            else:
                pecahan = 0.0
            batang_progres.progress(pecahan, text=f"Memuat data kartu: {label}")

        try:
            katalog, catatan = muat_semua_kartu(perbarui_batang)
            gudang["kartu"] = katalog
            gudang["catatan"] = catatan
        finally:
            batang_progres.empty()

    return gudang["kartu"], gudang["catatan"]


def simpan_pesan_kilat(jenis, teks):
    st.session_state["pesan_kilat"] = (jenis, teks)


def tampilkan_pesan_kilat():
    """Menampilkan pesan singkat yang disimpan sebelumnya (hanya sekali), lalu menghapusnya."""
    pesan = st.session_state.pop("pesan_kilat", None)
    if pesan is None:
        return
    jenis, teks = pesan
    if jenis == "success":
        st.success(teks)
    elif jenis == "error":
        st.error(teks)
    else:
        st.warning(teks)


def ganti_deck_aktif_dari_pilihan(data_app, kunci):
    """Dipanggil otomatis saat pemain memilih deck lain di kotak pilihan deck."""
    nama_dipilih = st.session_state.get(kunci)
    if data_app.progres.pilih_deck_aktif(nama_dipilih):
        data_app.simpan_progres()


def tampilkan_pemilih_deck(data_app, kunci, label="Deck"):
    progres = data_app.progres

    def format_nama_deck(nama):
        jumlah = len(progres.decks[nama])
        return f"{nama} ({jumlah}/{BATAS_KARTU_DECK} kartu)"

    # Selaraskan kotak pilihan dengan deck aktif (bisa berubah dari halaman lain)
    st.session_state[kunci] = progres.deck_aktif

    st.selectbox(
        label,
        progres.daftar_nama_deck(),
        key=kunci,
        format_func=format_nama_deck,
        on_change=ganti_deck_aktif_dari_pilihan,
        args=(data_app, kunci),
    )
    return progres.deck_aktif


def hitung_perbandingan_tipe(data_app):
    """Menghitung jumlah kartu per tipe untuk dibandingkan di grafik batang (Koleksi vs Deck)."""
    hasil = {"Koleksi": {}, "Deck": {}}

    # Hitung dari semua koleksi pemain (termasuk duplikat)
    for id_kartu, jumlah in data_app.progres.koleksi.items():
        if id_kartu in data_app.katalog_kartu:
            tipe = data_app.katalog_kartu[id_kartu]["type"]
            hasil["Koleksi"][tipe] = hasil["Koleksi"].get(tipe, 0) + jumlah

    # Hitung dari kartu yang dipasang di Deck
    for id_kartu in data_app.progres.deck:
        if id_kartu in data_app.katalog_kartu:
            tipe = data_app.katalog_kartu[id_kartu]["type"]
            hasil["Deck"][tipe] = hasil["Deck"].get(tipe, 0) + 1

    return hasil


def tampilkan_grafik(grafik):
    """Menampilkan grafik Plotly selebar ruang yang tersedia."""
    st.plotly_chart(grafik, width="stretch")


def tampilkan_tabel(data):
    """Menampilkan tabel data yang bersih tanpa kolom nomor indeks di kiri."""
    st.dataframe(data, width="stretch", hide_index=True)


def tampilkan_kotak_kartu(kartu, jumlah=None, lebar=160):
    """Menampilkan 1 kotak kartu lengkap dengan gambar, nama, tipe, HP, dan kelangkaannya."""
    if kartu["image"]:
        st.image(kartu["image"], width=lebar)
    else:
        # Jika gambar tidak tersedia, tampilkan kotak berwarna dengan emoji tipe
        warna = WARNA_TIPE.get(kartu["type"], "#9AA0A6")
        emoji = EMOJI_TIPE.get(kartu["type"], "")
        tinggi = int(lebar * 1.1)
        ukuran_ikon = lebar // 3
        st.markdown(
            f'<div style="width:{lebar}px;height:{tinggi}px;border-radius:10px;'
            f'background:{warna};display:flex;align-items:center;justify-content:center;'
            f'font-size:{ukuran_ikon}px;">{emoji}</div>',
            unsafe_allow_html=True,
        )

    # Di Koleksi: jumlah salinan yang dimiliki ditampilkan di samping nama, mis. "Cleffa (2x)"
    if jumlah is not None:
        teks_jumlah = f" ({jumlah}x)"
    else:
        teks_jumlah = ""

    st.markdown(f"**{kartu['name']}**{teks_jumlah}")

    emoji_tipe = EMOJI_TIPE.get(kartu["type"], "")
    st.caption(f"{emoji_tipe} {kartu['type']} · HP {kartu['hp']} · {kartu['rarity']}")


def buat_teks_detail_serangan(kartu):
    """Menyusun teks daftar jurus, weakness, resistance, dan biaya mundur (retreat) 1 kartu."""
    daftar_baris = []

    for jurus in kartu["attacks"]:
        daftar_baris.append(
            f"- **{jurus['name']}** — damage {jurus['damage_text']} · energi {jurus['energy']}"
        )

    weak = kartu["weakness"]
    if weak:
        teks_weak = f"{weak['type']} ×{weak['mult']}"
    else:
        teks_weak = "-"

    resist = kartu["resistance"]
    if resist:
        teks_resist = f"{resist['type']} −{resist['value']}"
    else:
        teks_resist = "-"

    daftar_baris.append(f"- Weakness: {teks_weak}")
    daftar_baris.append(f"- Resistance: {teks_resist}")
    daftar_baris.append(f"- Retreat cost: {kartu['retreat']}")

    return "\n".join(daftar_baris)


def tampilkan_tombol_ai(teks_tombol, kunci_cache, fungsi_tanya, data_dikirim, kunci_tombol):
    """
    Menampilkan tombol untuk meminta penjelasan dari AI.
    Jawaban AI disimpan sementara di memori sesi supaya tidak perlu bertanya ulang tiap klik.
    """
    if "cache_jawaban_ai" not in st.session_state:
        st.session_state["cache_jawaban_ai"] = {}
    cache_ai = st.session_state["cache_jawaban_ai"]

    if st.button(teks_tombol, key=kunci_tombol):
        cache_ai[kunci_cache] = fungsi_tanya(data_dikirim)

    if kunci_cache in cache_ai:
        st.info(cache_ai[kunci_cache])
