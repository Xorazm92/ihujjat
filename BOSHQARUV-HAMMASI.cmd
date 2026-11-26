@echo off
chcp 65001 >nul
title iHujjat - Boshqaruv markazi
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0tools\python\python.exe" set "PY=%~dp0tools\python\python.exe"

:menu
cls
echo =========================================================
echo              iHujjat - Boshqaruv markazi
echo =========================================================
"%PY%" boshqaruv.py status
echo.
echo   1. Ishga tushirish (veb + bot)
echo   2. To'xtatish
echo   3. Qayta ishga tushirish
echo   4. Brauzerda ochish
echo   5. Holatni yangilash
echo   6. Chiqish
echo.
set "opt="
set /p opt="Tanlang (1-6): "
if "%opt%"=="1" ( "%PY%" boshqaruv.py start & start "" http://localhost:8888 & pause & goto menu )
if "%opt%"=="2" ( "%PY%" boshqaruv.py stop & pause & goto menu )
if "%opt%"=="3" ( "%PY%" boshqaruv.py restart & pause & goto menu )
if "%opt%"=="4" ( start "" http://localhost:8888 & goto menu )
if "%opt%"=="5" goto menu
if "%opt%"=="6" exit /b
goto menu
