INTELKARHUTLA v2 – Importer + Peta Interaktif
==============================================

Cara pakai (lokal):
1) Pastikan Python 3.9+ terpasang.
2) Install dependensi:
   pip install streamlit pandas requests folium streamlit-folium
3) Jalankan aplikasi:
   streamlit run intelkarhutla_app_v2.py

Sumber data:
- Unggah CSV (format standar app: date,lat,lon,kecamatan,confidence,source), ATAU
- Tempel URL CSV (mis. tautan unduh publik dari SIPONGI/FIRMS). App akan mencoba menormalkan format FIRMS:
  latitude, longitude, acq_date, confidence, ...

Fitur:
- Import CSV/URL → normalisasi kolom → analisis MERAH/KUNING/HIJAU.
- Peta interaktif (Folium): marker cluster + heatmap.
- HUMINT form → ikut dirangkum di laporan.
- Ekspor Lapinsus Mini (RTF) siap cetak/kirim.

Catatan:
- Beberapa situs memerlukan login/klik manual sebelum unduh CSV. Pastikan URL langsung ke berkas CSV.
- Jika kolom 'kecamatan' kosong (mis. dari FIRMS), Anda bisa mengisinya manual atau biarkan kosong.
- Gunakan sumber resmi dan cantumkan di laporan.