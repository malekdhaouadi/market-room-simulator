@echo off
chcp 65001 >nul
cd /d "%~dp0frontend"
title Kairo - Frontend (ne pas fermer)
set "PATH=C:\Program Files\nodejs;%PATH%"
echo Version de Node utilisee :
node --version
if not exist node_modules call npm install
echo === Application sur http://localhost:5173  (laisser cette fenetre ouverte) ===
call npm run dev
pause
