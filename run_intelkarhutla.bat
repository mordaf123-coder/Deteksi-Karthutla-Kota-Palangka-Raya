\
    @echo off
    setlocal enabledelayedexpansion
    set APP=%1
    if "%APP%"=="" set APP=intelkarhutla_app_v2.py
    echo ==^> Creating venv .venv (if not exists)
    if not exist .venv (
        py -m venv .venv
    )
    echo ==^> Activating venv and installing deps
    call .venv\Scripts\activate
    python -m pip install --upgrade pip
    rem base deps for v1
    pip install streamlit pandas
    rem extras for v2
    pip install requests folium streamlit-folium
    echo ==^> Launching Streamlit app: %APP%
    streamlit run "%APP%"
