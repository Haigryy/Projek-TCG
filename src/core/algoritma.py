import random

def ambil_apa_adanya(nilai):
    return nilai
    
def weighted_random(daftar_pilihan, daftar_bobot, shuffler=None):
    if not daftar_pilihan or len(daftar_pilihan) != len(daftar_bobot):
        raise ValueError("Daftar pilihan dan bobot harus sama panjang dan tidak boleh kosong.")

    if shuffler is None:
        shuffler = random

    garis_batas = []
    total_bobot = 0.0
    for bobot in daftar_bobot:
        if bobot < 0:
            raise ValueError("Bobot peluang tidak boleh bernilai negatif.")
        total_bobot = total_bobot + bobot
        garis_batas.append(total_bobot)

    if total_bobot <= 0:
        raise ValueError("Total semua bobot harus lebih besar dari 0.")

    random_num = shuffler.random() * total_bobot

    kiri = 0
    kanan = len(garis_batas) - 1
    while kiri < kanan:
        tengah = (kiri + kanan) // 2
        if garis_batas[tengah] > random_num:
            kanan = tengah
        else:
            kiri = tengah + 1

    return daftar_pilihan[kiri]


def fisher_yates_shuffle(daftar_data, shuffler=None):
    if shuffler is None:
        shuffler = random

    hasil_shuffle = list(daftar_data)

    for kartu_belakang in range(len(hasil_shuffle) - 1, 0, -1):
        posisi_acak = shuffler.randint(0, kartu_belakang)

        temp = hasil_shuffle[kartu_belakang]
        hasil_shuffle[kartu_belakang] = hasil_shuffle[posisi_acak]
        hasil_shuffle[posisi_acak] = temp


    return hasil_shuffle

def kocok_acak_fisher_yates(daftar_data, pengacak=None):

    if pengacak is None:
        pengacak = random

    hasil_kocok = list(daftar_data)

    for posisi_belakang in range(len(hasil_kocok) - 1, 0, -1):
        posisi_acak = pengacak.randint(0, posisi_belakang)

        # Tukar posisi kedua kartu
        sementara = hasil_kocok[posisi_belakang]
        hasil_kocok[posisi_belakang] = hasil_kocok[posisi_acak]
        hasil_kocok[posisi_acak] = sementara

    return hasil_kocok

def urutkan_merge_sort(daftar_data, fungsi_ambil_nilai=None, dari_terbesar=False):
    # Mengurutkan daftar data menggunakan cara 'Belah & Gabung' (Merge Sort).

    if fungsi_ambil_nilai is None:
        fungsi_ambil_nilai = ambil_apa_adanya

    daftar = list(daftar_data)

    # Kalau isinya cuma 0 atau 1 benda, berarti sudah pasti terurut
    if len(daftar) <= 1:
        return daftar

    # Langkah 1: Belah daftar tepat di tengah menjadi bagian kiri dan kanan
    titik_tengah = len(daftar) // 2
    bagian_kiri = urutkan_merge_sort(daftar[:titik_tengah], fungsi_ambil_nilai, dari_terbesar)
    bagian_kanan = urutkan_merge_sort(daftar[titik_tengah:], fungsi_ambil_nilai, dari_terbesar)

    # Langkah 2: Gabungkan kembali kiri dan kanan sambil membandingkan nilainya
    hasil_gabung = []
    posisi_kiri = 0
    posisi_kanan = 0

    while posisi_kiri < len(bagian_kiri) and posisi_kanan < len(bagian_kanan):
        nilai_kiri = fungsi_ambil_nilai(bagian_kiri[posisi_kiri])
        nilai_kanan = fungsi_ambil_nilai(bagian_kanan[posisi_kanan])

        if dari_terbesar:
            ambil_dari_kiri = nilai_kiri >= nilai_kanan
        else:
            ambil_dari_kiri = nilai_kiri <= nilai_kanan

        if ambil_dari_kiri:
            hasil_gabung.append(bagian_kiri[posisi_kiri])
            posisi_kiri = posisi_kiri + 1
        else:
            hasil_gabung.append(bagian_kanan[posisi_kanan])
            posisi_kanan = posisi_kanan + 1

    # Langkah 3: Masukkan sisa kartu yang belum sempat dibandingkan
    while posisi_kiri < len(bagian_kiri):
        hasil_gabung.append(bagian_kiri[posisi_kiri])
        posisi_kiri = posisi_kiri + 1

    while posisi_kanan < len(bagian_kanan):
        hasil_gabung.append(bagian_kanan[posisi_kanan])
        posisi_kanan = posisi_kanan + 1

    return hasil_gabung

def cari_batas_awal_binary_search(daftar_terurut, kata_target, fungsi_ambil_teks):
    """
    Mencari posisi pertama di daftar yang sudah urut abjad.

    Analogi sehari-hari:
    Seperti mencari kata di kamus tebal. Kita langsung buka halaman tengah:
    - Jika kata di tengah masih lebih kecil dari yang dicari, buang separuh kiri.
    - Jika tidak, buang separuh kanan.
    Ulangi terus sampai ketemu posisi yang tepat.
    """
    batas_kiri = 0
    batas_kanan = len(daftar_terurut)

    while batas_kiri < batas_kanan:
        tengah = (batas_kiri + batas_kanan) // 2
        teks_di_tengah = fungsi_ambil_teks(daftar_terurut[tengah])

        if teks_di_tengah < kata_target:
            # Kata yang dicari pasti ada di sebelah kanan
            batas_kiri = tengah + 1
        else:
            # Kata yang dicari ada di tengah atau di sebelah kirinya
            batas_kanan = tengah

    return batas_kiri

def cari_awalan_binary_search(daftar_terurut, awalan, fungsi_ambil_teks):
    """Mengambil semua item yang awalannya cocok dengan kata kunci (syarat: daftar sudah urut abjad)."""
    awalan_kecil = awalan.lower()
    posisi_mulai = cari_batas_awal_binary_search(daftar_terurut, awalan_kecil, fungsi_ambil_teks)

    hasil = []
    for indeks in range(posisi_mulai, len(daftar_terurut)):
        item = daftar_terurut[indeks]
        teks_item = fungsi_ambil_teks(item)

        if teks_item.startswith(awalan_kecil):
            hasil.append(item)
        else:
            # Karena sudah urut abjad, begitu tidak cocok lagi kita langsung berhenti
            break

    return hasil


def ambil_nama_huruf_kecil(kartu):
    """Mengambil nama kartu dalam huruf kecil semua supaya pencarian tidak peduli huruf besar/kecil."""
    return kartu["name"].lower()


def cari_kartu_berdasarkan_nama(daftar_kartu, kata_kunci):
    """
    Mencari kartu berdasarkan teks yang diketik pemain:
    1. Urutkan kartu berdasarkan nama (Merge Sort).
    2. Cari dulu kartu yang namanya DIAWALI kata kunci (Binary Search) -> ditaruh di depan.
    3. Cari juga kartu yang namanya MENGANDUNG kata kunci di tengah/akhir -> ditaruh di belakangnya.
    """
    kata_bersih = kata_kunci.strip().lower()
    if not kata_bersih:
        return list(daftar_kartu)

    # Langkah 1: Urutkan berdasarkan abjad nama
    kartu_urut_nama = urutkan_merge_sort(daftar_kartu, fungsi_ambil_nilai=ambil_nama_huruf_kecil)

    # Langkah 2: Cari yang cocok di awal nama
    cocok_awalan = cari_awalan_binary_search(
        kartu_urut_nama,
        kata_bersih,
        fungsi_ambil_teks=ambil_nama_huruf_kecil,
    )

    # Catat ID kartu yang sudah ditemukan supaya tidak muncul dobel
    daftar_id_sudah_ada = set()
    for kartu in cocok_awalan:
        daftar_id_sudah_ada.add(kartu["id"])

    # Langkah 3: Cari yang mengandung kata kunci di bagian tengah atau akhir nama
    cocok_tengah = []
    for kartu in kartu_urut_nama:
        nama_kecil = kartu["name"].lower()
        if kata_bersih in nama_kecil and kartu["id"] not in daftar_id_sudah_ada:
            cocok_tengah.append(kartu)

    return cocok_awalan + cocok_tengah