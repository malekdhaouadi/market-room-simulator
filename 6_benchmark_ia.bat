@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Kairo - banc d essai IA
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"
call conda activate kairo
echo === Banc d essai des modeles IA (quelques minutes, telechargement Yahoo) ===
python benchmark_ia.py > "%~dp0resultat_benchmark.txt" 2>&1
type "%~dp0resultat_benchmark.txt"
echo.
echo === Termine. Tu peux fermer cette fenetre. ===
pause
