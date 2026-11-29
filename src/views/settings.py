import streamlit as st

from core.autentikasi import ErrorAutentikasi, GudangAkun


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
