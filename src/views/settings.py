import streamlit as st

from core.ai import ErrorAI, uji_koneksi_ai
from core.autentikasi import ErrorAutentikasi, GudangAkun
from core.config import ambil_pengaturan_ai, simpan_pengaturan_ai_ke_file


def tampilkan_halaman(data_app):
    st.header("⚙️ Pengaturan")
    st.caption(f"Masuk sebagai **{st.session_state['user']}**")

    st.subheader("Ganti password")
    with st.form("change_password_form", clear_on_submit=True):
        password_lama = st.text_input("Password lama", type="password")
        password_baru = st.text_input("Password baru", type="password")
        ulangi_baru = st.text_input("Ulangi password baru", type="password")
        tombol_simpan = st.form_submit_button("Simpan password", type="primary")

    if tombol_simpan:
        try:
            gudang = GudangAkun()
            gudang.ganti_password(
                st.session_state["user"],
                password_lama,
                password_baru,
                ulangi_baru,
            )
        except ErrorAutentikasi as pesan_error:
            st.error(str(pesan_error))
        else:
            st.success("Password berhasil diganti.")

    st.divider()

    st.subheader("Pengaturan AI Lokal (Unsloth via Cloudflare)")
    st.caption(
        "Isi alamat web Cloudflare (Unsloth) dan kunci API-nya. "
        "Alamat ini berubah setiap server dihidupkan ulang, simpan di sini "
        "supaya aplikasi tetap bisa mengakses AI."
    )

    pengaturan_saat_ini = ambil_pengaturan_ai()

    # Tampilkan status konfigurasi AI saat ini
    if pengaturan_saat_ini["base_url"] and pengaturan_saat_ini["api_key"]:
        st.info(
            "AI sudah dikonfigurasi: " + pengaturan_saat_ini["base_url"]
            + " (kunci: disimpan)"
        )
    else:
        st.warning("AI belum dikonfigurasi. Isi URL dan kunci di bawah ini.")

    with st.form("ai_settings_form", clear_on_submit=False):
        url_ai = st.text_input(
            "Alamat web Cloudflare (Unsloth)",
            value=pengaturan_saat_ini["base_url"],
            placeholder="https://phones-accounts-jazz-gives.trycloudflare.com",
        )
        kunci_ai = st.text_input(
            "Kunci API / Password",
            type="password",
            placeholder="Kosongkan jika tidak ingin mengubah kunci lama",
        )
        col_simpan, col_uji = st.columns([1, 1])
        tombol_simpan_ai = col_simpan.form_submit_button("Simpan pengaturan AI", type="primary")
        tombol_uji_ai = col_uji.form_submit_button("Cek koneksi")

    if tombol_uji_ai:
        url_bersih = (url_ai or "").strip().rstrip("/")
        kunci_bersih = (kunci_ai or "").strip() or pengaturan_saat_ini["api_key"]
        if not url_bersih:
            st.error("Alamat web Cloudflare belum diisi.")
        elif not kunci_bersih:
            st.error("Kunci API / Password belum diisi.")
        else:
            try:
                uji_koneksi_ai(url_bersih, kunci_bersih)
                st.success("Koneksi ke Unsloth berhasil.")
            except ErrorAI as pesan_error:
                st.error(str(pesan_error))

    if tombol_simpan_ai:
        url_bersih = (url_ai or "").strip().rstrip("/")
        kunci_bersih = (kunci_ai or "").strip()
        if not kunci_bersih:
            kunci_bersih = pengaturan_saat_ini["api_key"]
        if not url_bersih:
            st.error("Alamat web Cloudflare belum diisi.")
        elif not kunci_bersih:
            st.error("Kunci API / Password belum diisi.")
        else:
            try:
                simpan_pengaturan_ai_ke_file(url_bersih, kunci_bersih)
                st.success("Pengaturan AI berhasil disimpan.")
                st.rerun()
            except Exception as pesan_error:
                st.error("Gagal menyimpan: " + str(pesan_error))
