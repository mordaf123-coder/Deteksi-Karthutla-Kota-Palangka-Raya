import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime, timedelta

st.set_page_config(page_title="INTELKARHUTLA – Deteksi Dini Intelijen Kejaksaan", layout="wide")

# --- Sidebar: Branding & Pengaturan ---
st.sidebar.title("⚖️ Branding Instansi")
instansi = st.sidebar.text_input("Nama Instansi", value="Seksi Intelijen Kejaksaan Negeri Palangka Raya")
nomor_dok = st.sidebar.text_input("Nomor Dokumen", value="R-INTEL/XXX/KRH/V/2025")
penanggung_jawab = st.sidebar.text_input("Penanggung Jawab", value="Kasi Intelijen")
penyusun = st.sidebar.text_input("Penyusun", value="CPNS Intel – Muhammad Daffa Meizar")
periode_hari = st.sidebar.slider("Periode Analisis (hari terakhir)", min_value=7, max_value=60, value=30)

st.title("INTELKARHUTLA – Deteksi Dini Karhutla (MVP)")
st.caption("Muat data hotspot + HUMINT → Analisis otomatis → Ekspor Lapinsus Mini (RTF)")

# --- Kolom utama: unggah data dan form HUMINT ---
col1, col2 = st.columns([2,1])

with col1:
    st.subheader("1) Unggah Data Hotspots (CSV)")
    st.write("Header yang diharapkan: **date, lat, lon, kecamatan, confidence, source**")
    file = st.file_uploader("Pilih file CSV", type=["csv"])
    df_hot = pd.DataFrame(columns=["date","lat","lon","kecamatan","confidence","source"])
    if file is not None:
        try:
            df_hot = pd.read_csv(file)
            # Normalisasi tipe
            if 'date' in df_hot.columns:
                df_hot['date'] = pd.to_datetime(df_hot['date'], errors='coerce').dt.date
            st.success(f"Data terbaca: {len(df_hot)} baris")
            st.dataframe(df_hot.head(20))
        except Exception as e:
            st.error(f"Gagal membaca CSV: {e}")

with col2:
    st.subheader("2) Input HUMINT (opsional)")
    st.write("Laporan cepat dari masyarakat/perangkat kelurahan.")
    humint_date = st.date_input("Tanggal", value=datetime.today())
    pelapor = st.text_input("Pelapor (inisial)", value="AR")
    kec = st.text_input("Kecamatan", value="Sabangau")
    lat = st.text_input("Lat (opsional)", value="")
    lon = st.text_input("Lon (opsional)", value="")
    narasi = st.text_area("Narasi singkat", value="Terlihat asap tipis di tepi kanal, diduga pembakaran lahan kecil.")
    risiko = st.selectbox("Tingkat Risiko", ["rendah","sedang","tinggi"])
    add_humint = st.button("Tambahkan ke daftar HUMINT")

    if "humint_list" not in st.session_state:
        st.session_state.humint_list = []

    if add_humint:
        st.session_state.humint_list.append({
            "date": humint_date.isoformat() if hasattr(humint_date, "isoformat") else str(humint_date),
            "pelapor": pelapor.strip(),
            "kecamatan": kec.strip(),
            "lat": lat.strip(),
            "lon": lon.strip(),
            "narasi": narasi.strip(),
            "risiko": risiko
        })
        st.success("HUMINT ditambahkan.")

    if st.session_state.humint_list:
        st.write("**Daftar HUMINT:**")
        st.table(pd.DataFrame(st.session_state.humint_list))

st.markdown("---")

# --- Analisis sederhana ---
st.subheader("3) Analisis Otomatis (MERAH / KUNING / HIJAU)")
default_threshold_daily = 5
default_threshold_3day = 10

c1, c2, c3 = st.columns(3)
with c1:
    thr_daily = st.number_input("Ambang harian per kecamatan (MERAH jika ≥ ambang)", min_value=1, value=default_threshold_daily)
with c2:
    thr_3day = st.number_input("Ambang akumulasi 3 hari (MERAH jika ≥ ambang)", min_value=1, value=default_threshold_3day)
with c3:
    fokus_kecamatan = st.text_input("Fokus kecamatan (opsional, pisahkan koma)", value="Sabangau,Bukit Batu,Tangkiling")

def classify_status(count_daily, count_3day):
    if (count_daily >= thr_daily) or (count_3day >= thr_3day):
        return "MERAH"
    elif (count_daily >= max(1, thr_daily-2)) or (count_3day >= max(1, thr_3day-4)):
        return "KUNING"
    else:
        return "HIJAU"

# Filter periode
if not df_hot.empty:
    cutoff = datetime.today().date() - timedelta(days=periode_hari)
    dff = df_hot[df_hot['date'] >= cutoff].copy()
    if 'kecamatan' in dff.columns and 'date' in dff.columns:
        # Hitung per kecamatan hari ini & 3 hari terakhir
        today = datetime.today().date()
        last3 = today - timedelta(days=3)

        # daily counts
        d_today = dff[dff['date'] == today].groupby("kecamatan").size().rename("count_today")
        # 3-day counts
        d_3day = dff[(dff['date'] >= last3) & (dff['date'] <= today)].groupby("kecamatan").size().rename("count_3day")

        stats = pd.concat([d_today, d_3day], axis=1).fillna(0).astype(int).reset_index()
        st.write("**Ringkasan Per-Kecamatan (periode terkini):**")
        st.dataframe(stats.sort_values(["count_3day","count_today"], ascending=[False, False]))

        # Klasifikasi
        def status_rank(s):
            return {"MERAH":0, "KUNING":1, "HIJAU":2}.get(s, 3)
        stats["status"] = stats.apply(lambda r: classify_status(r.get("count_today",0), r.get("count_3day",0)), axis=1)
        stats["rank"] = stats["status"].apply(status_rank)
        top_kec = stats.sort_values(["rank","count_3day","count_today"], ascending=[True, False, False]).head(3)["kecamatan"].tolist()
    else:
        dff = pd.DataFrame()
        stats = pd.DataFrame()
        top_kec = []
else:
    dff = pd.DataFrame()
    stats = pd.DataFrame()
    top_kec = []

# --- Generate Laporan (RTF) ---
st.subheader("4) Ekspor Laporan Intelijen (RTF)")
judul = st.text_input("Judul Laporan", value="LAPORAN INTELIJEN KHUSUS (MINI) – DETEKSI DINI KARHUTLA")
tanggal = st.date_input("Tanggal Laporan", value=datetime.today())

def build_rtf_text():
    # Build content sections
    periode_txt = f"{periode_hari} hari terakhir"
    info_lines = []
    analisis_lines = []
    perkiraan_lines = []
    saran_lines = []

    # INFORMASI
    if not dff.empty:
        total = len(dff)
        by_kec = dff.groupby("kecamatan").size().sort_values(ascending=False).to_dict()
        info_lines.append(f"Data hotspot yang dihimpun dalam {periode_txt} berjumlah {total} titik, tersebar pada kecamatan: " +
                          ", ".join([f"{k} ({v})" for k,v in by_kec.items()]))
        sources = dff['source'].dropna().unique().tolist() if 'source' in dff.columns else []
        if sources:
            info_lines.append("Sumber data: " + ", ".join(sources) + ".")
    else:
        info_lines.append("Belum ada data hotspot pada periode ini.")

    if st.session_state.get("humint_list"):
        info_lines.append(f"Dihimpun HUMINT sebanyak {len(st.session_state['humint_list'])} laporan (ringkas).")

    # ANALISIS
    if not stats.empty:
        merah = stats[stats["status"]=="MERAH"]["kecamatan"].tolist()
        kuning = stats[stats["status"]=="KUNING"]["kecamatan"].tolist()
        hijau = stats[stats["status"]=="HIJAU"]["kecamatan"].tolist()
        if merah:
            analisis_lines.append("Wilayah status MERAH: " + ", ".join(merah) + ".")
        if kuning:
            analisis_lines.append("Wilayah status KUNING: " + ", ".join(kuning) + ".")
        if hijau:
            analisis_lines.append("Wilayah status HIJAU: " + ", ".join(hijau) + ".")
        if top_kec:
            analisis_lines.append("Fokus prioritas penanganan: " + ", ".join(top_kec) + ".")
    else:
        analisis_lines.append("Belum cukup data untuk klasifikasi status wilayah.")

    # PERKIRAAN
    perkiraan_lines.append("Apabila tidak dilakukan langkah pencegahan, potensi peningkatan titik api dalam 1–2 minggu ke depan tetap terbuka, terutama pada wilayah prioritas.")
    perkiraan_lines.append("Faktor cuaca (angin/kemarau), praktik pembukaan lahan, dan aktivitas pembakaran non-terkendali berpengaruh terhadap eskalasi.")

    # SARAN TINDAK
    if top_kec:
        saran_lines.append("1) Koordinasi segera dengan BPBD/Manggala Agni untuk patroli terpadu di: " + ", ".join(top_kec) + ".")
    else:
        saran_lines.append("1) Koordinasi dengan BPBD/Manggala Agni untuk patroli terpadu di wilayah yang terindikasi rawan.")
    saran_lines.append("2) Penggalangan masyarakat (RT/RW/kelurahan) untuk pelaporan dini dan imbauan larangan membakar lahan.")
    saran_lines.append("3) Edukasi hukum (UU Lingkungan Hidup, UU Perkebunan, KUHP Nasional) terkait ancaman pidana Karhutla.")
    saran_lines.append("4) Monitoring harian terhadap data hotspot (BMKG/SIPONGI/FIRMS) dan pemutakhiran peta rawan.")
    saran_lines.append("5) Dokumentasi dan arsip digital setiap temuan serta tindak lanjutnya.")

    # HUMINT detail (opsional ringkasan)
    humint_lines = []
    if st.session_state.get("humint_list"):
        for i, h in enumerate(st.session_state["humint_list"], start=1):
            humint_lines.append(f"{i}. {h['date']} – {h['kecamatan']} – Pelapor: {h['pelapor']} – Risiko: {h['risiko']} – Narasi: {h['narasi']}")

    # Compose RTF (basic RTF format)
    def rtf_escape(s):
        return s.replace("\\", "\\\\").replace("{","\{").replace("}","\}")

    sections = {
        "INSTANSI": instansi,
        "NOMOR": nomor_dok,
        "JUDUL": judul,
        "TANGGAL": tanggal.strftime("%d %B %Y") if hasattr(tanggal, "strftime") else str(tanggal),
        "PENANGGUNG_JAWAB": penanggung_jawab,
        "PENYUSUN": penyusun,
        "INFORMASI": "\line ".join([rtf_escape(x) for x in info_lines]) if info_lines else "-",
        "ANALISIS": "\line ".join([rtf_escape(x) for x in analisis_lines]) if analisis_lines else "-",
        "PERKIRAAN": "\line ".join([rtf_escape(x) for x in perkiraan_lines]) if perkiraan_lines else "-",
        "SARAN_TINDAK": "\line ".join([rtf_escape(x) for x in saran_lines]) if saran_lines else "-",
        "HUMINT": "\line ".join([rtf_escape(x) for x in humint_lines]) if humint_lines else "Tidak ada."
    }

    rtf = rf"""{{
tf1nsi\deff0
{{onttbl{{0 Arial;}}}}
0s22
 {sections['INSTANSI']}0\line
Nomor: {sections['NOMOR']}\line
Tanggal: {sections['TANGGAL']}\line
Pj: {sections['PENANGGUNG_JAWAB']} \line
Penyusun: {sections['PENYUSUN']} \line
\line
\pard\qc {sections['JUDUL']}0\par
\pard\qj
\line
 I. INFORMASI0\line
{sections['INFORMASI']}\line
\line
 II. ANALISIS0\line
{sections['ANALISIS']}\line
\line
 III. PERKIRAAN0\line
{sections['PERKIRAAN']}\line
\line
 IV. SARAN TINDAK0\line
{sections['SARAN_TINDAK']}\line
\line
 Lampiran HUMINT (ringkas):0\line
{sections['HUMINT']}\line
\par
}}"""
    return rtf.encode("utf-8")

if st.button("Generate Laporan (RTF)"):
    rtf_bytes = build_rtf_text()
    st.download_button(
        "Unduh RTF",
        data=rtf_bytes,
        file_name="LAPINSUS_MINI_KARHUTLA.rtf",
        mime="application/rtf"
    )

st.markdown("---")
st.caption("© 2025 – INTELKARHUTLA (MVP). Data menggunakan sumber sekunder yang sah dan HUMINT teranotasi.")