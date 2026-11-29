from .algoritma import kocok_acak_fisher_yates, urutkan_merge_sort
from .battle import cari_pihak_lawan, hitung_damage_serangan
from .cards import hitung_skor_kekuatan_kartu
from .gacha import ambil_peringkat_rarity

TINGKAT_KESULITAN = ("easy", "medium", "hard")

# Anggaran kekuatan Bot = total skor kekuatan tim pemain x pengali ini.
# Angka ini hasil simulasi ribuan pertarungan memakai kartu asli di data/cache, dengan pemain
# yang selalu memakai serangan terbaik. Targetnya: pemain menang ±70-75% (easy), ±50-55% (medium),
# ±35-40% (hard). Kalau set kartu di CARD_SETS berubah, jalankan ulang tools/simulasi_bot.py.
PENGALI_ANGGARAN_BOT = {
    "easy": 1.05,
    "medium": 1.04,
    "hard": 1.21,
}

# Peluang Bot salah langkah (asal pilih serangan) di setiap gilirannya.
PELUANG_SALAH_LANGKAH = {
    "easy": 1.0,
    "medium": 0.20,
    "hard": 0.08,
}

# Untuk tiap slot tim, Bot mengintip sekian kartu acak lalu memilih yang
# skornya paling dekat dengan jatah anggaran slot itu.
JUMLAH_KARTU_DIINTIP_PER_SLOT = 15


def cari_serangan_terkuat(kartu_penyerang, kartu_target):
    """Mencari nomor jurus dan angka damage paling besar terhadap kartu target."""
    nomor_terbaik = 0
    damage_terbaik = -1

    daftar_serangan = kartu_penyerang["attacks"]
    for nomor in range(len(daftar_serangan)):
        serangan = daftar_serangan[nomor]
        damage, _, _ = hitung_damage_serangan(kartu_penyerang, serangan, kartu_target)
        if damage > damage_terbaik:
            nomor_terbaik = nomor
            damage_terbaik = damage

    return nomor_terbaik, damage_terbaik


def strategi_bot_easy(pertarungan, pihak="bot"):
    """Bot Easy: pilih satu serangan secara acak tanpa pikir panjang."""
    jumlah_serangan = len(pertarungan.kartu_aktif(pihak).kartu["attacks"])
    pilihan_acak = pertarungan.pengacak.randrange(jumlah_serangan)
    return {"type": "attack", "index": pilihan_acak}, "acak"


def strategi_bot_medium(pertarungan, pihak="bot"):
    """Bot Medium: biasanya pakai serangan yang damage-nya paling besar, tapi kadang salah pilih."""
    kartu_bot = pertarungan.kartu_aktif(pihak)
    kartu_lawan = pertarungan.kartu_aktif(cari_pihak_lawan(pihak))

    # Kadang Bot Medium salah pilih serangan (asal tunjuk)
    if pertarungan.pengacak.random() < PELUANG_SALAH_LANGKAH["medium"]:
        jumlah_serangan = len(kartu_bot.kartu["attacks"])
        nomor_asal = pertarungan.pengacak.randrange(jumlah_serangan)
        return {"type": "attack", "index": nomor_asal}, "salah pilih"

    nomor_terbaik, damage_terbaik = cari_serangan_terkuat(kartu_bot.kartu, kartu_lawan.kartu)
    return {"type": "attack", "index": nomor_terbaik}, f"damage terbesar ({damage_terbaik})"


def strategi_bot_hard(pertarungan, pihak="bot"):
    """Bot Hard: incar KO, selamatkan kartu yang hampir pingsan, atau tukar kartu lebih efektif."""
    kartu_bot = pertarungan.kartu_aktif(pihak)
    kartu_lawan = pertarungan.kartu_aktif(cari_pihak_lawan(pihak))

    nomor_terbaik, damage_bot = cari_serangan_terkuat(kartu_bot.kartu, kartu_lawan.kartu)

    # Langkah 1: Kalau 1 kali serang bisa langsung bikin lawan pingsan (KO), langsung hajar!
    if damage_bot >= kartu_lawan.hp:
        return {"type": "attack", "index": nomor_terbaik}, "bisa KO"

    # Kadang Bot Hard lengah: langsung serang tanpa menimbang tukar kartu
    if pertarungan.pengacak.random() < PELUANG_SALAH_LANGKAH["hard"]:
        return {"type": "attack", "index": nomor_terbaik}, f"damage terbesar ({damage_bot})"

    # Hitung seberapa sakit serangan lawan ke kartu aktif kita
    _, ancaman_lawan = cari_serangan_terkuat(kartu_lawan.kartu, kartu_bot.kartu)
    daftar_cadangan = pertarungan.kartu_cadangan(pihak)

    # Langkah 2: Kalau kartu aktif terancam pingsan di giliran lawan, cari cadangan yang aman
    if ancaman_lawan >= kartu_bot.hp:
        nomor_pengganti_terbaik = None
        damage_pengganti_terbaik = -1

        for nomor_cadangan in range(len(daftar_cadangan)):
            cadangan = daftar_cadangan[nomor_cadangan]
            _, bahaya_ke_cadangan = cari_serangan_terkuat(kartu_lawan.kartu, cadangan.kartu)

            # Cadangan dianggap aman jika tidak langsung pingsan kena serangan lawan
            if bahaya_ke_cadangan < cadangan.hp:
                _, damage_cadangan = cari_serangan_terkuat(cadangan.kartu, kartu_lawan.kartu)
                if damage_cadangan > damage_pengganti_terbaik:
                    damage_pengganti_terbaik = damage_cadangan
                    nomor_pengganti_terbaik = nomor_cadangan

        if nomor_pengganti_terbaik is not None:
            return (
                {"type": "switch", "index": nomor_pengganti_terbaik},
                f"mundur, {kartu_bot.nama} hampir pingsan",
            )

    # Langkah 3: Kalau ada cadangan yang serangannya minimal 2x lipat dan aman, tukar!
    for nomor_cadangan in range(len(daftar_cadangan)):
        cadangan = daftar_cadangan[nomor_cadangan]
        _, damage_cadangan = cari_serangan_terkuat(cadangan.kartu, kartu_lawan.kartu)
        _, bahaya_ke_cadangan = cari_serangan_terkuat(kartu_lawan.kartu, cadangan.kartu)

        bisa_selamat = bahaya_ke_cadangan < cadangan.hp
        jauh_lebih_kuat = damage_cadangan >= (damage_bot * 2) and damage_cadangan > 0

        if bisa_selamat and jauh_lebih_kuat:
            return (
                {"type": "switch", "index": nomor_cadangan},
                f"tukar ke {cadangan.nama}, lebih efektif",
            )

    # Langkah 4: Jika tidak ada kondisi darurat, serang pakai jurus paling sakit
    return {"type": "attack", "index": nomor_terbaik}, f"damage terbesar ({damage_bot})"


DAFTAR_STRATEGI = {
    "easy": strategi_bot_easy,
    "medium": strategi_bot_medium,
    "hard": strategi_bot_hard,
}


def ambil_strategi_bot(tingkat):
    """Mengambil fungsi strategi bot sesuai tingkat kesulitan ('easy', 'medium', atau 'hard')."""
    return DAFTAR_STRATEGI[tingkat]


def hitung_total_kekuatan_tim(daftar_kartu):
    """Menjumlahkan skor kekuatan semua kartu dalam satu tim."""
    total = 0
    for kartu in daftar_kartu:
        total = total + hitung_skor_kekuatan_kartu(kartu)
    return total


def pilih_tim_bot(semua_kartu, tingkat, kartu_pemain, jumlah_kartu=3, pengacak=None):
    """
    Menyusun tim Bot yang sepadan dengan tim pemain.

    Langkah-langkah:
    1. Anggaran = total kekuatan tim pemain x PENGALI_ANGGARAN_BOT[tingkat].
    2. Kartu yang boleh dipilih dibatasi: rarity tidak boleh melebihi
       rarity tertinggi yang dibawa pemain.
    3. Untuk tiap slot, Bot mengintip beberapa kartu acak (Fisher-Yates), lalu
       memilih yang skornya paling dekat dengan jatah anggaran slot itu
       (diurutkan dengan Merge Sort).
    Hasilnya: tim Bot selalu sepadan dengan pemain, tetapi isinya tetap acak.
    """
    # Langkah 2: cari rarity tertinggi milik pemain
    peringkat_tertinggi = 0
    for kartu in kartu_pemain:
        peringkat = ambil_peringkat_rarity(kartu["rarity"])
        if peringkat > peringkat_tertinggi:
            peringkat_tertinggi = peringkat

    kandidat = []
    for kartu in semua_kartu:
        if ambil_peringkat_rarity(kartu["rarity"]) <= peringkat_tertinggi:
            kandidat.append(kartu)
    if len(kandidat) < jumlah_kartu:
        kandidat = list(semua_kartu)

    # Langkah 1: hitung sisa anggaran
    sisa_anggaran = hitung_total_kekuatan_tim(kartu_pemain) * PENGALI_ANGGARAN_BOT[tingkat]

    kandidat_teracak = kocok_acak_fisher_yates(kandidat, pengacak)
    tim_bot = []
    id_terpakai = []

    # Langkah 3: isi slot satu per satu
    for nomor_slot in range(jumlah_kartu):
        sisa_slot = jumlah_kartu - nomor_slot
        jatah_slot = sisa_anggaran / sisa_slot

        intipan = []
        for kartu in kandidat_teracak:
            if kartu["id"] not in id_terpakai:
                intipan.append(kartu)
            if len(intipan) >= JUMLAH_KARTU_DIINTIP_PER_SLOT:
                break
        if not intipan:
            break

        def selisih_dari_jatah(kartu):
            return abs(hitung_skor_kekuatan_kartu(kartu) - jatah_slot)

        terpilih = urutkan_merge_sort(intipan, fungsi_ambil_nilai=selisih_dari_jatah)[0]
        tim_bot.append(terpilih)
        id_terpakai.append(terpilih["id"])
        sisa_anggaran = sisa_anggaran - hitung_skor_kekuatan_kartu(terpilih)

        # Kocok ulang supaya slot berikutnya mengintip kartu yang berbeda
        kandidat_teracak = kocok_acak_fisher_yates(kandidat_teracak, pengacak)

    return tim_bot