@echo off
chcp 65001 >nul
cd /d "%~dp0backend"
title Kairo - tests
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"
call conda activate kairo
if not exist "%~d0\tmp" mkdir "%~d0\tmp"
echo === Installation des outils de test (pytest) ===
pip install -q -r requirements-dev.txt
echo === Lancement des tests (resultat aussi dans resultat_tests.txt) ===
python -m pytest -q > "%~dp0resultat_tests.txt" 2>&1
type "%~dp0resultat_tests.txt"
echo.
echo === Termine. Tu peux fermer cette fenetre. ===
pause
