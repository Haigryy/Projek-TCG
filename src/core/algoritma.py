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

