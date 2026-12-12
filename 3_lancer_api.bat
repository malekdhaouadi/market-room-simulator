@echo off
chcp 65001 >nul
cd /d "%~dp0backend"
title Kairo - API (ne pas fermer)
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"
call conda activate kairo
echo === API sur http://localhost:8000/docs  (laisser cette fenetre ouverte) ===
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
