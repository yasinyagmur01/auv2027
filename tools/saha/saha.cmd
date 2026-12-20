@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
REM ============================================================
REM  saha - TEK KOMUT. Jetson'i bulur, zinciri dogrular, rapor verir.
REM
REM  Iki baglanti yolu var, komut hangisinin canli oldugunu KENDI bulur:
REM    uzaktan      laptop modem agindaysa  -> Jetson 192.168.3.30
REM    laboratuvar  laptop ethernet + fiber converter ile arac
REM                 segmentindeyse          -> Jetson 192.168.2.135
REM
REM  saha            : baslat + dogrula, sonra menu
REM  saha bekle 120  : FC icin 120 sn bekle (tup / soguk acilis)
REM  saha menu       : dogrudan menu, baslatma/onarma yapma
REM  saha hazirlik   : yalniz hazirlik hukmu
REM  saha yigin      : yigin durumu
REM  saha gorev      : on kosulu sor
REM  saha basla      : GOREVI BASLAT (once kontrol, sonra elle onay)
REM  saha izle       : gorev adimlarini canli izle
REM  saha iptal      : gorevi iptal et
REM  saha kabuk      : Jetson kabugu
REM  saha dur        : ACIL DURDURMA - araci DISARM et
REM ============================================================
set KULLANICI=qayra
set GIRIS=~/auv2027/tools/saha/saha_giris.sh
set MENU=~/auv2027/tools/saha/saha_menu.sh
set YIGIN=~/auv2027/tools/saha/yigin.sh
set GOREV=~/auv2027/tools/saha/gorev.sh

REM --- ACIL DURDURMA: Jetson'a hic ugramaz, dogrudan FC'ye gider ---
if /i "%1"=="dur" goto :dur

REM --- Jetson'i bul: once modem agi, sonra arac segmenti ---
set JIP=
echo.
echo   Jetson araniyor...
for %%A in (192.168.3.30 192.168.2.135) do (
  if not defined JIP (
    ping -n 1 -w 1200 %%A >nul 2>&1
    if not errorlevel 1 (
      set JIP=%%A
      echo   bulundu: %%A
    )
  )
)
if not defined JIP goto :ulasilamadi

if /i "%JIP%"=="192.168.3.30"  echo   yol: modem agi ^(uzaktan^)
if /i "%JIP%"=="192.168.2.135" echo   yol: arac segmenti ^(ethernet + fiber^)
set HEDEF=%KULLANICI%@%JIP%

if /i "%1"=="menu"     goto :menu
if /i "%1"=="hazirlik" goto :hazirlik
if /i "%1"=="yigin"    goto :yiginDurum
if /i "%1"=="gorev"    goto :gorevKontrol
if /i "%1"=="basla"    goto :gorevBasla
if /i "%1"=="izle"     goto :gorevIzle
if /i "%1"=="iptal"    goto :gorevIptal
if /i "%1"=="kabuk"    goto :kabuk
if /i "%1"=="bekle"    goto :bekle
goto :baslat

:baslat
ssh -t %HEDEF% "bash %GIRIS%"
goto :son

:bekle
if "%2"=="" (echo   Kullanim: saha bekle ^<saniye^> & goto :son)
ssh -t %HEDEF% "bash %GIRIS% --fc-bekle %2"
goto :son

:menu
ssh -t %HEDEF% "bash %MENU%"
goto :son

:hazirlik
ssh -t %HEDEF% "cd ~/auv2027/ros2_ws && . /opt/ros/humble/setup.bash && . install/setup.bash && ros2 run auv_bringup hazirlik"
goto :son

:yiginDurum
ssh -t %HEDEF% "bash %YIGIN% durum"
goto :son

:gorevKontrol
ssh -t %HEDEF% "bash %GOREV% kontrol"
goto :son

:gorevBasla
ssh -t %HEDEF% "bash %GOREV% basla"
goto :son

:gorevIzle
ssh -t %HEDEF% "bash %GOREV% izle"
goto :son

:gorevIptal
ssh -t %HEDEF% "bash %GOREV% iptal"
goto :son

:kabuk
ssh -t %HEDEF% "bash -l"
goto :son

:dur
echo.
echo   ACIL DURDURMA - arac DISARM ediliyor
echo.
python "%~dp0..\dur.py"
goto :son

:ulasilamadi
echo.
echo   JETSON'A ULASILAMIYOR. Iki adresin ikisi de cevap vermedi:
echo     192.168.3.30    modem agi   ^(uzaktan calisirken^)
echo     192.168.2.135   arac segmenti ^(laboratuvar / havuz^)
echo.
echo   Sirayla kontrol et:
echo     1. Jetson'a enerji geliyor mu, acilmis mi ^(~30 sn surer^)
echo     2. Uzaktan calisiyorsan: laptop ve Jetson ayni modemde mi
echo     3. Laboratuvardaysan: ethernet kablosu ve fiber converter takili mi,
echo        converter'in iki ucunda da isik var mi
echo     4. Laptop adresi dogru mu: ipconfig
echo        modem agi icin 192.168.3.x, arac segmenti icin 192.168.2.1
echo.
exit /b 2

:son
endlocal
