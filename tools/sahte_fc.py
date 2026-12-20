#!/usr/bin/env python3
"""sahte_fc — ArduSub taklidi. Yiginin sensorsuz test edilemeyen yarisini kosar.

NEDEN: gercek aracta hicbir dis sensor bagli degil, bu yuzden yetenek kapisi
derinlik, irtifa ve konumu hep kapali tutuyor. Sonuc olarak set_depth, surface,
hold_altitude, capture_origin, goto_target adimlari ve yarisma_gorevi'nin 13
adimi bugune kadar BIR KEZ BILE calismadi. Bu betik o kapiyi acar.

BU BIR DOGRULAMA ARACIDIR, YARISMA YAZILIMI DEGIL. Jetson'da yarisma sirasinda
calistirilmaz (sartname 7.3.2.3: simule veri tespiti mac puanini sifirlar).

Kullanim:
    python3 sahte_fc.py                          # her sensor var
    python3 sahte_fc.py --eksik depth,position   # o sensorler yokmus gibi
    python3 sahte_fc.py --dip 3.0                # havuz dibi 3 m
    python3 sahte_fc.py --liman 14599

Yigini buna baglamak:
    ros2 launch auv_bringup auv.launch.py \
        connection_url:=udpout:127.0.0.1:14599 mission:=yarisma_gorevi
"""

import argparse
import math
import sys
import time

try:
    from pymavlink import mavutil
except ImportError:
    sys.exit("pymavlink gerekli:  pip install pymavlink")

G = 9.80665
RHO = 997.0                 # bridge_node varsayilani ile ayni olmali
YUZEY_HPA = 1013.25

# Arac yetenekleri. Kaba ama makul: kucuk bir AUV.
AZAMI_ILERI_MPS = 0.8
AZAMI_YANAL_MPS = 0.5
AZAMI_DIKEY_MPS = 0.4
AZAMI_YAW_DPS = 60.0

# ArduSub ucus kipleri
KIP_MANUAL = 19
KIP_ADLARI = {0: 'STABILIZE', 2: 'ALT_HOLD', 3: 'AUTO', 4: 'GUIDED',
              9: 'SURFACE', 16: 'POSHOLD', 19: 'MANUAL'}

# SYS_STATUS sensor bitleri — capability.py ile ayni
BIT = {
    'gyro': 1 << 0, 'accel': 1 << 1, 'mag': 1 << 2,
    'depth': 1 << 3,        # SENSOR_ABSOLUTE_PRESSURE, harici baro
    'position': 1 << 5,     # SENSOR_GPS
    'altitude': 1 << 8,     # SENSOR_LASER_POSITION
    'attitude': 1 << 21,    # SENSOR_AHRS
    'battery': 1 << 25,
}
PREARM_BIT = 1 << 28

# Kapatilabilir sensorler ve her birinin kapatinca dusurdugu bitler
EKSILTILEBILIR = {
    'depth': ('depth',),
    'altitude': ('altitude',),
    'position': ('position',),
    'battery': ('battery',),
    'attitude': ('attitude', 'gyro', 'accel'),
    'heading': ('mag',),
}

# Baslangic koordinati. goto_target'i gercekten sinamak icin gorevin hedef
# koordinatlarina yakin bir yer verilmeli; uzak bir baslangicta arac dogru
# kerterize gider ama hedefe hic varamaz ve adim zaman asimina ugrar.
ORIGIN_LAT, ORIGIN_LON = 40.9876543, 29.1234567


class SahteArac:
    """Cok basit kinematik. Dinamik yok: ivme, surukleme ve sephiye modellenmez.

    Amac aracin suda nasil davrandigini kestirmek DEGIL, yiginin sensor verisi
    geldiginde dogru calistigini gormek. Hiz tablosu havuzda olculecek.
    """

    def __init__(self, dip_m):
        self.yaw = 0.0          # radyan
        self.derinlik = 0.0     # m, asagi +
        self.x = 0.0            # m, kuzey
        self.y = 0.0            # m, dogu
        self.dip = float(dip_m)
        self.armed = False
        self.kip = KIP_MANUAL
        self.eksenler = (0.0, 0.0, 0.0, 0.0)    # ileri, yanal, dikey, yaw

    def manual_isle(self, x, y, z, r):
        # ArduSub olcegi: x,y,r -1000..1000 ; z 0..1000 ve 500 notr
        self.eksenler = (x / 1000.0, y / 1000.0, (z - 500) / 500.0, r / 1000.0)

    def ilerlet(self, dt):
        if not self.armed:
            return
        ileri, yanal, dikey, yaw_hizi = self.eksenler
        self.yaw = (self.yaw + math.radians(yaw_hizi * AZAMI_YAW_DPS) * dt) % (2 * math.pi)
        # dikey eksen +1 = YUKARI, derinlik asagi + oldugu icin isaret ters
        self.derinlik = max(0.0, min(self.dip,
                                     self.derinlik - dikey * AZAMI_DIKEY_MPS * dt))
        v_ileri = ileri * AZAMI_ILERI_MPS
        v_yanal = yanal * AZAMI_YANAL_MPS
        self.x += (math.cos(self.yaw) * v_ileri - math.sin(self.yaw) * v_yanal) * dt
        self.y += (math.sin(self.yaw) * v_ileri + math.cos(self.yaw) * v_yanal) * dt

    @property
    def irtifa(self):
        return max(0.0, self.dip - self.derinlik)

    @property
    def basinc_hpa(self):
        return YUZEY_HPA + self.derinlik * RHO * G / 100.0

    def latlon(self):
        dlat = self.x / 111320.0
        dlon = self.y / (111320.0 * math.cos(math.radians(ORIGIN_LAT)))
        return ORIGIN_LAT + dlat, ORIGIN_LON + dlon


def main() -> int:
    ap = argparse.ArgumentParser(description="ArduSub taklidi, dogrulama icin")
    ap.add_argument('--liman', type=int, default=14599)
    ap.add_argument('--dip', type=float, default=3.0, help="havuz dibi derinligi (m)")
    ap.add_argument('--eksik', default='',
                    help="olmayan sensorler, virgulle: %s" % ','.join(EKSILTILEBILIR))
    ap.add_argument('--origin', default='',
                    help="baslangic koordinati 'enlem,boylam'; gorev hedeflerine yakin ver")
    ap.add_argument('--sessiz', action='store_true')
    a = ap.parse_args()

    if a.origin:
        global ORIGIN_LAT, ORIGIN_LON
        try:
            ORIGIN_LAT, ORIGIN_LON = [float(v) for v in a.origin.split(',')]
        except ValueError:
            return hata("--origin bicimi 'enlem,boylam' olmali: %s" % a.origin)

    eksik = [s.strip() for s in a.eksik.split(',') if s.strip()]
    for s in eksik:
        if s not in EKSILTILEBILIR:
            return hata("bilinmeyen sensor: %s (secenekler: %s)"
                        % (s, ', '.join(EKSILTILEBILIR)))

    dusen = set()
    for s in eksik:
        dusen.update(EKSILTILEBILIR[s])
    maske = 0
    for ad, bit in BIT.items():
        if ad not in dusen:
            maske |= bit

    arac = SahteArac(a.dip)
    m = mavutil.mavlink_connection('udpin:127.0.0.1:%d' % a.liman,
                                   source_system=1, source_component=1)
    print("sahte FC dinliyor: udpin:127.0.0.1:%d" % a.liman)
    print("  dip=%.1f m  ·  baslangic=%.7f,%.7f  ·  eksik sensor: %s"
          % (a.dip, ORIGIN_LAT, ORIGIN_LON, ', '.join(eksik) or 'yok'))
    print("  yigini bagla:  ros2 launch auv_bringup auv.launch.py \\")
    print("                   connection_url:=udpout:127.0.0.1:%d" % a.liman)
    print("  BU BIR DOGRULAMA ARACIDIR, yarisma sirasinda CALISTIRILMAZ.")

    t_son = time.time()
    son_hizli = son_yavas = 0.0
    sayac = {'manual': 0, 'arm': 0, 'kip': 0}
    basildi = 0.0

    while True:
        simdi = time.time()
        dt = simdi - t_son
        t_son = simdi
        arac.ilerlet(dt)

        # --- gelen mesajlar ---
        while True:
            msg = m.recv_match(blocking=False)
            if msg is None:
                break
            tur = msg.get_type()
            if tur == 'MANUAL_CONTROL':
                arac.manual_isle(msg.x, msg.y, msg.z, msg.r)
                sayac['manual'] += 1
            elif tur == 'COMMAND_LONG':
                if msg.command == mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM:
                    arac.armed = bool(msg.param1)
                    sayac['arm'] += 1
                    print("  >> %s" % ('ARM' if arac.armed else 'DISARM'))
                    m.mav.command_ack_send(msg.command,
                                           mavutil.mavlink.MAV_RESULT_ACCEPTED)
                elif msg.command == mavutil.mavlink.MAV_CMD_DO_SET_MODE:
                    arac.kip = int(msg.param2)
                    sayac['kip'] += 1
                    m.mav.command_ack_send(msg.command,
                                           mavutil.mavlink.MAV_RESULT_ACCEPTED)
                else:
                    m.mav.command_ack_send(msg.command,
                                           mavutil.mavlink.MAV_RESULT_ACCEPTED)
            elif tur == 'SET_MODE':
                arac.kip = int(msg.custom_mode)
                sayac['kip'] += 1

        # --- 10 Hz yayin ---
        if simdi - son_hizli >= 0.1:
            son_hizli = simdi
            ms = int(simdi * 1000) & 0xFFFFFFFF
            m.mav.attitude_send(ms, 0.0, 0.0, arac.yaw, 0.0, 0.0, 0.0)
            if 'depth' not in dusen:
                m.mav.scaled_pressure2_send(ms, arac.basinc_hpa, 0.0, 2000)
            if 'altitude' not in dusen:
                m.mav.distance_sensor_send(
                    ms, 20, 5000, int(arac.irtifa * 100),
                    mavutil.mavlink.MAV_DISTANCE_SENSOR_ULTRASOUND, 1,
                    mavutil.mavlink.MAV_SENSOR_ROTATION_PITCH_270, 10)
            if 'position' not in dusen:
                lat, lon = arac.latlon()
                m.mav.gps_raw_int_send(
                    int(simdi * 1e6), 3, int(lat * 1e7), int(lon * 1e7),
                    0, 80, 80, 0, 0, 12)

        # --- 1 Hz yayin ---
        if simdi - son_yavas >= 1.0:
            son_yavas = simdi
            base = mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED
            if arac.armed:
                base |= mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED
            m.mav.heartbeat_send(
                mavutil.mavlink.MAV_TYPE_SUBMARINE,
                mavutil.mavlink.MAV_AUTOPILOT_ARDUPILOTMEGA,
                base, arac.kip, mavutil.mavlink.MAV_STATE_STANDBY)
            m.mav.sys_status_send(
                maske | PREARM_BIT, maske | PREARM_BIT, maske | PREARM_BIT,
                250, 16000, 2000, -1, 0, 0, 0, 0, 0, 0)
            if 'battery' not in dusen:
                m.mav.battery_status_send(
                    0, mavutil.mavlink.MAV_BATTERY_FUNCTION_ALL,
                    mavutil.mavlink.MAV_BATTERY_TYPE_LIPO, 2500,
                    [4000] * 4 + [65535] * 6, 2000, -1, -1, 78)
            ekf = 0x1F if 'position' not in dusen else (0x1F & ~0x06)
            m.mav.ekf_status_report_send(ekf, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1)

        # --- ekrana durum ---
        if not a.sessiz and simdi - basildi >= 1.0:
            basildi = simdi
            print("  armed=%-5s kip=%-9s yaw=%6.1f  derinlik=%5.2f irtifa=%5.2f"
                  "  x=%6.2f y=%6.2f  | manual=%d arm=%d kip_istek=%d"
                  % (arac.armed, KIP_ADLARI.get(arac.kip, arac.kip),
                     math.degrees(arac.yaw), arac.derinlik, arac.irtifa,
                     arac.x, arac.y, sayac['manual'], sayac['arm'], sayac['kip']))

        time.sleep(0.01)


def hata(mesaj: str) -> int:
    print("HATA: %s" % mesaj, file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nkapatildi")
