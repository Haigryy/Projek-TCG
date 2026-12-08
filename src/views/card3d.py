"""
Ini buat kartu bisa digeser geser 3d gitu lah
"""
import base64
import json
import tempfile
from pathlib import Path

import streamlit as st

from theme import FOLDER_ASET, ambil_ikon_untuk_html

FILE_BELAKANG_KARTU = FOLDER_ASET / "card_back.png"

# Kode tampilan (HTML + CSS + JavaScript) untuk animasi kartu 3D
TEMPLATE_KARTU_3D = """
<style>
  * { box-sizing: border-box; }
  html, body { margin: 0; background: transparent; font-family: "Source Sans Pro", sans-serif; }

  #pembungkus {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    padding-top: 6px;
    user-select: none;
  }

  /* Panggung 3D tempat kartu berputar */
  #panggung {
    perspective: 1100px;
    width: 260px;
    height: 358px;
    touch-action: none;
    cursor: grab;
  }
  #panggung.sedang-geser { cursor: grabbing; }

  /* Badan kartu yang memiliki 2 sisi (depan dan belakang) */
  #kartu {
    position: relative;
    width: 100%;
    height: 100%;
    transform-style: preserve-3d;
    will-change: transform;
  }

  .sisi {
    position: absolute;
    inset: 0;
    border-radius: 14px;
    overflow: hidden;
    backface-visibility: hidden;
    -webkit-backface-visibility: hidden;
  }

  #sisi-depan img {
    width: 100%;
    height: 100%;
    display: block;
    pointer-events: none;
    -webkit-user-drag: none;
  }

  /* Lapisan kilau cahaya di atas gambar depan */
  #kilau {
    position: absolute;
    inset: 0;
    pointer-events: none;
    mix-blend-mode: soft-light;
    opacity: .75;
  }

  /* Desain sisi belakang bawaan (biru gradasi dengan garis tepi kuning) */
  #sisi-belakang {
    transform: rotateY(180deg);
    border: 6px solid #FFCB05;
    border-radius: 16px;
    background: radial-gradient(circle at 50% 45%, #5b73ff 0%, #3B4CCA 45%, #0A1A6B 100%);
  }
  #sisi-belakang .logo {
    position: absolute;
    top: 50%;
    left: 50%;
    width: 62%;
    transform: translate(-50%, -50%);
    border-radius: 50%;
    pointer-events: none;
    box-shadow: 0 0 0 5px rgba(255,255,255,.85);
  }
  #sisi-belakang.custom { border: 0; background: none; }
  #sisi-belakang.custom img { width: 100%; height: 100%; display: block; pointer-events: none; }

  /* Bayangan lembut di bawah kartu */
  #bayangan {
    width: 200px;
    height: 16px;
    border-radius: 50%;
    background: rgba(10, 26, 107, .25);
    filter: blur(8px);
    margin-top: -2px;
  }

  .baris-tombol { display: flex; gap: 8px; }
  button {
    font: 700 14px "Source Sans Pro", sans-serif;
    padding: 7px 16px;
    border-radius: 10px;
    cursor: pointer;
    border: 2px solid #0A1A6B;
    background: #3B4CCA;
    color: #fff;
  }
  button.merah { background: #EE1515; }
  button:hover { color: #FFCB05; }
  #petunjuk { font-size: 12px; color: #5a6399; }
</style>

<div id="pembungkus">
  <div id="panggung">
    <div id="kartu">
      <div class="sisi" id="sisi-depan">
        <img id="gambar-depan" alt="kartu">
        <div id="kilau"></div>
      </div>
      <div class="sisi __KELAS_BELAKANG__" id="sisi-belakang">__ISI_BELAKANG__</div>
    </div>
  </div>
  <div id="bayangan"></div>
  <div class="baris-tombol">
    <button class="merah" id="tombol-balik">🔄 Balik kartu</button>
    <button id="tombol-reset">Reset</button>
  </div>
  <div id="petunjuk">Geser kartu untuk memutar</div>
</div>

<script>
  // Pasang gambar depan kartu dari Python
  const URL_GAMBAR_DEPAN = __URL_DEPAN__;
  document.getElementById("gambar-depan").src = URL_GAMBAR_DEPAN;

  // Ambil elemen-elemen layar yang akan digerakkan
  const panggung = document.getElementById("panggung");
  const kartu = document.getElementById("kartu");
  const kilau = document.getElementById("kilau");

  // Variabel posisi dan gerakan kartu
  let sudutKiriKanan = 0;        // Putaran horizontal (derajat)
  let sudutAtasBawah = 0;        // Kemiringan vertikal (derajat)
  let kecepatanPutar = 0;        // Sisa tenaga putaran saat dilepas (efek licin)
  let sedangDigeser = false;     // Apakah mouse/jari sedang menekan kartu
  let posisiMouseXTerakhir = 0;  // Posisi X mouse sebelumnya
  let posisiMouseYTerakhir = 0;  // Posisi Y mouse sebelumnya
  let sudutTujuan = null;        // Sudut tujuan otomatis (saat klik Balik / Reset)

  // Fungsi untuk menggambar posisi kartu dan arah pantulan cahaya
  function gambarUlangKartu() {
    kartu.style.transform =
      "rotateX(" + sudutAtasBawah.toFixed(2) + "deg) " +
      "rotateY(" + sudutKiriKanan.toFixed(2) + "deg)";

    const posisiKilauX = 50 + Math.sin(sudutKiriKanan * Math.PI / 180) * 60;
    const posisiKilauY = 50 - sudutAtasBawah * 1.5;

    kilau.style.background =
      "radial-gradient(circle at " + posisiKilauX + "% " + posisiKilauY +
      "%, rgba(255,255,255,.95) 0%, rgba(255,230,120,.35) 28%, rgba(0,0,0,0) 60%)";
  }

  // Perulangan animasi halus 60 kali per detik
  function jalankanAnimasi() {
    if (!sedangDigeser) {
      if (sudutTujuan !== null) {
        // Bergerak perlahan menuju sudut tujuan (Balik / Reset)
        sudutKiriKanan += (sudutTujuan - sudutKiriKanan) * 0.14;
        sudutAtasBawah *= 0.85;
        if (Math.abs(sudutTujuan - sudutKiriKanan) < 0.4) {
          sudutKiriKanan = sudutTujuan;
          sudutTujuan = null;
        }
      } else {
        // Melambat pelan-pelan setelah kartu dilepas
        sudutKiriKanan += kecepatanPutar;
        kecepatanPutar *= 0.94;
        if (Math.abs(kecepatanPutar) < 0.02) kecepatanPutar = 0;

        // Kemiringan atas-bawah kembali rata perlahan
        sudutAtasBawah *= 0.92;
        if (Math.abs(sudutAtasBawah) < 0.05) sudutAtasBawah = 0;
      }
    }
    gambarUlangKartu();
    requestAnimationFrame(jalankanAnimasi);
  }

  // Saat pengguna mulai menyentuh/menekan kartu
  panggung.addEventListener("pointerdown", function(acara) {
    sedangDigeser = true;
    sudutTujuan = null;
    kecepatanPutar = 0;
    posisiMouseXTerakhir = acara.clientX;
    posisiMouseYTerakhir = acara.clientY;
    panggung.classList.add("sedang-geser");
    panggung.setPointerCapture(acara.pointerId);
  });

  // Saat pengguna menggeser mouse/jari
  panggung.addEventListener("pointermove", function(acara) {
    if (!sedangDigeser) return;

    const geserX = acara.clientX - posisiMouseXTerakhir;
    const geserY = acara.clientY - posisiMouseYTerakhir;
    posisiMouseXTerakhir = acara.clientX;
    posisiMouseYTerakhir = acara.clientY;

    sudutKiriKanan += geserX * 0.7;
    kecepatanPutar = geserX * 0.7;

    // Batasi kemiringan atas-bawah maksimal 35 derajat agar tetap nyaman dilihat
    const sudutBaruAtasBawah = sudutAtasBawah - geserY * 0.4;
    sudutAtasBawah = Math.max(-35, Math.min(35, sudutBaruAtasBawah));
  });

  // Saat pengguna melepas klik/sentuhan
  function selesaiGeser() {
    sedangDigeser = false;
    panggung.classList.remove("sedang-geser");
  }
  panggung.addEventListener("pointerup", selesaiGeser);
  panggung.addEventListener("pointercancel", selesaiGeser);

  // Tombol Balik kartu: putar 180 derajat ke sisi sebaliknya
  document.getElementById("tombol-balik").onclick = function() {
    kecepatanPutar = 0;
    sudutTujuan = (Math.round(sudutKiriKanan / 180) + 1) * 180;
  };

  // Tombol Reset: kembalikan kartu menghadap lurus ke depan
  document.getElementById("tombol-reset").onclick = function() {
    kecepatanPutar = 0;
    sudutTujuan = Math.round(sudutKiriKanan / 360) * 360;
  };

  jalankanAnimasi();
</script>
"""


def siapkan_html_sisi_belakang():
    """Menyiapkan tampilan sisi belakang kartu (gambar custom jika ada, atau logo bawaan)."""
    if FILE_BELAKANG_KARTU.exists():
        data_gambar = FILE_BELAKANG_KARTU.read_bytes()
        teks_base64 = base64.b64encode(data_gambar).decode()
        return f'<img src="data:image/png;base64,{teks_base64}">', "custom"

    ikon_html = ambil_ikon_untuk_html()
    return f'<img class="logo" src="{ikon_html}">', ""


def tampilkan_kartu_3d(url_gambar_depan, tinggi=500):
    """Menampilkan komponen kartu 3D interaktif ke halaman Streamlit."""
    html_belakang, kelas_belakang = siapkan_html_sisi_belakang()
    url_aman = json.dumps(url_gambar_depan).replace("</", "<\\/")

    html_siap = TEMPLATE_KARTU_3D
    html_siap = html_siap.replace("__KELAS_BELAKANG__", kelas_belakang)
    html_siap = html_siap.replace("__ISI_BELAKANG__", html_belakang)
    html_siap = html_siap.replace("__URL_DEPAN__", url_aman)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", delete=False, encoding="utf-8"
    ) as berkas_html:
        berkas_html.write(html_siap)
        st.iframe(Path(berkas_html.name), height=tinggi)
