import csv
import io
import json
import re
from datetime import datetime
from xml.sax.saxutils import escape

import pandas as pd

from .cards import cari_damage_tertinggi, hitung_statistik_kumpulan_kartu


def buat_tabel_kartu(jumlah_per_id, katalog_kartu):
    """Mengubah kamus {id_kartu: jumlah} menjadi tabel Pandas yang rapi."""
    daftar_baris = []

    for id_kartu, jumlah in jumlah_per_id.items():
        kartu = katalog_kartu.get(id_kartu)
        if not kartu:
            continue

        nama_semua_serangan = []
        for jurus in kartu["attacks"]:
            nama_semua_serangan.append(jurus["name"])

        if kartu["weakness"]:
            teks_weakness = kartu["weakness"]["type"]
        else:
            teks_weakness = "-"

        if kartu["resistance"]:
            teks_resistance = kartu["resistance"]["type"]
        else:
            teks_resistance = "-"

        daftar_baris.append({
            "ID": id_kartu,
            "Nama": kartu["name"],
            "Tipe": kartu["type"],
            "Rarity": kartu["rarity"],
            "HP": kartu["hp"],
            "Damage maks": cari_damage_tertinggi(kartu),
            "Serangan": ", ".join(nama_semua_serangan),
            "Weakness": teks_weakness,
            "Resistance": teks_resistance,
            "Set": kartu["set_name"],
            "Jumlah": jumlah,
        })

    urutan_kolom = [
        "ID", "Nama", "Tipe", "Rarity", "HP", "Damage maks",
        "Serangan", "Weakness", "Resistance", "Set", "Jumlah",
    ]
    return pd.DataFrame(daftar_baris, columns=urutan_kolom)


def hitung_jumlah_kartu_di_deck(daftar_id_deck):
    """Menghitung berapa lembar tiap kartu yang dimasukkan ke dalam deck."""
    hitungan = {}
    for id_kartu in daftar_id_deck:
        hitungan[id_kartu] = hitungan.get(id_kartu, 0) + 1
    return hitungan


def buat_nama_sheet_deck(nama_deck, nama_terpakai):
    """
    Membuat nama tab Excel dari nama deck.
    Aturan Excel: maksimal 31 karakter, tanpa []:*?/\\, tidak boleh kembar (huruf besar/kecil dianggap sama).
    """
    nama = re.sub(r"[\[\]:*?/\\]", "-", str(nama_deck)).strip("' ")
    if not nama:
        nama = "Deck"
    nama = nama[:31]

    kandidat = nama
    nomor = 2
    while kandidat.lower() in nama_terpakai:
        akhiran = f" ({nomor})"
        kandidat = nama[: 31 - len(akhiran)] + akhiran
        nomor += 1

    nama_terpakai.add(kandidat.lower())
    return kandidat


def buat_file_excel(progres, katalog_kartu):
    """Membuat file Excel (.xlsx): tab Koleksi, satu tab untuk SETIAP deck, dan tab Statistik."""
    # Ambil data lengkap kartu yang dimiliki pemain
    kartu_dimiliki = []
    for id_kartu in progres.koleksi:
        if id_kartu in katalog_kartu:
            kartu_dimiliki.append(katalog_kartu[id_kartu])

    statistik = hitung_statistik_kumpulan_kartu(kartu_dimiliki)

    total_semua_kartu = 0
    for jumlah in progres.koleksi.values():
        total_semua_kartu = total_semua_kartu + jumlah

    baris_statistik = [
        ("Jumlah kartu unik", statistik["jumlah_kartu"]),
        ("Total kartu (dengan duplikat)", total_semua_kartu),
        ("Rata-rata HP", statistik["rata_rata_hp"]),
        ("Rata-rata damage maks", statistik["rata_rata_damage_maks"]),
        ("Koin", progres.koin),
        ("Menang", progres.menang),
        ("Kalah", progres.kalah),
    ]
    for tipe, jumlah in sorted(statistik["jumlah_per_tipe"].items()):
        baris_statistik.append((f"Tipe: {tipe}", jumlah))
    for rarity, jumlah in sorted(statistik["jumlah_per_rarity"].items()):
        baris_statistik.append((f"Rarity: {rarity}", jumlah))

    # Tulis ketiga tabel ke dalam memori sebagai file Excel
    penampung_excel = io.BytesIO()
    with pd.ExcelWriter(penampung_excel, engine="openpyxl") as penulis:
        tabel_koleksi = buat_tabel_kartu(progres.koleksi, katalog_kartu)
        tabel_statistik = pd.DataFrame(baris_statistik, columns=["Keterangan", "Nilai"])

        nama_sheet_terpakai = {"koleksi", "statistik"}
        tabel_koleksi.to_excel(penulis, sheet_name="Koleksi", index=False)

        # Satu tab per deck, urut sesuai urutan deck dibuat
        for nama_deck, isi_deck in progres.decks.items():
            tabel_deck = buat_tabel_kartu(hitung_jumlah_kartu_di_deck(isi_deck), katalog_kartu)
            nama_sheet = buat_nama_sheet_deck(nama_deck, nama_sheet_terpakai)
            tabel_deck.to_excel(penulis, sheet_name=nama_sheet, index=False)

        tabel_statistik.to_excel(penulis, sheet_name="Statistik", index=False)

        # Atur lebar kolom otomatis & bekukan baris judul agar enak dibaca di Excel
        for lembar in penulis.book.worksheets:
            for kolom in lembar.columns:
                panjang_maks = 0
                for sel in kolom:
                    if sel.value is not None:
                        panjang_teks = len(str(sel.value))
                        panjang_maks = max(panjang_maks, panjang_teks)

                huruf_kolom = kolom[0].column_letter
                lebar_final = panjang_maks + 2
                lebar_final = min(lebar_final, 50)
                lembar.column_dimensions[huruf_kolom].width = lebar_final

            lembar.freeze_panes = "A2"

    return penampung_excel.getvalue()


def buat_file_json_koleksi(progres, katalog_kartu):
    """Membuat file JSON berisi seluruh koleksi kartu, koin, dan deck pemain."""
    daftar_koleksi = []
    for id_kartu, jumlah in progres.koleksi.items():
        if id_kartu in katalog_kartu:
            nama_kartu = katalog_kartu[id_kartu]["name"]
        else:
            nama_kartu = None
        daftar_koleksi.append({"id": id_kartu, "nama": nama_kartu, "jumlah": jumlah})

    data = {
        "diekspor": datetime.now().isoformat(timespec="seconds"),
        "koin": progres.koin,
        "koleksi": daftar_koleksi,
        "deck": progres.deck,
        "deck_aktif": progres.deck_aktif,
        "semua_deck": progres.decks,
    }
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def buat_file_json_deck(progres, katalog_kartu):
    """Membuat file JSON berisi susunan deck yang sedang aktif."""
    detail_deck = []
    for id_kartu in progres.deck:
        if id_kartu in katalog_kartu:
            nama_kartu = katalog_kartu[id_kartu]["name"]
        else:
            nama_kartu = None
        detail_deck.append({"id": id_kartu, "nama": nama_kartu})

    data = {"deck": progres.deck, "detail": detail_deck}
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def buat_file_csv_deck(progres, katalog_kartu):
    """Membuat file CSV berisi daftar kartu di dalam deck saat ini."""
    penampung_teks = io.StringIO()
    penulis_csv = csv.writer(penampung_teks)
    penulis_csv.writerow(["id", "name", "type", "hp"])

    for id_kartu in progres.deck:
        kartu = katalog_kartu.get(id_kartu)
        if kartu:
            penulis_csv.writerow([id_kartu, kartu["name"], kartu["type"], kartu["hp"]])
        else:
            penulis_csv.writerow([id_kartu, "", "", ""])

    return penampung_teks.getvalue().encode("utf-8")


def bersihkan_huruf_pdf(teks):
    """Mengganti tanda baca khusus agar tidak menjadi kotak aneh di font bawaan PDF."""
    tabel_ganti = {
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
        "…": "...",
        "•": "-",
    }
    for simbol_lama, simbol_baru in tabel_ganti.items():
        teks = teks.replace(simbol_lama, simbol_baru)
    return teks.encode("latin-1", errors="replace").decode("latin-1")


def siapkan_paragraf_pdf(teks):
    """Membersihkan teks dan mengubah baris baru menjadi tag <br/> untuk PDF."""
    return escape(bersihkan_huruf_pdf(teks)).replace("\n", "<br/>")


def buat_laporan_pdf(laporan):
    """Menyusun laporan hasil pertarungan terakhir dalam bentuk file PDF (kertas A4)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    gaya = getSampleStyleSheet()
    gaya_judul = gaya["Title"]
    gaya_subjudul = gaya["Heading2"]
    gaya_teks = gaya["BodyText"]
    gaya_log = ParagraphStyle("small", parent=gaya_teks, fontSize=8, leading=10)

    gaya_tabel = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5E7EB")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ])

    def susun_tabel(daftar_baris):
        baris_bersih = []
        for baris in daftar_baris:
            sel_bersih = []
            for isi_sel in baris:
                sel_bersih.append(bersihkan_huruf_pdf(str(isi_sel)))
            baris_bersih.append(sel_bersih)

        tabel = Table(baris_bersih, colWidths=[6 * cm, 3.5 * cm, 3 * cm])
        tabel.setStyle(gaya_tabel)
        return tabel

    def buat_baris_tim(judul_tim, daftar_kartu):
        baris = [[judul_tim, "Tipe", "HP awal"]]
        for kartu in daftar_kartu:
            baris.append([kartu["name"], kartu["type"], kartu["hp"]])
        return baris

    terjemahan_hasil = {"player": "MENANG", "bot": "KALAH", "draw": "SERI"}
    label_hasil = terjemahan_hasil.get(laporan["pemenang"], "-")
    info_singkat = (
        f"Tanggal: {laporan['tanggal']} | Lawan: bot {laporan['mode_bot']} | "
        f"Hasil untuk kamu: {label_hasil} | Giliran: {laporan['jumlah_giliran']}"
    )

    stat = laporan["statistik"]
    baris_statistik = [
        ["Statistik", "Kamu", "Bot"],
        ["Total damage", stat["player"]["damage"], stat["bot"]["damage"]],
        ["Serangan weakness", stat["player"]["super_effective"], stat["bot"]["super_effective"]],
        ["Serangan teresistensi", stat["player"]["resisted"], stat["bot"]["resisted"]],
        ["Kartu lawan dikalahkan", stat["player"]["kos"], stat["bot"]["kos"]],
        ["Tukar kartu", stat["player"]["switches"], stat["bot"]["switches"]],
        ["Total HP tersisa", laporan["sisa_hp"]["pemain"], laporan["sisa_hp"]["bot"]],
    ]

    # Susun isi dokumen PDF secara berurutan dari atas ke bawah
    isi_dokumen = [
        Paragraph("Laporan Battle - TCG Card Battle", gaya_judul),
        Paragraph(siapkan_paragraf_pdf(info_singkat), gaya_teks),
        Paragraph(siapkan_paragraf_pdf(laporan.get("alasan_selesai", "")), gaya_teks),
        Spacer(1, 8),
        susun_tabel(buat_baris_tim("Tim kamu", laporan["tim_pemain"])),
        Spacer(1, 6),
        susun_tabel(buat_baris_tim("Tim bot", laporan["tim_bot"])),
        Spacer(1, 10),
        susun_tabel(baris_statistik),
        Spacer(1, 10),
        Paragraph("Log pertarungan", gaya_subjudul),
    ]

    for baris_log in laporan["log"]:
        isi_dokumen.append(Paragraph(siapkan_paragraf_pdf(baris_log), gaya_log))

    penampung_pdf = io.BytesIO()
    dokumen = SimpleDocTemplate(
        penampung_pdf,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title="Laporan Battle TCG",
    )
    dokumen.build(isi_dokumen)
    return penampung_pdf.getvalue()
