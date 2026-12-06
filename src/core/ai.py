"""
buat ai lokal nantinya
"""
import json
import re

import requests

from .algoritma import urutkan_merge_sort
from .cards import (
    cari_damage_tertinggi,
    hitung_skor_kekuatan_kartu,
    hitung_statistik_kumpulan_kartu,
    ringkas_kartu_untuk_ai,
)
from .config import ambil_pengaturan_ai

# Aturan peran (prompt sistem) agar AI selalu ramah, singkat, dan tidak mengarang angka
ATURAN_PELATIH_AI = (
    "Kamu adalah pelatih kartu TCG untuk pemain pemula. Jawab dalam Bahasa Indonesia yang "
    "sederhana, ringkas, dan ramah. Gunakan HANYA data yang diberikan; jangan mengarang kartu, "
    "angka, atau aturan. Aturan game ini: tiap pihak membawa 3 kartu dan bergiliran; damage = "
    "angka damage serangan, dikali multiplier weakness lawan jika tipe sama, dikurangi nilai "
    "resistance lawan jika tipe sama; menukar kartu memakai satu giliran; pemenang adalah pihak "
    "yang kartu lawannya habis lebih dulu."
)


class ErrorAI(Exception):
    """Pesan error jika server AI belum jalan, kunci salah, atau jawaban AI rusak."""


def apakah_ai_siap():
    """Mengecek apakah API Key dan alamat server AI sudah terisi di file .env."""
    pengaturan = ambil_pengaturan_ai()
    return bool(pengaturan["api_key"] and pengaturan["base_url"])


def uji_koneksi_ai(base_url, api_key, timeout=20):
    """Menguji apakah server AI bisa dihubungi dengan URL dan kunci API yang diberikan.

    Mengembalikan True jika berhasil, atau raises ErrorAI jika gagal.
    """
    base_url = (base_url or "").strip().rstrip("/")
    api_key = (api_key or "").strip()
    if not base_url or not api_key:
        raise ErrorAI("URL server AI dan kunci API belum diisi.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    try:
        alamat = f"{base_url}/models"
        respon = requests.get(alamat, headers=headers, timeout=timeout)
        respon.raise_for_status()
        return True
    except requests.exceptions.SSLError as error:
        raise ErrorAI(
            "Koneksi aman (SSL) gagal ke " + base_url + ". "
            "Pastikan URL Cloudflare benar dan server Unsloth menggunakan HTTPS yang valid."
        ) from error
    except requests.exceptions.ConnectionError as error:
        raise ErrorAI(
            "Tidak bisa terhubung ke " + base_url + ". "
            "Pastikan server Unsloth sudah berjalan dan URL Cloudflare masih aktif."
        ) from error
    except requests.Timeout as error:
        raise ErrorAI("Unsloth tidak menjawab tepat waktu. Periksa kembali URL dan jaringan.") from error
    except requests.RequestException as error:
        raise ErrorAI(
            "Gagal menghubungi Unsloth di " + base_url + ": " + str(error)
        ) from error


def buat_header_ai(pengaturan):
    """Membuat surat izin akses (header HTTP) untuk dikirim ke server AI."""
    return {
        "Authorization": f"Bearer {pengaturan['api_key']}",
        "Content-Type": "application/json",
    }


def cari_nama_model_ai(pengaturan):
    """Mengambil nama model AI dari .env, atau otomatis meminta daftar model dari server."""
    if pengaturan["model"]:
        return pengaturan["model"]

    try:
        alamat = f"{pengaturan['base_url']}/models"
        respon = requests.get(alamat, headers=buat_header_ai(pengaturan), timeout=10)
        respon.raise_for_status()
        daftar_model = respon.json()["data"]
        return daftar_model[0]["id"]
    except (requests.RequestException, ValueError, KeyError, IndexError) as error:
        raise ErrorAI("Nama model tidak ditemukan. Isi AI_MODEL di file .env.") from error


def kirim_pesan_ke_ai(daftar_pesan, kreativitas=0.4, batas_panjang_kata=700):
    """Mengirim daftar percakapan ke server AI lokal dan mengembalikan teks jawabannya."""
    pengaturan = ambil_pengaturan_ai()
    if not pengaturan["api_key"] or not pengaturan["base_url"]:
        raise ErrorAI("AI_API_KEY dan AI_BASE_URL belum diisi di file .env.")

    data_kirim = {
        "model": cari_nama_model_ai(pengaturan),
        "messages": daftar_pesan,
        "temperature": kreativitas,
        "max_tokens": batas_panjang_kata,
    }

    # Coba endpoint chat yang umum digunakan oleh server Unsloth / vLLM
    daftar_endpoint = [
        pengaturan["base_url"] + "/v1/chat/completions",
        pengaturan["base_url"] + "/chat/completions",
    ]

    respon = None
    alamat_terakhir = None
    for alamat in daftar_endpoint:
        alamat_terakhir = alamat
        try:
            respon = requests.post(
                alamat,
                headers=buat_header_ai(pengaturan),
                json=data_kirim,
                timeout=pengaturan["timeout"],
            )
            # Jika berhasil (status 2xx), hentikan mencoba endpoint lain
            if respon.status_code < 400:
                break
        except requests.Timeout:
            continue
        except requests.RequestException:
            continue

    if respon is None:
        raise ErrorAI(
            "Tidak bisa terhubung ke Unsloth di " + pengaturan["base_url"] + ". "
            "Pastikan Unsloth sudah berjalan."
        )

    # Tangani error berdasarkan respons dari endpoint terakhir yang dicoba
    if respon.status_code in (401, 403):
        raise ErrorAI("API key Unsloth ditolak. Periksa AI_API_KEY.")
    if respon.status_code >= 400:
        raise ErrorAI(
            "Unsloth error " + str(respon.status_code) + ": " + respon.text[:200]
        )

    try:
        teks_mentah = respon.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise ErrorAI("Format jawaban Unsloth tidak dikenali.") from error

    # Bersihkan teks berpikir internal <think>...</think> jika model AI mengeluarkannya
    teks_bersih = re.sub(r"<think>.*?</think>", "", teks_mentah or "", flags=re.DOTALL).strip()
    if not teks_bersih:
        raise ErrorAI("AI mengembalikan jawaban kosong.")

    return teks_bersih


def tanya_pelatih_ai(pertanyaan, kreativitas=0.4, batas_panjang_kata=700):
    """Cara praktis mengirim 1 pertanyaan ke AI dengan peran Pelatih TCG."""
    daftar_pesan = [
        {"role": "system", "content": ATURAN_PELATIH_AI},
        {"role": "user", "content": pertanyaan},
    ]
    return kirim_pesan_ke_ai(
        daftar_pesan,
        kreativitas=kreativitas,
        batas_panjang_kata=batas_panjang_kata,
    )


def ambil_json_dari_teks(teks):
    """Mencari dan membaca potongan JSON di dalam jawaban teks AI."""
    blok_kode = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", teks, flags=re.DOTALL)
    if blok_kode:
        teks_json = blok_kode.group(1)
    else:
        posisi_awal = teks.find("{")
        posisi_akhir = teks.rfind("}")
        if posisi_awal == -1 or posisi_akhir <= posisi_awal:
            raise ErrorAI("Jawaban AI bukan JSON.")
        teks_json = teks[posisi_awal : posisi_akhir + 1]

    try:
        data = json.loads(teks_json)
    except ValueError as error:
        raise ErrorAI("JSON dari AI rusak.") from error

    if not isinstance(data, dict):
        raise ErrorAI("JSON dari AI bukan objek.")
    return data


def ubah_ke_teks_json(data):
    """Mengubah data Python menjadi teks JSON agar bisa dibaca oleh AI."""
    return json.dumps(data, ensure_ascii=False)


def ringkas_satu_kartu(kartu):
    """Meminta AI menjelaskan peran, kekuatan, kelemahan, dan tips memakai 1 kartu."""
    data_kartu = ubah_ke_teks_json(ringkas_kartu_untuk_ai(kartu))
    pertanyaan = (
        f"Data kartu (JSON):\n{data_kartu}\n\n"
        "Buat ringkasan untuk pemain pemula dengan 4 poin singkat: Peran kartu, Kekuatan, "
        "Kelemahan (hubungkan dengan weakness/resistance/biaya energi), dan Tips memakainya. "
        "Maksimal 120 kata."
    )
    return tanya_pelatih_ai(pertanyaan)


def ringkas_isi_deck(daftar_kartu):
    """Meminta AI menganalisis kekuatan, kelemahan, dan saran perbaikan sebuah deck."""
    daftar_ringkas = []
    for kartu in daftar_kartu:
        daftar_ringkas.append(ringkas_kartu_untuk_ai(kartu))

    data_deck = {
        "statistik_deck": hitung_statistik_kumpulan_kartu(daftar_kartu),
        "kartu": daftar_ringkas,
    }
    pertanyaan = (
        f"Data deck (JSON, statistik dihitung oleh aplikasi):\n{ubah_ke_teks_json(data_deck)}\n\n"
        "Ringkas deck ini: gaya main, kekuatan utama, kelemahan (mis. tipe lawan yang "
        "berbahaya karena weakness yang menumpuk), dan 2 saran perbaikan. Maksimal 150 kata."
    )
    return tanya_pelatih_ai(pertanyaan)


def rekomendasikan_deck(kartu_dimiliki, ukuran_deck=6):
    """
    Meminta AI memilihkan susunan deck terbaik dari koleksi pemain.
    Mengembalikan: {"ids": [daftar_id_kartu], "reason": "penjelasan alasan"}
    """
    if not kartu_dimiliki:
        raise ValueError("Koleksi kosong.")

    jumlah_dipilih = min(ukuran_deck, len(kartu_dimiliki))

    # Ambil maksimal 20 kartu terkuat dulu supaya pesan ke AI tidak terlalu panjang
    kandidat = urutkan_merge_sort(
        kartu_dimiliki,
        fungsi_ambil_nilai=hitung_skor_kekuatan_kartu,
        dari_terbesar=True,
    )[:20]

    daftar_id_sah = set()
    daftar_kandidat_ai = []
    for kartu in kandidat:
        daftar_id_sah.add(kartu["id"])
        ringkasan = ringkas_kartu_untuk_ai(kartu)
        ringkasan["damage_maks"] = cari_damage_tertinggi(kartu)
        daftar_kandidat_ai.append(ringkasan)

    data_koleksi = {
        "statistik_koleksi": hitung_statistik_kumpulan_kartu(kartu_dimiliki),
        "ukuran_deck": jumlah_dipilih,
        "kandidat": daftar_kandidat_ai,
    }
    pertanyaan = (
        f"Data koleksi pemain (JSON, statistik dihitung oleh aplikasi):\n{ubah_ke_teks_json(data_koleksi)}\n\n"
        f"Pilih tepat {jumlah_dipilih} kartu BERBEDA dari 'kandidat' untuk dijadikan deck. Utamakan "
        "keseimbangan tipe, HP dan damage yang baik, serta hindari menumpuk weakness yang sama. "
        'Balas HANYA JSON: {"deck_ids": ["id1", ...], "alasan": "penjelasan singkat untuk pemula, '
        'sebut nama kartu dan angkanya"}'
    )

    teks_jawaban = tanya_pelatih_ai(pertanyaan, kreativitas=0.3, batas_panjang_kata=700)
    hasil_json = ambil_json_dari_teks(teks_jawaban)

    # Saring hanya ID kartu yang benar-benar ada di koleksi dan tidak kembar
    daftar_id_terpilih = []
    for id_kartu in hasil_json.get("deck_ids", []):
        if id_kartu in daftar_id_sah and id_kartu not in daftar_id_terpilih:
            daftar_id_terpilih.append(id_kartu)

    if not daftar_id_terpilih:
        raise ErrorAI("AI tidak memilih kartu yang valid dari koleksimu.")

    alasan = str(hasil_json.get("alasan", "")).strip()
    return {
        "ids": daftar_id_terpilih[:jumlah_dipilih],
        "reason": alasan,
    }
