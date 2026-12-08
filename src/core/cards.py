import re

# Emoji yang mewakili tiap elemen/tipe Pokemon
EMOJI_TIPE = {
    "Fire": "🔥",
    "Water": "💧",
    "Grass": "🌿",
    "Lightning": "⚡",
    "Psychic": "🔮",
    "Fighting": "👊",
    "Darkness": "🌑",
    "Metal": "⚙️",
    "Dragon": "🐉",
    "Fairy": "🧚",
    "Colorless": "⚪",
}

# Warna khas (kode HEX) untuk tiap elemen/tipe Pokemon
WARNA_TIPE = {
    "Fire": "#E8602C",
    "Water": "#3B8FD9",
    "Grass": "#4FA64F",
    "Lightning": "#E6B800",
    "Psychic": "#B05BC4",
    "Fighting": "#A5622E",
    "Darkness": "#4A4A5A",
    "Metal": "#8A97A6",
    "Dragon": "#6B4FD8",
    "Fairy": "#E88CB5",
    "Colorless": "#9AA0A6",
}

# Hanya tingkat kelangkaan (rarity) di daftar ini yang dipakai di dalam game
RARITY_DIIZINKAN = {
    "common",
    "uncommon",
    "rare",
    "legendary",
    "secret rare",
    "hyper rare",
    "mega hyper rare",
}

# Jika ada serangan yang hanya punya teks efek tanpa angka damage, diberi damage bawaan 10
DAMAGE_BAWAAN = 10

# Daftar nama Pokemon legendaris & mitos (supaya kartu Rare ke atas miliknya diberi label 'Legendary')
NAMA_LEGENDARIS = {
    "articuno", "zapdos", "moltres", "mewtwo", "mew",
    "raikou", "entei", "suicune", "lugia", "ho-oh", "celebi",
    "regirock", "regice", "registeel", "latias", "latios", "kyogre", "groudon",
    "rayquaza", "jirachi", "deoxys",
    "uxie", "mesprit", "azelf", "dialga", "palkia", "heatran", "regigigas",
    "giratina", "cresselia", "darkrai", "shaymin", "arceus", "manaphy",
    "cobalion", "terrakion", "virizion", "tornadus", "thundurus", "landorus",
    "reshiram", "zekrom", "kyurem", "keldeo", "meloetta", "genesect",
    "xerneas", "yveltal", "zygarde", "diancie", "hoopa", "volcanion",
    "solgaleo", "lunala", "necrozma", "magearna", "marshadow",
    "zacian", "zamazenta", "eternatus", "calyrex",
    "koraidon", "miraidon",
}

# Lima sudut statistik yang digambarkan di Grafik Radar
SUMBU_RADAR = ["HP", "Damage maks", "Variasi serangan", "Efisiensi energi", "Mobilitas"]


def apakah_rarity_diizinkan(rarity):
    """Mengecek apakah tingkat kelangkaan kartu boleh masuk ke dalam game."""
    teks_bersih = str(rarity or "").strip().lower()
    return teks_bersih in RARITY_DIIZINKAN


def apakah_pokemon_legendaris(nama):
    """Mengecek apakah nama kartu mengandung nama Pokemon legendaris."""
    daftar_kata = re.split(r"[\s']+", nama.lower())
    for kata in daftar_kata:
        if kata in NAMA_LEGENDARIS:
            return True
    return False


def tentukan_rarity_kartu(nama, rarity_asli):
    """
    Menentukan label kelangkaan akhir kartu.
    Jika kartunya adalah Pokemon legendaris dan bukan kartu biasa (Common),
    labelnya dinaikkan menjadi 'Legendary'.
    """
    if not rarity_asli:
        rarity_asli = "Unknown"

    rarity_kecil = rarity_asli.lower()
    bukan_common = "common" not in rarity_kecil
    bukan_tidak_dikenal = rarity_kecil != "unknown"

    if apakah_pokemon_legendaris(nama) and bukan_common and bukan_tidak_dikenal:
        return "Legendary"
    return rarity_asli


def ambil_angka_pertama(teks, nilai_bawaan=0):
    """Mengambil angka pertama dari sebuah teks. Contoh: '30+' menjadi angka 30."""
    hasil_cari = re.search(r"\d+", str(teks or ""))
    if hasil_cari:
        return int(hasil_cari.group())
    return nilai_bawaan


def rapikan_data_kartu(data_mentah):
    """
    Mengubah data kartu mentah dari API menjadi kamus (dictionary) yang rapi.
    Mengembalikan None jika kartu tidak bisa dipakai bertarung (misal bukan Pokemon,
    tidak ada gambar, HP kosong, atau tidak punya jurus serangan).
    """
    # Langkah 1: Saring kartu yang tidak memenuhi syarat
    if data_mentah.get("category") != "Pokemon":
        return None
    if not data_mentah.get("image"):
        return None

    hp = ambil_angka_pertama(data_mentah.get("hp"))
    if hp <= 0 or not data_mentah.get("attacks"):
        return None

    # Langkah 2: Rapikan daftar jurus serangan kartu
    daftar_serangan = []
    for jurus in data_mentah["attacks"]:
        teks_damage = str(jurus.get("damage") or "").strip()
        angka_damage = ambil_angka_pertama(teks_damage)
        biaya_energi = list(jurus.get("cost") or [])

        if angka_damage > 0:
            damage_final = angka_damage
        else:
            damage_final = DAMAGE_BAWAAN

        daftar_serangan.append({
            "name": jurus.get("name", "?"),
            "cost": biaya_energi,
            "energy": len(biaya_energi),
            "damage_text": teks_damage if teks_damage else "-",
            "damage": damage_final,
            "text": jurus.get("effect") or "",
        })

    # Langkah 3: Ambil informasi kelemahan (weakness) jika ada
    kelemahan = None
    if data_mentah.get("weaknesses"):
        kelemahan_pertama = data_mentah["weaknesses"][0]
        pengali = ambil_angka_pertama(kelemahan_pertama.get("value"), nilai_bawaan=2)
        if pengali == 0:
            pengali = 2
        kelemahan = {"type": kelemahan_pertama.get("type"), "mult": pengali}

    # Langkah 4: Ambil informasi ketahanan (resistance) jika ada
    ketahanan = None
    if data_mentah.get("resistances"):
        ketahanan_pertama = data_mentah["resistances"][0]
        pengurang = ambil_angka_pertama(ketahanan_pertama.get("value"), nilai_bawaan=30)
        if pengurang == 0:
            pengurang = 30
        ketahanan = {"type": ketahanan_pertama.get("type"), "value": pengurang}

    # Langkah 5: Cek apakah kelangkaan kartu diizinkan
    nama_kartu = data_mentah.get("name", "?")
    rarity = tentukan_rarity_kartu(nama_kartu, data_mentah.get("rarity"))
    if not apakah_rarity_diizinkan(rarity):
        return None

    # Langkah 6: Susun seluruh data kartu yang sudah bersih
    daftar_tipe = list(data_mentah.get("types") or [])
    if daftar_tipe:
        tipe_utama = daftar_tipe[0]
    else:
        tipe_utama = "Colorless"

    url_gambar = data_mentah.get("image") or "" #ambil URL dari API nanti ada image low / high .png
    info_set = data_mentah.get("set") or {}

    return {
        "id": data_mentah["id"],
        "name": nama_kartu,
        "hp": hp,
        "type": tipe_utama,
        "types": daftar_tipe,
        "rarity": rarity,
        "attacks": daftar_serangan,
        "weakness": kelemahan,
        "resistance": ketahanan,
        "retreat": int(data_mentah.get("retreat") or 0),
        "image": f"{url_gambar}/low.png" if url_gambar else "",
        "image_large": f"{url_gambar}/high.png" if url_gambar else "",
        "set_id": info_set.get("id", ""),
        "set_name": info_set.get("name", ""),
        "number": data_mentah.get("localId", ""),
    }


def cari_damage_tertinggi(kartu):
    """Mencari angka damage paling besar dari semua serangan yang dimiliki 1 kartu."""
    tertinggi = 0
    for jurus in kartu["attacks"]:
        tertinggi = max(tertinggi, jurus["damage"])
    return tertinggi


def hitung_rata_energi(kartu):
    """Menghitung rata-rata jumlah energi yang dibutuhkan oleh serangan kartu ini."""
    total_energi = 0
    for jurus in kartu["attacks"]:
        total_energi = total_energi + jurus["energy"]
    return total_energi / len(kartu["attacks"])


def batasi_nilai_0_sampai_100(angka):
    """Memastikan skor tidak kurang dari 0 dan tidak lebih dari 100."""
    angka = max(angka, 0.0)
    angka = min(angka, 100.0)
    return round(angka, 1)


def hitung_statistik_radar(kartu):

    # Cari efisiensi terbaik (damage dibagi energi) dari semua jurus kartu ini
    efisiensi_terbaik = 0.0
    for jurus in kartu["attacks"]:
        energi = jurus["energy"]
        energi = max(energi, 1)
        efisiensi = jurus["damage"] / energi
        efisiensi_terbaik = max(efisiensi_terbaik, efisiensi)

    damage_tertinggi = cari_damage_tertinggi(kartu)
    jumlah_serangan = len(kartu["attacks"])
    biaya_mundur = kartu["retreat"]

    skor_hp = batasi_nilai_0_sampai_100((kartu["hp"] / 200) * 100)
    skor_damage = batasi_nilai_0_sampai_100((damage_tertinggi / 200) * 100)
    skor_variasi = batasi_nilai_0_sampai_100((jumlah_serangan / 3) * 100)
    skor_efisiensi = batasi_nilai_0_sampai_100((efisiensi_terbaik / 60) * 100)
    skor_mobilitas = batasi_nilai_0_sampai_100(100 - (biaya_mundur * 25))

    return {
        "HP": (skor_hp, str(kartu["hp"])),
        "Damage maks": (skor_damage, str(damage_tertinggi)),
        "Variasi serangan": (skor_variasi, f"{jumlah_serangan} serangan"),
        "Efisiensi energi": (skor_efisiensi, f"{efisiensi_terbaik:.1f} dmg/energi"),
        "Mobilitas": (skor_mobilitas, f"retreat {biaya_mundur}"),
    }


def hitung_skor_kekuatan_kartu(kartu):
    """Menghitung perkiraan kekuatan kartu secara kasar (dipakai Bot dan AI untuk memilih kartu terbaik)."""
    poin_hp = kartu["hp"] * 0.4
    poin_damage = cari_damage_tertinggi(kartu) * 1.2
    potongan_energi = 3 * hitung_rata_energi(kartu)
    return poin_hp + poin_damage - potongan_energi


def hitung_statistik_kumpulan_kartu(daftar_kartu):
    hitung_tipe = {}
    hitung_rarity = {}
    hitung_kelemahan = {}
    total_hp = 0
    total_damage_maks = 0

    for kartu in daftar_kartu:
        tipe = kartu["type"]
        rarity = kartu["rarity"]

        hitung_tipe[tipe] = hitung_tipe.get(tipe, 0) + 1
        hitung_rarity[rarity] = hitung_rarity.get(rarity, 0) + 1

        if kartu["weakness"]:
            tipe_lemah = kartu["weakness"]["type"]
            hitung_kelemahan[tipe_lemah] = hitung_kelemahan.get(tipe_lemah, 0) + 1

        total_hp = total_hp + kartu["hp"]
        total_damage_maks = total_damage_maks + cari_damage_tertinggi(kartu)

    jumlah_kartu = len(daftar_kartu)
    if jumlah_kartu > 0:
        rata_hp = round(total_hp / jumlah_kartu, 1)
        rata_damage = round(total_damage_maks / jumlah_kartu, 1)
    else:
        rata_hp = 0
        rata_damage = 0

    return {
        "jumlah_kartu": jumlah_kartu,
        "jumlah_per_tipe": hitung_tipe,
        "jumlah_per_rarity": hitung_rarity,
        "rata_rata_hp": rata_hp,
        "rata_rata_damage_maks": rata_damage,
        "kelemahan_tim": hitung_kelemahan,
    }


def ringkas_kartu_untuk_ai(kartu):
    daftar_serangan = []
    for jurus in kartu["attacks"]:
        daftar_serangan.append({
            "nama": jurus["name"],
            "damage": jurus["damage"],
            "energi": jurus["energy"],
            "efek": jurus["text"][:80],
        })

    return {
        "id": kartu["id"],
        "nama": kartu["name"],
        "tipe": kartu["type"],
        "hp": kartu["hp"],
        "rarity": kartu["rarity"],
        "serangan": daftar_serangan,
        "weakness": kartu["weakness"],
        "resistance": kartu["resistance"],
        "retreat": kartu["retreat"],
    }