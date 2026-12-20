#!/usr/bin/env bash
# =============================================================================
# SAHA BASLATMA + DOGRULAMA (2027) — Jetson'da calisir, kontrol PC'sinden
# `saha` komutuyla tetiklenir.
#
# NE YAPAR: zinciri sirayla dogrular, bozuk halkayi ONARIR, sonunda
#           HAZIR / SORUN raporu ve numarali yapilacaklar listesi verir.
# NE YAPMAZ: ARM etmez, motor/servo surmez, FC parametresi YAZMAZ, gorev
#            baslatmaz, ag ayarini kalici degistirmez. Saglikli halkaya
#            DOKUNMAZ — calisan bir yigini bosuna oldurmesin.
#
# Belirleyici olcut servis durumu DEGIL. Servisler "active" gorunup telemetri
# hic akmayabilir (2026'da tam bunu yasadik). Bu yuzden D adiminda gercekten
# MAVLink heartbeat okunur, F adiminda yigin kendi hazirlik hukmunu verir.
#
#   bash saha_baslat.sh                 # FC icin 60 sn bekler
#   bash saha_baslat.sh --fc-bekle 120  # tup / soguk acilis
#   bash saha_baslat.sh --onarma-yok    # yalniz rapor, hicbir sey baslatma
#
# Cikis kodu: 0 = HAZIR · 1 = SORUN VAR
# =============================================================================
# DIKKAT: 'set -u' yok — ROS setup.bash unbound degisken kullanir.

ARAC_IFACE="enP7p1s0"        # arac segmenti: 192.168.2.x, FC bu tarafta
LAPTOP_IFACE="enP8p1s0"      # modem agi: 192.168.3.30, SSH bu taraftan gelir
FC_IP="192.168.2.20"
DEPO="$HOME/auv2027"
WS="$DEPO/ros2_ws"

FC_BEKLE=60
ONAR=1

while [ $# -gt 0 ]; do
  case "$1" in
    --fc-bekle)   FC_BEKLE="$2"; shift 2 ;;
    --onarma-yok) ONAR=0; shift ;;
    -h|--help)    sed -n '2,25p' "$0"; exit 0 ;;
    *)            echo "Bilinmeyen secenek: $1"; exit 2 ;;
  esac
done

if [ -t 1 ]; then
  Y=$'\e[32m'; K=$'\e[31m'; S=$'\e[33m'; M=$'\e[36m'; G=$'\e[90m'; N=$'\e[0m'; B=$'\e[1m'
else
  Y=; K=; S=; M=; G=; N=; B=
fi

SORUN=0
declare -a YAPILACAK
ok()    { echo "  ${Y}OK${N}  $1"; }
uyar()  { echo "  ${S}!${N}   $1"; }
kotu()  { echo "  ${K}X${N}   $1"; SORUN=1; }
bilgi() { echo "  ${G}·${N}   $1"; }
adim()  { echo; echo "${B}${M}$1${N}"; }
yap()   { YAPILACAK+=("$1"); }

if ! sudo -n true 2>/dev/null; then
  ONAR=0
  SUDO_YOK=1
fi

echo "${B}=====================================================${N}"
echo "${B}   AUV 2027 — SAHA BASLATMA + DOGRULAMA${N}  $(date '+%Y-%m-%d %H:%M:%S')"
echo "${B}=====================================================${N}"
bilgi "host $(hostname)  ·  acik kalma suresi $(uptime -p 2>/dev/null)"
[ -n "$SUDO_YOK" ] && uyar "sudo sifre istiyor -> onarma kapali, yalniz rapor"
[ "$ONAR" = "0" ] && [ -z "$SUDO_YOK" ] && bilgi "onarma kapali (--onarma-yok)"

# Saat 1970'te takiliysa her zaman damgasi ve her log anlamsiz olur.
YIL=$(date +%Y)
if [ "$YIL" -lt 2020 ]; then
  kotu "Jetson saati $YIL yilinda — RTC pili tutmuyor"
  yap "Laptoptan saati ayarla:  sudo date -s '<tarih saat>' && sudo hwclock -w"
fi

# ------------------------------------------------------------- A) fiziksel ag
adim "A) Ag / fiziksel baglanti"
iface_bak() {
  local ad="$1" etiket="$2" zorunlu="$3"
  if [ ! -e "/sys/class/net/$ad" ]; then
    kotu "$ad ($etiket) arayuzu YOK — tasiyici kart / surucu sorunu"
    yap "Jetson'u yeniden baslat; surmezse tasiyici karti kontrol et."
    return
  fi
  local c r
  c=$(cat "/sys/class/net/$ad/carrier" 2>/dev/null)
  r=$(cat "/sys/class/net/$ad/statistics/rx_packets" 2>/dev/null)
  if [ "$c" != "1" ]; then
    if [ "$zorunlu" = "1" ]; then
      kotu "$ad ($etiket) link YOK (carrier=0) — kablo takili degil ya da karsi uc enerjisiz"
      yap "$etiket ethernet kablosunu ve karsi ucun beslemesini kontrol et."
    else
      uyar "$ad ($etiket) link yok (carrier=0)"
    fi
  elif [ "${r:-0}" -eq 0 ]; then
    # 2026'da yasanan tuzak: bakir taraf link verir, fiber tarafi oludur.
    kotu "$ad ($etiket) link VAR ama hic paket GELMEMIS (rx_packets=0)"
    yap "Media converter tuzagi: bakir link 'up' gorunur, fiber tarafi olu olabilir."
    yap "Converter A/B eslemesini ve fiber ucunu kontrol et. rx_packets > 0 olmali."
  else
    ok "$ad ($etiket) link var, rx_packets=$r"
  fi
}
iface_bak "$ARAC_IFACE"   "arac segmenti 192.168.2.x" 1
iface_bak "$LAPTOP_IFACE" "modem agi 192.168.3.30"    0

# ---------------------------------------------------------------------- B) FC
adim "B) Ucus kontrolcusu (CUAV V6X @ $FC_IP)"
FC_VAR=0
if ping -c1 -W1 "$FC_IP" >/dev/null 2>&1; then
  ok "FC $FC_IP cevap veriyor"
  FC_VAR=1
else
  echo -n "  ${G}·${N}   FC henuz yok, ${FC_BEKLE} sn bekleniyor "
  for _ in $(seq 1 "$FC_BEKLE"); do
    if ping -c1 -W1 "$FC_IP" >/dev/null 2>&1; then FC_VAR=1; break; fi
    echo -n "."
    sleep 1
  done
  echo
  if [ "$FC_VAR" = "1" ]; then
    ok "FC $FC_IP geldi"
  else
    kotu "FC $FC_IP ${FC_BEKLE} sn icinde gelmedi"
    yap "FC beslemesini, FC-hub ethernet kablosunu ve hub portunu kontrol et."
    yap "FC ag ayari: NET_DHCP=0, NET_IPADDR=$FC_IP (USB + QGC ile bakilir)."
  fi
fi

# ----------------------------------------------------------- C) mavlink-router
adim "C) mavlink-router (FC -> QGC / ROS / panel dagiticisi)"
router_durum() { systemctl is-active mavlink-router 2>/dev/null; }
if [ "$(router_durum)" = "active" ]; then
  ok "mavlink-router aktif"
elif [ "$FC_VAR" != "1" ]; then
  kotu "mavlink-router aktif degil ($(router_durum)) — ama once FC gelmeli"
  yap "FC erisimi duzelince router kendiliginden baslar (Restart=always)."
elif [ "$ONAR" = "1" ]; then
  uyar "mavlink-router aktif degil ($(router_durum)) -> yeniden baslatiliyor"
  sudo -n systemctl restart mavlink-router 2>/dev/null
  for _ in $(seq 1 20); do
    [ "$(router_durum)" = "active" ] && break
    sleep 1
  done
  if [ "$(router_durum)" = "active" ]; then
    ok "mavlink-router basladi"
  else
    kotu "mavlink-router baslatilamadi"
    yap "Log: journalctl -u mavlink-router -n 40"
  fi
else
  kotu "mavlink-router aktif degil ($(router_durum)) — onarma kapali"
fi

# -------------------------------------------------- D) telemetri GERCEKTEN akiyor mu
# Belirleyici olcut. Servis "active" olup telemetri hic akmayabilir; 2026'da
# tam bu oldu. Burada gercek bir heartbeat okunur.
adim "D) MAVLink telemetrisi (tcp:127.0.0.1:5760)"
TELEMETRI=$(python3 - <<'PYEOF' 2>/dev/null
try:
    from pymavlink import mavutil
except ImportError:
    print("pymavlink-yok"); raise SystemExit
try:
    m = mavutil.mavlink_connection('tcp:127.0.0.1:5760',
                                   source_system=250, source_component=190)
    hb = m.wait_heartbeat(timeout=10)
    if hb is None:
        print("heartbeat-yok")
    else:
        print("var sysid=%d kip=%s armed=%s"
              % (m.target_system, m.flightmode, bool(m.motors_armed())))
except Exception as e:
    print("hata: %s" % e)
PYEOF
)
case "$TELEMETRI" in
  var*)          ok "telemetri AKIYOR — ${TELEMETRI#var }" ;;
  heartbeat-yok) kotu "TCP 5760 acik ama 10 sn'de heartbeat GELMEDI"
                 yap "Router FC'yi bulamamis. journalctl -u mavlink-router -n 40"
                 yap "FC ethernet ucu: NET_P1_TYPE=2 (UDP Server), port 14550." ;;
  pymavlink-yok) kotu "pymavlink kurulu degil — telemetri dogrulanamiyor"
                 yap "pip3 install --user pymavlink" ;;
  *)             kotu "telemetri okunamadi: $TELEMETRI"
                 yap "mavlink-router calisiyor mu, TCP 5760 dinliyor mu bak: ss -ltn | grep 5760" ;;
esac

# --------------------------------------------------------------- E) ROS yigini
adim "E) ROS 2 yigini (auv2027)"
YIGIN_PID=$(pgrep -f "bridge_node|vertical_node|dr_node|mission_node" | head -1)
if [ -n "$YIGIN_PID" ]; then
  ADET=$(pgrep -cf "bridge_node|vertical_node|dr_node|mission_node")
  ok "yigin calisiyor ($ADET dugum) — dokunulmuyor"
elif [ ! -d "$WS/install" ]; then
  kotu "$WS/install yok — yigin derlenmemis"
  yap "cd $WS && colcon build --symlink-install"
elif [ "$FC_VAR" != "1" ]; then
  kotu "yigin kapali — ama once FC gelmeli"
elif [ "$ONAR" = "1" ]; then
  uyar "yigin kapali -> baslatiliyor"
  bash "$DEPO/tools/saha/yigin.sh" baslat
  echo -n "  ${G}·${N}   dugumler ayaga kalkiyor "
  for _ in $(seq 1 20); do
    echo -n "."
    sleep 1
    pgrep -f "bridge_node" >/dev/null && break
  done
  echo
  if pgrep -f "bridge_node" >/dev/null; then
    ok "yigin basladi"
    sleep 3        # yetenek yayini icin birkac cevrim gecsin
  else
    kotu "yigin baslatilamadi"
    yap "Log: tail -40 $DEPO/logs/yigin.log"
  fi
else
  kotu "yigin kapali — onarma kapali"
  yap "Elle: bash $DEPO/tools/saha/yigin.sh baslat"
fi

# -------------------------------------------------------------- F) hazirlik hukmu
adim "F) Hazirlik hukmu (auv_bringup hazirlik)"
if ! pgrep -f "bridge_node" >/dev/null; then
  kotu "yigin kapali — hazirlik calistirilamiyor"
else
  HAZ=$(cd "$WS" && . /opt/ros/humble/setup.bash >/dev/null 2>&1 \
        && . install/setup.bash >/dev/null 2>&1 \
        && timeout 60 ros2 run auv_bringup hazirlik 2>&1)
  echo "$HAZ" | sed 's/^/  /'
  # hazirlik hukmu kendi satirinda "HAZIR" ya da "SORUN" ile baslar.
  # "HUKUM:" oneki arama: hazirlik onu yazmiyor, kutu icinde duz yaziyor.
  if echo "$HAZ" | grep -qE '^[[:space:]]*HAZIR'; then
    if echo "$HAZ" | grep -qE '^[[:space:]]*HAZIR \(uyarilarla\)'; then
      ok "hazirlik: HAZIR (uyarilarla) — uyarilar yukarida"
    else
      ok "hazirlik: HAZIR"
    fi
  elif echo "$HAZ" | grep -qE '^[[:space:]]*SORUN'; then
    kotu "hazirlik: SORUN"
    yap "Yukaridaki hazirlik ciktisindaki eksikleri oku."
  else
    kotu "hazirlik hukum vermedi (zaman asimi ya da cokme olabilir)"
    yap "Elle calistir: cd ~/auv2027/ros2_ws && . install/setup.bash && ros2 run auv_bringup hazirlik"
  fi
fi

# ------------------------------------------------------------------------ ozet
adim "OZET"
if [ "$SORUN" = "0" ]; then
  echo "${Y}${B}  SISTEM HAZIR${N}"
  # Laptopun hangi yoldan bagli oldugu QGC'nin nasil baglanacagini degistirir.
  if ip -4 -o addr show "$ARAC_IFACE" 2>/dev/null | grep -q "192.168.2."; then
    echo "  ${G}QGC (laboratuvar) : UDP 14550 kendiliginden gelir, laptop 192.168.2.1 ise${N}"
  fi
  echo "  ${G}QGC (her yol)     : TCP baglan — 192.168.3.30:5760 ya da 192.168.2.135:5760${N}"
  echo "  ${G}Gorev on kosulu   : ros2 service call /auv/mission/check std_srvs/srv/Trigger${N}"
  echo "  ${G}ACIL DURDURMA     : laptopta  saha dur    (ya da python tools/dur.py)${N}"
else
  echo "${K}${B}  SORUN VAR — yapilacaklar:${N}"
  i=1
  for y in "${YAPILACAK[@]}"; do
    echo "  ${K}$i.${N} $y"
    i=$((i+1))
  done
fi
echo
exit "$SORUN"
