import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime, timedelta
import requests
import io

# Map
import folium
from folium.plugins import HeatMap, MarkerCluster
from streamlit_folium import st_folium

st.set_page_config(page_title="INTELKARHUTLA v2 – Deteksi Dini + Peta Interaktif", layout="wide")

# ---------- Sidebar: Branding & Pengaturan ----------
st.sidebar.title("⚖️ Branding Instansi")
instansi = st.sidebar.text_input("Nama Instansi", value="Seksi Intelijen Kejaksaan Negeri Palangka Raya")
nomor_dok = st.sidebar.text_input("Nomor Dokumen", value="R-INTEL/XXX/KRH/V/2025")
penanggung_jawab = st.sidebar.text_input("Penanggung Jawab", value="Kasi Intelijen")
penyusun = st.sidebar.text_input("Penyusun", value="CPNS Intel – Muhammad Daffa Meizar")
periode_hari = st.sidebar.slider("Periode Analisis (hari terakhir)", min_value=7, max_value=90, value=30)

st.title("INTELKARHUTLA v2 – Deteksi Dini Karhutla (Importer + Peta Interaktif)")
st.caption("Sumber data: unggah CSV / URL CSV (SIPONGI/FIRMS) → Analisis → Peta → Ekspor Lapinsus (RTF)")

# ---------- DATA LOADER ----------
st.subheader("1) Sumber Data Hotspot")
tab1, tab2 = st.tabs(["Unggah CSV", "Import dari URL CSV"])

expected_cols = ["date","lat","lon","kecamatan","confidence","source"]
df_hot = pd.DataFrame(columns=expected_cols)

def normalize_columns(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Coba terima format umum FIRMS/SIPONGI dan map ke schema standar."""
    cols = {c.lower().strip(): c for c in df_raw.columns}

    # Skema FIRMS umum: latitude, longitude, acq_date, confidence, etc.
    if "latitude" in cols and "longitude" in cols:
        df = pd.DataFrame()
        df["lat"] = df_raw[cols["latitude"]]
        df["lon"] = df_raw[cols["longitude"]]
        # tanggal
        if "acq_date" in cols:
            df["date"] = pd.to_datetime(df_raw[cols["acq_date"]], errors="coerce").dt.date
        elif "date" in cols:
            df["date"] = pd.to_datetime(df_raw[cols["date"]], errors="coerce").dt.date
        else:
            df["date"] = pd.NaT
        # confidence
        if "confidence" in cols:
            df["confidence"] = df_raw[cols["confidence"]].astype(str).str.lower()
        else:
            df["confidence"] = "medium"
        # source
        df["source"] = "FIRMS"
        # kecamatan (opsional kosong)
        df["kecamatan"] = ""
        return df[["date","lat","lon","kecamatan","confidence","source"]]

    # Skema standar app lama
    if set(expected_cols).issubset({c.lower() for c in df_raw.columns}):
        out = df_raw.copy()
        out.columns = [c.lower() for c in out.columns]
        out["date"] = pd.to_datetime(out["date"], errors="coerce").dt.date
        return out[expected_cols]

    # Fallback minimal: harus ada date, lat, lon
    lc = {c.lower(): c for c in df_raw.columns}
    if all(k in lc for k in ["date","lat","lon"]):
        out = pd.DataFrame()
        out["date"] = pd.to_datetime(df_raw[lc["date"]], errors="coerce").dt.date
        out["lat"] = df_raw[lc["lat"]]
        out["lon"] = df_raw[lc["lon"]]
        out["kecamatan"] = df_raw[lc["kecamatan"]] if "kecamatan" in lc else ""
        out["confidence"] = df_raw[lc["confidence"]].astype(str).str.lower() if "confidence" in lc else "medium"
        out["source"] = df_raw[lc["source"]] if "source" in lc else "SIPONGI"
        return out[expected_cols]

    raise ValueError("Format CSV tidak dikenali. Minimal harus ada kolom date, lat, lon atau format FIRMS.")

with tab1:
    st.write("Header standar app: **date, lat, lon, kecamatan, confidence, source**.")
    file = st.file_uploader("Pilih file CSV", type=["csv"], key="upload_csv")
    if file is not None:
        try:
            raw = pd.read_csv(file)
            df_hot = normalize_columns(raw)
            st.success(f"Data terbaca: {len(df_hot)} baris")
            st.dataframe(df_hot.head(20))
        except Exception as e:
            st.error(f"Gagal membaca CSV: {e}")

with tab2:
    st.write("Masukkan **URL CSV** (mis. hasil unduh FIRMS/SIPONGI). Pastikan aksesnya publik.")
    url = st.text_input("URL CSV")
    if st.button("Import dari URL") and url:
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            raw = pd.read_csv(io.BytesIO(r.content))
            df_hot = normalize_columns(raw)
            st.success(f"Import sukses: {len(df_hot)} baris")
            st.dataframe(df_hot.head(20))
        except Exception as e:
            st.error(f"Gagal import: {e}")

# ---------- HUMINT FORM ----------
st.subheader("2) Input HUMINT (opsional)")
col1, col2, col3 = st.columns(3)
with col1:
    humint_date = st.date_input("Tanggal", value=datetime.today())
    pelapor = st.text_input("Pelapor (inisial)", value="AR")
with col2:
    kec = st.text_input("Kecamatan (opsional)", value="Sabangau")
    lat_h = st.text_input("Lat (opsional)", value="")
with col3:
    lon_h = st.text_input("Lon (opsional)", value="")
    risiko = st.selectbox("Tingkat Risiko", ["rendah","sedang","tinggi"])

narasi = st.text_area("Narasi singkat HUMINT", value="Terlihat asap tipis di tepi kanal, diduga pembakaran lahan kecil.")
add_humint = st.button("Tambahkan HUMINT")

if "humint_list" not in st.session_state:
    st.session_state.humint_list = []
if add_humint:
    st.session_state.humint_list.append({
        "date": humint_date.isoformat() if hasattr(humint_date, "isoformat") else str(humint_date),
        "pelapor": pelapor.strip(),
        "kecamatan": kec.strip(),
        "lat": lat_h.strip(),
        "lon": lon_h.strip(),
        "narasi": narasi.strip(),
        "risiko": risiko
    })
    st.success("HUMINT ditambahkan.")
if st.session_state.humint_list:
    st.table(pd.DataFrame(st.session_state.humint_list))

st.markdown("---")

# ---------- ANALISIS ----------
st.subheader("3) Analisis Otomatis (MERAH / KUNING / HIJAU)")
c1, c2, c3 = st.columns(3)
with c1:
    thr_daily = st.number_input("Ambang harian/kec (MERAH jika ≥)", min_value=1, value=5)
with c2:
    thr_3day = st.number_input("Ambang akumulasi 3 hari (MERAH jika ≥)", min_value=1, value=10)
with c3:
    periode = st.slider("Periode analisis (hari)", min_value=7, max_value=90, value=periode_hari)

def classify_status(count_daily, count_3day):
    if (count_daily >= thr_daily) or (count_3day >= thr_3day):
        return "MERAH"
    elif (count_daily >= max(1, thr_daily-2)) or (count_3day >= max(1, thr_3day-4)):
        return "KUNING"
    else:
        return "HIJAU"

if not df_hot.empty:
    cutoff = datetime.today().date() - timedelta(days=periode)
    dff = df_hot[df_hot['date'] >= cutoff].copy()
    dff['date'] = pd.to_datetime(dff['date'], errors='coerce').dt.date
    today = datetime.today().date()
    last3 = today - timedelta(days=3)

    d_today = dff[dff['date'] == today].groupby("kecamatan").size().rename("count_today")
    d_3day = dff[(dff['date'] >= last3) & (dff['date'] <= today)].groupby("kecamatan").size().rename("count_3day")
    stats = pd.concat([d_today, d_3day], axis=1).fillna(0).astype(int).reset_index()

    stats["status"] = stats.apply(lambda r: classify_status(r.get("count_today",0), r.get("count_3day",0)), axis=1)
    st.dataframe(stats.sort_values(["status","count_3day","count_today"], ascending=[True, False, False]))

    def status_rank(s): return {"MERAH":0, "KUNING":1, "HIJAU":2}.get(s, 3)
    stats["rank"] = stats["status"].apply(status_rank)
    top_kec = stats.sort_values(["rank","count_3day","count_today"], ascending=[True, False, False]).head(3)["kecamatan"].tolist()
else:
    dff = pd.DataFrame()
    stats = pd.DataFrame()
    top_kec = []

st.markdown("---")

# ---------- PETA INTERAKTIF ----------
st.subheader("4) Peta Interaktif (Folium)")
if not dff.empty:
    # Tentukan pusat peta dari rata-rata koordinat
    center_lat = dff["lat"].mean() if "lat" in dff.columns else -2.2
    center_lon = dff["lon"].mean() if "lon" in dff.columns else 113.9
    m = folium.Map(location=[center_lat, center_lon], zoom_start=9, control_scale=True)

    # Cluster marker
    mc = MarkerCluster().add_to(m)
    for _, r in dff.iterrows():
        if pd.notnull(r.get("lat")) and pd.notnull(r.get("lon")):
            label = f"{r.get('date','')} | {r.get('kecamatan','')} | conf: {r.get('confidence','-')} | src: {r.get('source','-')}"
            folium.Marker([float(r['lat']), float(r['lon'])], tooltip=label).add_to(mc)

    # Heatmap (opsional)
    try:
        heat_data = dff[["lat","lon"]].dropna().astype(float).values.tolist()
        if heat_data:
            HeatMap(heat_data, radius=12, blur=20).add_to(m)
    except Exception:
        pass

    st_folium(m, width=1000, height=500)
else:
    st.info("Belum ada data untuk ditampilkan di peta. Unggah/Import data terlebih dahulu.")

st.markdown("---")

# ---------- EKSPOR RTF ----------
st.subheader("5) Ekspor Laporan Intelijen (RTF)")
judul = st.text_input("Judul Laporan", value="LAPORAN INTELIJEN KHUSUS (MINI) – DETEKSI DINI KARHUTLA")
tanggal = st.date_input("Tanggal Laporan", value=datetime.today())

def build_rtf_text():
    periode_txt = f"{periode} hari terakhir"
    info_lines, analisis_lines, perkiraan_lines, saran_lines = [], [], [], []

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
        if merah: analisis_lines.append("Wilayah status MERAH: " + ", ".join(merah) + ".")
        if kuning: analisis_lines.append("Wilayah status KUNING: " + ", ".join(kuning) + ".")
        if hijau: analisis_lines.append("Wilayah status HIJAU: " + ", ".join(hijau) + ".")
        if top_kec: analisis_lines.append("Fokus prioritas penanganan: " + ", ".join(top_kec) + ".")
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

    humint_lines = []
    if st.session_state.get("humint_list"):
        for i, h in enumerate(st.session_state["humint_list"], start=1):
            humint_lines.append(f"{i}. {h['date']} – {h['kecamatan']} – Pelapor: {h['pelapor']} – Risiko: {h['risiko']} – Narasi: {h['narasi']}")

    def esc(s): return s.replace("\\", "\\\\").replace("{","\{").replace("}","\}")

    sections = {
        "INSTANSI": instansi,
        "NOMOR": nomor_dok,
        "JUDUL": judul,
        "TANGGAL": tanggal.strftime("%d %B %Y") if hasattr(tanggal, "strftime") else str(tanggal),
        "PENANGGUNG_JAWAB": penanggung_jawab,
        "PENYUSUN": penyusun,
        "INFORMASI": "\line ".join([esc(x) for x in info_lines]) if info_lines else "-",
        "ANALISIS": "\line ".join([esc(x) for x in analisis_lines]) if analisis_lines else "-",
        "PERKIRAAN": "\line ".join([esc(x) for x in perkiraan_lines]) if perkiraan_lines else "-",
        "SARAN_TINDAK": "\line ".join([esc(x) for x in saran_lines]) if saran_lines else "-",
        "HUMINT": "\line ".join([esc(x) for x in humint_lines]) if humint_lines else "Tidak ada."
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
st.caption("© 2025 – INTELKARHUTLA v2. Gunakan data publik yang sah (SIPONGI/KLHK, FIRMS, dsb).")