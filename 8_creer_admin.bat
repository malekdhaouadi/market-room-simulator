@echo off
chcp 65001 >nul
cd /d "%~dp0backend"
title Kairo - creation du compte administrateur
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"
call conda activate kairo
echo === Creation du compte administrateur ===
python -m scripts.creer_admin
echo.
echo Les identifiants sont dans identifiants_test.txt (dossier du projet).
echo === Termine. Tu peux fermer cette fenetre. ===
pause
