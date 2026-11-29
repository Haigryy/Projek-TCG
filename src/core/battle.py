import copy
import random
from datetime import datetime

from .algoritma import kocok_acak_fisher_yates
from .ds import Antrean, Tumpukan

BATAS_GILIRAN_MAKS = 60  # Batas maksimal giliran dalam 1 pertarungan
JUMLAH_KARTU_TIM = 3     # Setiap pihak membawa 3 kartu
DAFTAR_PIHAK = ("player", "bot")
NAMA_PIHAK = {"player": "Kamu", "bot": "Bot"}


def cari_pihak_lawan(pihak):
    """Mengembalikan nama lawan ('player' -> 'bot', 'bot' -> 'player')."""
    if pihak == "player":
        return "bot"
    return "player"


class Petarung:
    """Mewakili 1 kartu yang sedang bertarung di arena (memiliki HP yang bisa berkurang)."""

    def __init__(self, kartu):
        self.kartu = kartu
        self.hp = kartu["hp"]
        self.hp_maks = kartu["hp"]

    @property
    def nama(self):
        return self.kartu["name"]

    @property
    def tipe(self):
        return self.kartu["type"]


def hitung_damage_serangan(kartu_penyerang, serangan, kartu_bertahan):
    """
    Menghitung berapa besar damage yang diterima kartu lawan.
    Mengembalikan 3 hal:
    1. angka_damage_akhir (minimal 0, tidak boleh minus)
    2. daftar_catatan     (misalnya ['weakness x2'])
    3. jenis_efek         ('weak', 'resist', atau None)
    """
    damage = serangan["damage"]
    daftar_catatan = []
    jenis_efek = None

    # Cek kelemahan lawan (Weakness): jika tipe cocok, damage dikalikan!
    kelemahan = kartu_bertahan.get("weakness")
    if kelemahan and kelemahan["type"] == kartu_penyerang["type"]:
        damage = damage * kelemahan["mult"]
        daftar_catatan.append(f"weakness x{kelemahan['mult']}")
        jenis_efek = "weak"

    # Cek ketahanan lawan (Resistance): jika tipe cocok, damage dikurangi!
    ketahanan = kartu_bertahan.get("resistance")
    if ketahanan and ketahanan["type"] == kartu_penyerang["type"]:
        damage = damage - ketahanan["value"]
        daftar_catatan.append(f"resistance -{ketahanan['value']}")
        if jenis_efek is None:
            jenis_efek = "resist"

    # Pastikan angka damage tidak pernah di bawah 0
    damage_akhir = int(damage)
    damage_akhir = max(damage_akhir, 0)

    return damage_akhir, daftar_catatan, jenis_efek


class Pertarungan:
    """Mengelola seluruh jalannya 1 sesi pertarungan dari awal sampai akhir."""

    def __init__(
        self,
        kartu_pemain,
        kartu_bot,
        mode_bot="easy",
        strategi_bot=None,
        pengacak=None,
        jalan_duluan=None,
    ):
        if not kartu_pemain or not kartu_bot:
            raise ValueError("Kedua pihak harus membawa minimal 1 kartu.")

        self.pengacak = pengacak if pengacak is not None else random.Random()
        self.mode_bot = mode_bot
        self.strategi_bot = strategi_bot

        # Masukkan kartu kedua tim ke dalam Antrean (Queue)
        daftar_petarung_pemain = []
        for kartu in kartu_pemain:
            daftar_petarung_pemain.append(Petarung(kartu))

        daftar_petarung_bot = []
        for kartu in kartu_bot:
            daftar_petarung_bot.append(Petarung(kartu))

        self.tim = {
            "player": Antrean(daftar_petarung_pemain),
            "bot": Antrean(daftar_petarung_bot),
        }

        # Simpan catatan susunan tim awal (untuk dicetak di laporan PDF nanti)
        self.tim_awal = {"player": [], "bot": []}
        for kartu in kartu_pemain:
            self.tim_awal["player"].append({
                "name": kartu["name"],
                "type": kartu["type"],
                "hp": kartu["hp"],
            })
        for kartu in kartu_bot:
            self.tim_awal["bot"].append({
                "name": kartu["name"],
                "type": kartu["type"],
                "hp": kartu["hp"],
            })

        # Tentukan siapa yang jalan duluan (acak adil jika tidak ditentukan)
        if jalan_duluan in DAFTAR_PIHAK:
            urutan_jalan = [jalan_duluan, cari_pihak_lawan(jalan_duluan)]
        else:
            urutan_jalan = kocok_acak_fisher_yates(list(DAFTAR_PIHAK), self.pengacak)

        self.antrean_giliran = Antrean(urutan_jalan)
        self.pihak_pertama = urutan_jalan[0]

        # Siapkan Tumpukan (Stack) untuk catatan kejadian dan fitur Undo
        self.catatan_kejadian = Tumpukan()
        self.tumpukan_undo = Tumpukan()

        self.giliran = 0
        self.pemenang = None  # Akan diisi "player", "bot", atau "draw"
        self.alasan_selesai = ""

        # Papan skor statistik pertarungan
        self.statistik = {
            "player": {"damage": 0, "super_effective": 0, "resisted": 0, "switches": 0, "kos": 0},
            "bot": {"damage": 0, "super_effective": 0, "resisted": 0, "switches": 0, "kos": 0},
        }

        self.waktu_mulai = datetime.now()
        self.hadiah_sudah_diberikan = False
        self.rasio_hadiah: float = 1.0
        self.hadiah_menang: int | None = None
        self.riwayat_hp = []  # Catatan sisa total HP tiap giliran untuk grafik garis

        self.catat_hp_sekarang()
        self.catatan_kejadian.taruh_atas({
            "turn": 0,
            "side": "-",
            "kind": "info",
            "text": f"Pertarungan dimulai. {NAMA_PIHAK[self.pihak_pertama]} jalan duluan.",
        })

    def catat_hp_sekarang(self):
        """Mencatat total HP kedua tim saat ini untuk digambar pada grafik akhir."""
        self.riwayat_hp.append({
            "turn": self.giliran,
            "player": self.total_hp_tim("player"),
            "bot": self.total_hp_tim("bot"),
        })

    @property
    def sudah_selesai(self):
        """True jika sudah ada pemenang (atau seri)."""
        return self.pemenang is not None

    def siapa_giliran_sekarang(self):
        """Melihat pihak mana yang berada di depan antrean giliran."""
        return self.antrean_giliran.intip_depan()

    def kartu_aktif(self, pihak):
        """Melihat kartu paling depan (yang sedang bertarung) milik suatu pihak."""
        return self.tim[pihak].intip_depan()

    def kartu_cadangan(self, pihak):
        """Melihat daftar kartu cadangan di belakang kartu aktif."""
        semua_anggota = list(self.tim[pihak])
        return semua_anggota[1:]

    def total_hp_tim(self, pihak):
        """Menjumlahkan seluruh sisa HP kartu yang masih hidup di sebuah tim."""
        total = 0
        for petarung in self.tim[pihak]:
            if petarung.hp > 0:
                total = total + petarung.hp
        return total

    def intip_damage_serangan(self, pihak, nomor_serangan):
        """Menghitung perkiraan damage sebelum tombol serangan diklik oleh pemain."""
        penyerang = self.kartu_aktif(pihak)
        lawan = self.kartu_aktif(cari_pihak_lawan(pihak))
        jurus = penyerang.kartu["attacks"][nomor_serangan]
        damage, catatan, _ = hitung_damage_serangan(penyerang.kartu, jurus, lawan.kartu)
        return damage, catatan

    def daftar_aksi_sah(self, pihak):
        """Mengembalikan daftar semua langkah yang boleh dilakukan pada giliran ini."""
        daftar = []
        jumlah_serangan = len(self.kartu_aktif(pihak).kartu["attacks"])
        for nomor in range(jumlah_serangan):
            daftar.append({"type": "attack", "index": nomor})

        jumlah_cadangan = len(self.kartu_cadangan(pihak))
        for nomor in range(jumlah_cadangan):
            daftar.append({"type": "switch", "index": nomor})

        return daftar

    def ambil_log_urut_awal(self):
        """Mengembalikan catatan pertarungan urut dari kejadian pertama sampai terakhir."""
        return self.catatan_kejadian.ubah_ke_daftar_lama_ke_baru()

    def periksa_aksi(self, pihak, aksi):
        """Memastikan aksi yang dipilih sah dan tidak keluar dari batas."""
        jenis = aksi.get("type")
        nomor = aksi.get("index")

        if jenis == "attack":
            jumlah_serangan = len(self.kartu_aktif(pihak).kartu["attacks"])
            if not isinstance(nomor, int) or nomor < 0 or nomor >= jumlah_serangan:
                raise ValueError("Pilihan serangan tidak valid.")
        elif jenis == "switch":
            jumlah_cadangan = len(self.kartu_cadangan(pihak))
            if not isinstance(nomor, int) or nomor < 0 or nomor >= jumlah_cadangan:
                raise ValueError("Pilihan kartu cadangan tidak valid.")
        else:
            raise ValueError("Jenis aksi tidak dikenal.")

    def jalankan_aksi(self, pihak, aksi, alasan=""):
        """Menjalankan 1 langkah (menyerang atau tukar kartu) untuk pihak yang sedang bergiliran."""
        if self.sudah_selesai:
            raise ValueError("Pertarungan sudah selesai.")
        if pihak != self.siapa_giliran_sekarang():
            raise ValueError("Bukan giliran pihak ini.")

        self.periksa_aksi(pihak, aksi)
        self.giliran = self.giliran + 1
        label_pihak = NAMA_PIHAK[pihak]

        if alasan:
            teks_alasan = f" [{alasan}]"
        else:
            teks_alasan = ""

        # Cabang 1: Jika memilih TUKAR KARTU
        if aksi["type"] == "switch":
            kartu_lama = self.kartu_aktif(pihak)
            self.tim[pihak].putar_antrean(aksi["index"] + 1)
            kartu_baru = self.kartu_aktif(pihak)
            self.statistik[pihak]["switches"] = self.statistik[pihak]["switches"] + 1

            self.catatan_kejadian.taruh_atas({
                "turn": self.giliran,
                "side": pihak,
                "kind": "switch",
                "reason": alasan,
                "text": f"{label_pihak} menukar {kartu_lama.nama} dengan {kartu_baru.nama}.{teks_alasan}",
            })

        # Cabang 2: Jika memilih MENYERANG
        else:
            penyerang = self.kartu_aktif(pihak)
            pihak_lawan = cari_pihak_lawan(pihak)
            lawan = self.kartu_aktif(pihak_lawan)
            serangan = penyerang.kartu["attacks"][aksi["index"]]

            damage, catatan, efek = hitung_damage_serangan(
                penyerang.kartu,
                serangan,
                lawan.kartu,
            )
            lawan.hp = lawan.hp - damage

            # Tambah angka ke papan skor statistik
            skor = self.statistik[pihak]
            skor["damage"] = skor["damage"] + damage
            if efek == "weak":
                skor["super_effective"] = skor["super_effective"] + 1
            if efek == "resist":
                skor["resisted"] = skor["resisted"] + 1

            if catatan:
                teks_catatan = f" ({', '.join(catatan)})"
            else:
                teks_catatan = ""

            sisa_hp_lawan = max(0, lawan.hp)
            self.catatan_kejadian.taruh_atas({
                "turn": self.giliran,
                "side": pihak,
                "kind": "attack",
                "damage": damage,
                "reason": alasan,
                "effect": efek,
                "text": (
                    f"{label_pihak}: {penyerang.nama} memakai {serangan['name']} ke {lawan.nama} "
                    f"-> {damage} damage{teks_catatan}. HP {lawan.nama}: {sisa_hp_lawan}/{lawan.hp_maks}.{teks_alasan}"
                ),
            })

            # Jika HP lawan habis (<= 0), keluarkan dari antrean arena!
            if lawan.hp <= 0:
                self.tim[pihak_lawan].keluar_depan()
                skor["kos"] = skor["kos"] + 1
                self.catatan_kejadian.taruh_atas({
                    "turn": self.giliran,
                    "side": pihak,
                    "kind": "ko",
                    "text": f"{lawan.nama} milik {NAMA_PIHAK[pihak_lawan]} pingsan!",
                })

                # Jika seluruh kartu lawan habis, pihak penyerang langsung menang!
                if self.tim[pihak_lawan].apakah_kosong():
                    self.pemenang = pihak
                    self.alasan_selesai = f"Semua kartu {NAMA_PIHAK[pihak_lawan]} habis."

        # Cek apakah sudah mencapai batas maksimal 60 giliran
        if not self.sudah_selesai and self.giliran >= BATAS_GILIRAN_MAKS:
            hp_pemain = self.total_hp_tim("player")
            hp_bot = self.total_hp_tim("bot")

            if hp_pemain > hp_bot:
                self.pemenang = "player"
            elif hp_bot > hp_pemain:
                self.pemenang = "bot"
            else:
                self.pemenang = "draw"

            self.alasan_selesai = (
                f"Batas {BATAS_GILIRAN_MAKS} giliran tercapai; ditentukan dari total HP tersisa."
            )

        self.catat_hp_sekarang()

        if self.sudah_selesai:
            self.catatan_kejadian.taruh_atas({
                "turn": self.giliran,
                "side": "-",
                "kind": "info",
                "text": f"Selesai. {self.alasan_selesai}",
            })

        # Pindahkan giliran ke pihak berikutnya
        self.antrean_giliran.putar_antrean(1)

    def buat_foto_keadaan(self):
        """Menyalin seluruh kondisi arena saat ini untuk disimpan di tumpukan Undo."""
        return copy.deepcopy((
            self.tim,
            self.antrean_giliran,
            self.catatan_kejadian,
            self.giliran,
            self.pemenang,
            self.alasan_selesai,
            self.statistik,
            self.riwayat_hp,
        ))

    def aksi_pemain(self, aksi):
        """Menjalankan pilihan aksi pemain, lalu langsung memproses giliran balasan Bot."""
        if self.siapa_giliran_sekarang() != "player":
            raise ValueError("Bukan giliran pemain.")

        self.periksa_aksi("player", aksi)

        # Simpan 'foto' keadaan arena sebelum melangkah agar bisa dibatalkan lewat tombol Undo
        self.tumpukan_undo.taruh_atas(self.buat_foto_keadaan())
        self.jalankan_aksi("player", aksi)
        self.jalankan_giliran_bot()

    def jalankan_giliran_bot(self):
        while not self.sudah_selesai and self.siapa_giliran_sekarang() == "bot":
            if self.strategi_bot is None:
                break
            aksi_bot, alasan_bot = self.strategi_bot(self, "bot")
            self.jalankan_aksi("bot", aksi_bot, alasan_bot)

    def bisa_undo(self):
        return not self.tumpukan_undo.apakah_kosong()

    def batalkan_ronde_terakhir(self):
        if self.tumpukan_undo.apakah_kosong():
            return False

        keadaan_sebelumnya = self.tumpukan_undo.ambil_atas()
        (
            self.tim,
            self.antrean_giliran,
            self.catatan_kejadian,
            self.giliran,
            self.pemenang,
            self.alasan_selesai,
            self.statistik,
            self.riwayat_hp,
        ) = keadaan_sebelumnya

        self.catatan_kejadian.taruh_atas({
            "turn": self.giliran,
            "side": "-",
            "kind": "info",
            "text": "Undo: satu ronde dibatalkan.",
        })
        return True

    def buat_laporan_pertarungan(self):
        """Menyusun data lengkap hasil pertarungan untuk ditampilkan dan diekspor ke PDF."""
        daftar_teks_log = []
        for catatan in self.ambil_log_urut_awal():
            daftar_teks_log.append(catatan["text"])

        return {
            "tanggal": self.waktu_mulai.strftime("%Y-%m-%d %H:%M"),
            "mode_bot": self.mode_bot,
            "pemenang": self.pemenang,
            "alasan_selesai": self.alasan_selesai,
            "jumlah_giliran": self.giliran,
            "tim_pemain": self.tim_awal["player"],
            "tim_bot": self.tim_awal["bot"],
            "statistik": copy.deepcopy(self.statistik),
            "sisa_hp": {
                "pemain": self.total_hp_tim("player"),
                "bot": self.total_hp_tim("bot"),
            },
            "riwayat_hp": list(self.riwayat_hp),
            "log": daftar_teks_log,
        }