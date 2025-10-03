INTELKARHUTLA – Streamlit (MVP)
================================

Cara pakai (lokal):
1) Pastikan Python 3.9+ terpasang.
2) Install streamlit dan pandas (jika belum):
   pip install streamlit pandas
3) Jalankan aplikasi:
   streamlit run intelkarhutla_app.py
4) Upload 'sample_hotspots.csv' (atau CSV kamu sendiri dengan header: date,lat,lon,kecamatan,confidence,source)
5) Isi HUMINT form, atur threshold, lalu klik 'Generate Laporan (RTF)' untuk unduh Lapinsus mini.

Struktur kolom CSV hotspots:
- date (YYYY-MM-DD)
- lat (float)
- lon (float)
- kecamatan (string)
- confidence (low|medium|high)
- source (FIRMS|SIPONGI|BMKG|lainnya)

Catatan:
- RTF dipilih supaya bisa dibuat tanpa pustaka eksternal (Word bisa buka .rtf).
- Anda bisa mengedit branding instansi di sidebar aplikasi.
- File contoh: sample_hotspots.csv (dibuat otomatis).