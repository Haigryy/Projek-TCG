class Tumpukan:
    def __init__(self):
        # Semua isi tumpukan disimpan di dalam daftar (list) biasa
        self.daftar_isi = []

    def taruh_atas(self, data):
        self.daftar_isi.append(data)

    def ambil_atas(self):
        if self.apakah_kosong():
            raise IndexError("Tumpukan masih kosong, tidak ada data yang bisa diambil.")
        return self.daftar_isi.pop()

    def intip_atas(self):
        if self.apakah_kosong():
            raise IndexError("Tumpukan masih kosong, tidak ada data yang bisa diintip.")
        return self.daftar_isi[-1]

    def apakah_kosong(self):
        return len(self.daftar_isi) == 0

    def __len__(self):
        return len(self.daftar_isi)

    def __iter__(self):
        return iter(reversed(self.daftar_isi))

    def ubah_ke_daftar_lama_ke_baru(self):
        return list(self.daftar_isi)


class GerbongAntrean:
    def __init__(self, isi_data):
        self.isi = isi_data
        self.berikutnya: GerbongAntrean | None = None

class Antrean:
    def __init__(self, daftar_awal=None):
        self.depan = None      # Penanda gerbong paling depan
        self.belakang = None   # Penanda gerbong paling belakang
        self.jumlah = 0        # Berapa banyak gerbong yang sedang mengantre

        # Jika saat dibuat langsung diberi daftar awal, masukkan satu per satu
        if daftar_awal is not None:
            for item in daftar_awal:
                self.masuk_belakang(item)

    def masuk_belakang(self, data):
        gerbong_baru = GerbongAntrean(data)

        if self.belakang is None:
            # Jika antrean masih kosong, gerbong baru menjadi depan sekaligus belakang
            self.depan = gerbong_baru
            self.belakang = gerbong_baru
        else:
            # Sambungkan di belakang gerbong terakhir, lalu pindahkan penanda belakang
            self.belakang.berikutnya = gerbong_baru
            self.belakang = gerbong_baru

        self.jumlah = self.jumlah + 1

    def keluar_depan(self):
        """Mengeluarkan dan mengembalikan data yang ada di paling depan antrean."""
        if self.depan is None:
            raise IndexError("Antrean masih kosong, tidak ada data yang bisa dikeluarkan.")

        gerbong_depan = self.depan
        self.depan = gerbong_depan.berikutnya

        # Jika setelah diambil antrean jadi habis, kosongkan juga penanda belakang
        if self.depan is None:
            self.belakang = None

        self.jumlah = self.jumlah - 1
        return gerbong_depan.isi

    def intip_depan(self):
        """Melihat data paling depan tanpa mengeluarkannya dari antrean."""
        if self.depan is None:
            raise IndexError("Antrean masih kosong, tidak ada data yang bisa diintip.")
        return self.depan.isi

    def putar_antrean(self, berapa_langkah=1):
        """
        Memindahkan data dari paling depan ke paling belakang sebanyak `berapa_langkah` kali.
        Contoh: [A, B, C] diputar 1 langkah menjadi [B, C, A].
        """
        if self.jumlah == 0:
            return

        langkah_efektif = berapa_langkah % self.jumlah
        for _ in range(langkah_efektif):
            data_depan = self.keluar_depan()
            self.masuk_belakang(data_depan)

    def apakah_kosong(self):
        """Mengembalikan True jika antrean kosong."""
        return self.jumlah == 0

    def __len__(self):
        """Menghitung jumlah data yang sedang mengantre."""
        return self.jumlah

    def __iter__(self):
        """Membaca isi antrean satu per satu dari paling depan sampai paling belakang."""
        gerbong_sekarang = self.depan
        while gerbong_sekarang is not None:
            yield gerbong_sekarang.isi
            gerbong_sekarang = gerbong_sekarang.berikutnya


# Nama panggilan alternatif (Bahasa Inggris) agar tetap mudah dikenali secara umum
Stack = Tumpukan
Queue = Antrean