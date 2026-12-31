@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0.."

title Music Visualizer - Kurulum Sihirbazi

echo ============================================================
echo   Music Visualizer - Otomatik Windows Kurulumu
echo ============================================================
echo.

REM 1. Python 3 bul (PATH'te olmasa bile standart klasorlerde ara)
set "PY_EXE="

where py >nul 2>nul
if %errorlevel%==0 (
    for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do (
        if exist "%%P" set "PY_EXE=%%P"
    )
)

if not defined PY_EXE (
    for /f "delims=" %%P in ('where python 2^>nul') do (
        echo %%P | findstr /i "WindowsApps" >nul
        if errorlevel 1 (
            if not defined PY_EXE set "PY_EXE=%%P"
        )
    )
)

if not defined PY_EXE (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
        if exist "%%D\python.exe" set "PY_EXE=%%D\python.exe"
    )
)

if not defined PY_EXE (
    for /d %%D in ("C:\Python3*") do (
        if exist "%%D\python.exe" set "PY_EXE=%%D\python.exe"
    )
)

if not defined PY_EXE (
    echo [!] Bilgisayarda Python 3 bulunamadi.
    echo.
    where winget >nul 2>nul
    if %errorlevel%==0 (
        set /p INSTALL_PY="Python 3 otomatik olarak (winget ile) kurulsun mu? [E/H]: "
        if /i "!INSTALL_PY!"=="E" (
            echo Python 3 indiriliyor ve kuruluyor...
            winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
            echo.
            echo Kurulum tamamlandiktan sonra bu setup.bat dosyasini yeniden calistirin.
            pause
            exit /b 0
        )
    )
    echo Lutfen https://www.python.org/downloads/ adresinden Python 3 kurup
    echo "Add python.exe to PATH" secenegini isaretledikten sonra tekrar calistirin.
    pause
    exit /b 1
)

echo [1/4] Python bulundu: "!PY_EXE!"

REM 2. Sanal ortam (.venv) olustur
if not exist ".venv\Scripts\python.exe" (
    echo [2/4] Sanal ortam (.venv) olusturuluyor...
    "!PY_EXE!" -m venv .venv
    if errorlevel 1 (
        echo HATA: Sanal ortam olusturulamadi.
        pause
        exit /b 1
    )
) else (
    echo [2/4] Mevcut sanal ortam (.venv) kullaniliyor...
)

REM 3. Kutuphaneleri kur
echo [3/4] Gerekli kutuphaneler kuruluyor (FastAPI, PyWebView, yt-dlp)...
".venv\Scripts\pip.exe" install --upgrade pip >nul 2>nul
".venv\Scripts\pip.exe" install -r requirements.txt
if errorlevel 1 (
    echo.
    echo HATA: Paketler kurulurken sorun olustu. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)

REM 4. Masaustu kisayolu olustur
echo [4/4] Masaustu kisayolu olusturuluyor...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$desk = [Environment]::GetFolderPath('Desktop'); " ^
  "$lnk = $ws.CreateShortcut((Join-Path $desk 'Music Visualizer.lnk')); " ^
  "$lnk.TargetPath = 'wscript.exe'; " ^
  "$lnk.Arguments = '\"' + (Join-Path (Get-Location) 'desktop\MusicVisualizer.vbs') + '\"'; " ^
  "$lnk.WorkingDirectory = (Get-Location).Path; " ^
  "$lnk.IconLocation = 'shell32.dll,116'; " ^
  "$lnk.Description = 'Music Visualizer - PC & Telefon'; " ^
  "$lnk.Save()" >nul 2>nul

echo.
echo ============================================================
echo   Kurulum basariyla tamamlandi!
echo   - Masaustune "Music Visualizer" kisayolu eklendi.
echo   - Isteginiz zaman desktop\MusicVisualizer.vbs ile de acabilirsiniz.
echo ============================================================
echo.

set /p RUN_NOW="Uygulama simdi baslatilsin mi? [E/H] (Varsayilan E): "
if /i "!RUN_NOW!"=="H" (
    exit /b 0
)

start "" wscript.exe "%CD%\desktop\MusicVisualizer.vbs"
exit /b 0
