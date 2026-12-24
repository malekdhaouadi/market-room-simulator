@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Etape 2 : creation de l'utilisateur "pif" et de la base "pif_db" ===
set PSQL=
for /d %%D in ("C:\Program Files\PostgreSQL\*") do if exist "%%D\bin\psql.exe" set PSQL="%%D\bin\psql.exe"
if not defined PSQL ( echo PostgreSQL introuvable dans C:\Program Files\PostgreSQL. Installe-le d'abord. & pause & exit /b 1 )
echo On va te demander le mot de passe de l'utilisateur "postgres" choisi a l'installation.
%PSQL% -U postgres -h localhost -c "CREATE ROLE pif LOGIN PASSWORD 'pif_password';"
%PSQL% -U postgres -h localhost -c "CREATE DATABASE pif_db OWNER pif;"
echo.
echo === Termine. "already exists" n'est pas grave si tu relances le script. ===
pause
