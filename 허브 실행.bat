@echo off
chcp 65001 >nul
cd /d "%~dp0"
set OUTCOMES_LOCAL=1
start "" http://localhost:8612
python -m streamlit run app\streamlit_app.py --server.port 8612
