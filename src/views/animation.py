from html import escape

import streamlit as st

from core.cards import EMOJI_TIPE
from core.gacha import ambil_peringkat_rarity

# Warna cahaya bingkai dari yang paling umum (abu-abu) sampai paling langka (pink)
WARNA_BERDASARKAN_PERINGKAT = [
    "#7d7d7d",  # Peringkat 0: Common (abu-abu)
    "#3fa34d",  # Peringkat 1: Uncommon (hijau)
    "#2f80ed",  # Peringkat 2: Rare (biru)
    "#a335ee",  # Peringkat 3: Holo / Promo (ungu)
    "#e8338a",  # Peringkat 4: Ultra / EX (pink terang)
    "#e8338a",  # Peringkat 5: Secret / Hyper Rare (pink terang)
]
WARNA_LEGENDARY = "#ffb300"  # Warna emas khusus untuk kartu Legendary

KODE_CSS_ANIMASI = """
<style>
/* Gambar bola Pokeball merah-putih yang bergoyang */
.pokeball {
  width: 140px;
  height: 140px;
  border-radius: 50%;
  border: 6px solid #222;
  margin: 30px auto;
  position: relative;
  background: linear-gradient(to bottom, #e3350d 0 46%, #222 46% 54%, #fff 54% 100%);
  animation: goyang-bola .45s ease-in-out infinite;
}
.pokeball::after {
  content: "";
  position: absolute;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #fff;
  border: 6px solid #222;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
}
@keyframes goyang-bola {
  0%, 100% { transform: rotate(0); }
  25% { transform: rotate(-20deg); }
  75% { transform: rotate(20deg); }
}

/* Wadah baris untuk kartu-kartu hasil gacha */
.gacha-row {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 14px;
  margin: 10px 0;
}
.gacha-caption {
  text-align: center;
  opacity: .8;
}

/* Efek kartu muncul membesar dan berputar */
.reveal {
  animation: muncul-kartu .8s cubic-bezier(.2, 1.6, .4, 1) both;
}
@keyframes muncul-kartu {
  0% { transform: scale(0) rotate(-40deg); opacity: 0; filter: brightness(6); }
  100% { transform: scale(1) rotate(0); opacity: 1; filter: none; }
}

/* Kotak kartu hasil gacha */
.tcg-card {
  width: 150px;
  padding: 10px;
  border-radius: 6px;
  text-align: center;
  border: 3px solid var(--warna-cahaya);
  box-shadow: 0 0 22px var(--warna-cahaya);
}
.tcg-card img { width: 120px; border-radius: 6px; }
.tcg-card .placeholder { font-size: 48px; padding: 30px 0; }
.tcg-card .name { font-weight: 700; margin-top: 6px; }
.tcg-card .badge {
  display: inline-block;
  padding: 1px 10px;
  border-radius: 10px;
  color: #fff;
  background: var(--warna-cahaya);
  font-size: 12px;
  font-weight: 700;
}
.tcg-card .new { font-size: 12px; margin-top: 4px; }
</style>
"""


def pasang_css_animasi_gacha():
    """Memasang aturan animasi CSS ke halaman Gacha."""
    st.markdown(KODE_CSS_ANIMASI, unsafe_allow_html=True)


def ambil_warna_rarity(rarity):
    """Menentukan warna cahaya bingkai kartu sesuai tingkat kelangkaannya."""
    if rarity == "Legendary":
        return WARNA_LEGENDARY

    peringkat = ambil_peringkat_rarity(rarity)
    batas_akhir = len(WARNA_BERDASARKAN_PERINGKAT) - 1
    if peringkat > batas_akhir:
        peringkat = batas_akhir

    return WARNA_BERDASARKAN_PERINGKAT[peringkat]


def buat_html_pokeball():
    """Mengembalikan kode HTML Pokeball bergoyang dengan teks keterangan."""
    return '<div class="pokeball"></div><p class="gacha-caption">Pokeball bergoyang...</p>'


def buat_html_satu_kartu(kartu, apakah_baru, pakai_animasi, jeda_detik):
    """Membuat tampilan HTML untuk 1 kartu hasil gacha."""
    warna = ambil_warna_rarity(kartu["rarity"])

    if pakai_animasi:
        kelas_css = "tcg-card reveal"
    else:
        kelas_css = "tcg-card"

    gaya = f"--warna-cahaya:{warna};animation-delay:{jeda_detik:.2f}s"

    if kartu["image"]:
        bagian_gambar = f'<img src="{kartu["image"]}">'
    else:
        emoji = EMOJI_TIPE.get(kartu["type"], "")
        bagian_gambar = f'<div class="placeholder">{emoji}</div>'

    if apakah_baru:
        label_status = "🆕 Kartu baru!"
    else:
        label_status = "Duplikat"

    return (
        f'<div class="{kelas_css}" style="{gaya}">'
        f'{bagian_gambar}'
        f'<div class="name">{escape(kartu["name"])}</div>'
        f'<span class="badge">{escape(kartu["rarity"])}</span>'
        f'<div class="new">{label_status}</div>'
        f'</div>'
    )


def buat_html_hasil_gacha(daftar_hasil, pakai_animasi=True):
    """
    Menggabungkan semua kartu hasil gacha ke dalam 1 baris tampilan.
    Tiap kartu diberi jeda 0,25 detik agar muncul satu per satu dengan dramatis.
    """
    kumpulan_html = []

    for urutan in range(len(daftar_hasil)):
        kartu, apakah_baru = daftar_hasil[urutan]
        jeda = urutan * 0.25
        html_kartu = buat_html_satu_kartu(kartu, apakah_baru, pakai_animasi, jeda)
        kumpulan_html.append(html_kartu)

    isi_baris = "".join(kumpulan_html)
    return f'<div class="gacha-row">{isi_baris}</div>'