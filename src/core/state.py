import csv
import io
import json
from pathlib import PurePath

BATAS_KARTU_DECK = 6
BATAS_JUMLAH_DECK = 10
BATAS_PANJANG_NAMA_DECK = 24
NAMA_DECK_AWAL = "Deck 1"
KOIN_AWAL = 500


def bersihkan_nama_deck(nama):
    return " ".join(str(nama).split())


class ProgresPemain:
    def __init__(
        self,
        koin=KOIN_AWAL,
        koleksi=None,
        deck=None,
        riwayat_gacha=None,
        menang=0,
        kalah=0,
        decks=None,
        deck_aktif=None,
    ):
        self.koin = koin
        self.koleksi = koleksi if koleksi is not None else {}
        self.riwayat_gacha = riwayat_gacha if riwayat_gacha is not None else []
        self.menang = menang
        self.kalah = kalah

        # Kumpulan deck berbentuk {"nama deck": [id_kartu, id_kartu, ...]}
        # Urutan nama deck mengikuti urutan pembuatan.
        self.decks = {}
        if decks:
            for nama, isi in decks.items():
                self.decks[str(nama)] = list(isi)
        elif deck:
            # Kompatibilitas: save lama hanya punya 1 deck tanpa nama
            self.decks[NAMA_DECK_AWAL] = list(deck)

        if not self.decks:
            self.decks[NAMA_DECK_AWAL] = []

        if deck_aktif in self.decks:
            self.deck_aktif = deck_aktif
        else:
            self.deck_aktif = next(iter(self.decks.keys()))

    @property
    def deck(self):
        return self.decks[self.deck_aktif]

    @deck.setter
    def deck(self, daftar_id_kartu):
        self.decks[self.deck_aktif] = daftar_id_kartu

    def daftar_nama_deck(self):
        return list(self.decks.keys())

    def ambil_isi_deck(self, nama_deck=None):
        if nama_deck is None:
            nama_deck = self.deck_aktif
        return self.decks[nama_deck]

    def pilih_deck_aktif(self, nama_deck):
        if nama_deck in self.decks:
            self.deck_aktif = nama_deck
            return True
        return False

    # ------------------------------------------------------------------
    # Mengelola deck (buat, ganti nama, hapus)
    # ------------------------------------------------------------------
    def cek_nama_deck_sah(self, nama, abaikan_nama=None):
        nama = bersihkan_nama_deck(nama)
        if not nama:
            return False, "Nama deck tidak boleh kosong."
        if len(nama) > BATAS_PANJANG_NAMA_DECK:
            return False, f"Nama deck maksimal {BATAS_PANJANG_NAMA_DECK} karakter."

        for nama_ada in self.decks:
            if nama_ada == abaikan_nama:
                continue
            if nama_ada.lower() == nama.lower():
                return False, f"Sudah ada deck bernama \"{nama_ada}\"."
        return True, ""

    def buat_nama_deck_otomatis(self):
        nomor = 1
        while True:
            nama = f"Deck {nomor}"
            boleh, _ = self.cek_nama_deck_sah(nama)
            if boleh:
                return nama
            nomor += 1

    def buat_deck_baru(self, nama):
        if len(self.decks) >= BATAS_JUMLAH_DECK:
            return False, f"Jumlah deck sudah maksimal ({BATAS_JUMLAH_DECK})."

        boleh, pesan = self.cek_nama_deck_sah(nama)
        if not boleh:
            return False, pesan

        nama = bersihkan_nama_deck(nama)
        self.decks[nama] = []
        self.deck_aktif = nama
        return True, ""

    def ganti_nama_deck(self, nama_lama, nama_baru):
        if nama_lama not in self.decks:
            return False, "Deck tidak ditemukan."

        boleh, pesan = self.cek_nama_deck_sah(nama_baru, abaikan_nama=nama_lama)
        if not boleh:
            return False, pesan

        nama_baru = bersihkan_nama_deck(nama_baru)
        deck_baru = {}
        for nama, isi in self.decks.items():
            if nama == nama_lama:
                deck_baru[nama_baru] = isi
            else:
                deck_baru[nama] = isi
        self.decks = deck_baru

        if self.deck_aktif == nama_lama:
            self.deck_aktif = nama_baru
        return True, ""

    def hapus_deck(self, nama_deck):
        """Menghapus sebuah deck. Deck terakhir yang tersisa tidak boleh dihapus."""
        if nama_deck not in self.decks:
            return False, "Deck tidak ditemukan."
        if len(self.decks) <= 1:
            return False, "Kamu harus punya minimal 1 deck."

        del self.decks[nama_deck]
        if self.deck_aktif == nama_deck:
            self.deck_aktif = list(self.decks.keys())[0]
        return True, ""

    # ------------------------------------------------------------------
    # Koleksi
    # ------------------------------------------------------------------
    def tambah_kartu_hasil_gacha(self, daftar_kartu):
        daftar_status_baru = []

        for kartu in daftar_kartu:
            id_kartu = kartu["id"]
            apakah_baru = id_kartu not in self.koleksi
            daftar_status_baru.append(apakah_baru)

            jumlah_lama = self.koleksi.get(id_kartu, 0)
            self.koleksi[id_kartu] = jumlah_lama + 1
            self.riwayat_gacha.append(kartu["rarity"])

        return daftar_status_baru

    def hitung_jumlah_dimiliki(self, id_kartu):
        """Mengecek berapa lembar kartu tertentu yang dimiliki pemain."""
        return self.koleksi.get(id_kartu, 0)

    # ------------------------------------------------------------------
    # Isi deck (semua fungsi di bawah menerima nama_deck; kosong = deck aktif)
    # ------------------------------------------------------------------
    def cek_boleh_masuk_deck(self, id_kartu, nama_deck=None):
        """Mengecek apakah kartu ini masih boleh dimasukkan ke dalam deck."""
        isi_deck = self.ambil_isi_deck(nama_deck)

        if len(isi_deck) >= BATAS_KARTU_DECK:
            return False, f"Deck penuh (maks {BATAS_KARTU_DECK} kartu)."

        sudah_dipakai = isi_deck.count(id_kartu)
        jumlah_punya = self.hitung_jumlah_dimiliki(id_kartu)

        if sudah_dipakai >= jumlah_punya:
            return False, "Kamu tidak punya salinan lagi dari kartu ini."

        return True, ""

    def tambah_ke_deck(self, id_kartu, nama_deck=None):
        """Memasukkan 1 kartu ke deck jika syaratnya terpenuhi."""
        boleh, pesan = self.cek_boleh_masuk_deck(id_kartu, nama_deck)
        if boleh:
            self.ambil_isi_deck(nama_deck).append(id_kartu)
        return boleh, pesan

    def hapus_dari_deck(self, nomor_urut, nama_deck=None):
        """Mengeluarkan kartu dari deck berdasarkan nomor urutannya."""
        isi_deck = self.ambil_isi_deck(nama_deck)
        if 0 <= nomor_urut < len(isi_deck):
            isi_deck.pop(nomor_urut)

    def saring_kartu_untuk_deck(self, daftar_id_kartu):
        """
        Memilih kartu dari daftar yang boleh masuk ke 1 deck: maksimal 6 kartu dan
        tidak melebihi jumlah salinan yang dimiliki. Kartu boleh dipakai lagi di deck lain.
        Mengembalikan (isi_deck, daftar_catatan_kartu_dilewati).
        """
        deck_baru = []
        daftar_dilewati = []

        for id_kartu in daftar_id_kartu:
            if len(deck_baru) >= BATAS_KARTU_DECK:
                daftar_dilewati.append(f"{id_kartu}: melebihi batas {BATAS_KARTU_DECK} kartu")
            elif deck_baru.count(id_kartu) >= self.hitung_jumlah_dimiliki(id_kartu):
                daftar_dilewati.append(f"{id_kartu}: tidak ada di koleksi")
            else:
                deck_baru.append(id_kartu)

        return deck_baru, daftar_dilewati

    def ganti_seluruh_deck(self, daftar_id_kartu, nama_deck=None):
        """
        Mengganti seluruh isi deck sekaligus (misal dari rekomendasi AI).
        Kartu yang tidak dimiliki atau melebihi batas 6 kartu dilewati.
        Mengembalikan daftar catatan kartu mana saja yang dilewati.
        """
        if nama_deck is None:
            nama_deck = self.deck_aktif

        deck_baru, daftar_dilewati = self.saring_kartu_untuk_deck(daftar_id_kartu)
        self.decks[nama_deck] = deck_baru
        return daftar_dilewati

    def buat_nama_deck_dari_file(self, nama_file):
        """Nama deck = nama file tanpa ekstensi; jika sudah ada ditambah angka: "tim", "tim 2", "tim 3"."""
        dasar = bersihkan_nama_deck(PurePath(str(nama_file)).stem)
        if not dasar:
            dasar = "Deck impor"
        dasar = dasar[:BATAS_PANJANG_NAMA_DECK].strip()

        boleh, _ = self.cek_nama_deck_sah(dasar)
        if boleh:
            return dasar

        nomor = 2
        while True:
            akhiran = f" {nomor}"
            nama = dasar[: BATAS_PANJANG_NAMA_DECK - len(akhiran)].rstrip() + akhiran
            boleh, _ = self.cek_nama_deck_sah(nama)
            if boleh:
                return nama
            nomor += 1

    def impor_sebagai_deck_baru(self, nama_file, daftar_id_kartu):
        """
        Membuat deck BARU bernama sesuai file dari daftar id hasil impor, lalu mengaktifkannya.
        Semua kartu di file harus memenuhi syarat (dimiliki dan maksimal 6 kartu); jika ada
        satu saja yang tidak memenuhi, seluruh impor dibatalkan dan tidak ada deck yang dibuat.
        Deck lain tidak diubah. Mengembalikan (nama_deck_baru, daftar_dilewati, pesan_error);
        jika gagal, nama_deck_baru = None.
        """
        if len(self.decks) >= BATAS_JUMLAH_DECK:
            return None, [], f"Jumlah deck sudah maksimal ({BATAS_JUMLAH_DECK}). Hapus satu deck dulu."

        isi_deck, daftar_dilewati = self.saring_kartu_untuk_deck(daftar_id_kartu)
        if daftar_dilewati:
            return None, daftar_dilewati, "Import dibatalkan, ada kartu yang tidak memenuhi syarat."

        nama_baru = self.buat_nama_deck_dari_file(nama_file)
        self.buat_deck_baru(nama_baru)      # sekaligus menjadikannya deck aktif
        self.decks[nama_baru] = isi_deck
        return nama_baru, daftar_dilewati, ""

    # ------------------------------------------------------------------
    # Simpan & muat
    # ------------------------------------------------------------------
    def simpan_ke_file(self, lokasi_file):
        """Menyimpan seluruh data pemain ke dalam file JSON di komputer."""
        lokasi_file.parent.mkdir(parents=True, exist_ok=True)

        # Nama kunci JSON dipertahankan dalam bahasa Inggris agar file save lama tetap terbaca.
        # Kunci "deck" (deck aktif) tetap ditulis agar versi lama aplikasi masih bisa membaca.
        data_simpan = {
            "coins": self.koin,
            "collection": self.koleksi,
            "deck": self.deck,
            "decks": self.decks,
            "active_deck": self.deck_aktif,
            "pull_log": self.riwayat_gacha,
            "wins": self.menang,
            "losses": self.kalah,
        }
        teks_json = json.dumps(data_simpan, ensure_ascii=False, indent=2)
        lokasi_file.write_text(teks_json, encoding="utf-8")

    @classmethod
    def muat_dari_file(cls, lokasi_file):
        """Membaca data pemain dari file JSON. Jika belum ada file, buat progres baru."""
        try:
            isi_teks = lokasi_file.read_text(encoding="utf-8")
            data = json.loads(isi_teks)

            koleksi_rapi = {}
            for kunci, jumlah in data.get("collection", {}).items():
                koleksi_rapi[str(kunci)] = int(jumlah)

            # Format baru: {"decks": {"Deck 1": [...], ...}}
            decks_rapi = {}
            decks_mentah = data.get("decks")
            if isinstance(decks_mentah, dict):
                for nama, isi in decks_mentah.items():
                    nama_rapi = bersihkan_nama_deck(nama)
                    if not nama_rapi or nama_rapi in decks_rapi:
                        continue
                    if len(decks_rapi) >= BATAS_JUMLAH_DECK:
                        break
                    isi_rapi = []
                    for id_kartu in list(isi)[:BATAS_KARTU_DECK]:
                        isi_rapi.append(str(id_kartu))
                    decks_rapi[nama_rapi] = isi_rapi

            # Format lama: hanya {"deck": [...]} -> jadi "Deck 1"
            if not decks_rapi:
                deck_lama = []
                for id_kartu in data.get("deck", [])[:BATAS_KARTU_DECK]:
                    deck_lama.append(str(id_kartu))
                decks_rapi[NAMA_DECK_AWAL] = deck_lama

            riwayat_rapi = []
            for rarity in data.get("pull_log", []):
                riwayat_rapi.append(str(rarity))

            return cls(
                koin=int(data.get("coins", KOIN_AWAL)),
                koleksi=koleksi_rapi,
                riwayat_gacha=riwayat_rapi,
                menang=int(data.get("wins", 0)),
                kalah=int(data.get("losses", 0)),
                decks=decks_rapi,
                deck_aktif=str(data.get("active_deck", "")),
            )
        except (OSError, ValueError, TypeError, AttributeError):
            # Jika file belum ada atau rusak, mulai progres baru dengan modal awal
            return cls()


def baca_file_deck_unggahan(nama_file, isi_file_bytes):
    """
    Membaca file deck yang diunggah pemain (.json atau .csv) menjadi daftar ID kartu.
    Format JSON yang diterima: ["base1-4", ...] atau {"deck": [...]} atau [{"id": "..."}]
    Format CSV yang diterima : wajib memiliki kolom bernama 'id'.
    """
    nama_kecil = nama_file.lower()
    teks = isi_file_bytes.decode("utf-8-sig", errors="replace")
    daftar_id = []

    if nama_kecil.endswith(".json"):
        try:
            objek = json.loads(teks)
        except ValueError as error:
            raise ValueError(f"File JSON tidak valid: {error}") from error

        # Jika berbentuk objek {"deck": [...]}, ambil bagian daftarnya
        if isinstance(objek, dict):
            if "deck" in objek:
                objek = objek["deck"]
            else:
                objek = objek.get("cards", [])

        if not isinstance(objek, list):
            raise ValueError("Format JSON harus berupa list id atau objek dengan kunci 'deck'.")

        for item in objek:
            if isinstance(item, str):
                daftar_id.append(item)
            elif isinstance(item, dict) and "id" in item:
                jumlah = int(item.get("count", 1) or 1)
                for _ in range(jumlah):
                    daftar_id.append(str(item["id"]))
            else:
                raise ValueError(f"Item deck tidak dikenali: {item!r}")

    elif nama_kecil.endswith(".csv"):
        pembaca_csv = csv.DictReader(io.StringIO(teks))
        daftar_kolom = pembaca_csv.fieldnames or []

        # Cari kolom yang namanya 'id' (tidak peduli huruf besar/kecil)
        nama_kolom_id = None
        for kolom in daftar_kolom:
            if kolom.strip().lower() == "id":
                nama_kolom_id = kolom
                break

        if nama_kolom_id is None:
            raise ValueError("CSV harus punya kolom 'id'.")

        for baris in pembaca_csv:
            nilai_id = baris.get(nama_kolom_id, "").strip()
            if nilai_id:
                daftar_id.append(nilai_id)
    else:
        raise ValueError("Format file harus .json atau .csv")

    if not daftar_id:
        raise ValueError("File tidak berisi kartu.")

    return daftar_id
