@echo off
title Z0 GitHub - jalankan laporan
cd /d "%~dp0"
echo ================================================
echo  Z0 GitHub - trigger workflow manual
echo ================================================
gh workflow run "Laporan Mancing Anak SD" -R risatuu111-web/z0-mining-log --ref main
if errorlevel 1 (
  echo Gagal trigger. Cek gh auth status.
  pause
  exit /b 1
)
echo.
echo OK. Tunggu 10 detik, cek status...
timeout /t 10 /nobreak >nul
gh run list -R risatuu111-web/z0-mining-log --limit 3
echo.
echo Raw link:
echo https://raw.githubusercontent.com/risatuu111-web/z0-mining-log/main/log-laporan.txt
pause
