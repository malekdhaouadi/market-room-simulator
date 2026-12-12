@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Etape 1 : environnement Python 3.11 "kairo" + dependances backend ===
call "%USERPROFILE%\anaconda3\Scripts\activate.bat"
if errorlevel 1 ( echo Anaconda introuvable dans %USERPROFILE%\anaconda3 & pause & exit /b 1 )
call conda env list | findstr /b "kairo " >nul || call conda create -y -n kairo python=3.11
call conda activate kairo
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
echo.
echo === Termine. Verifie qu'il n'y a pas d'erreur rouge ci-dessus. ===
pause
