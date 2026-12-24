@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Kairo - donnees et modeles assurance
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"
call conda activate kairo
echo === Telechargement freMTPL2 + INSEE et entrainement (5 a 10 minutes) ===
python entrainer_assurance.py > "%~dp0resultat_assurance.txt" 2>&1
type "%~dp0resultat_assurance.txt"
echo.
echo === Termine. Tu peux fermer cette fenetre. ===
pause
