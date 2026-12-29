@echo off
title BiTabak
cd /d "%~dp0"
if not exist app.py goto cikart

set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY goto pythonyok

if exist ".venv\Scripts\python.exe" goto kur
echo Ilk kurulum yapiliyor, bu birkac dakika surebilir...
%PY% -m venv .venv
if errorlevel 1 goto hata

:kur
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto hata
".venv\Scripts\python.exe" app.py
pause
exit /b

:cikart
echo Once ZIP dosyasina sag tiklayip "Tumunu ayikla" de.
echo Sonra acilan klasordeki BASLAT dosyasina cift tikla.
pause
exit /b 1

:pythonyok
echo Bilgisayarda Python bulunamadi.
echo python.org adresinden Python indir. Kurarken "Add python.exe to PATH" kutusunu isaretle.
pause
exit /b 1

:hata
echo Kurulum tamamlanamadi. Internet baglantini kontrol edip tekrar dene.
echo Yine olmazsa bu penceredeki yaziyi kopyala.
pause
exit /b 1
