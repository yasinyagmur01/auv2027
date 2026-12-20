#!/usr/bin/env python3
"""rc_kopru — Arduino'dan gelen RC kanallarini MAVLink MANUAL_CONTROL'e cevirir.

Zincir:
    AT9S kumanda -> alici -> Arduino (arduino_rc_okuyucu.ino) -> USB seri
      -> BU BETIK (laptop) -> TCP 192.168.3.30:5760 -> mavlink-router -> CUAV V6X

Neden boyle: 2.4 GHz telsiz suyun altina gecmez. Alici su ustunde kalmak zorunda,
komutlar kablodan inmek zorunda. Ayrinti: docs/MIMARI.md, HABERLESME.md.

Bu betik ELLE SURUS icindir. Otonom gorev sirasinda calistirilmaz: sartname 7.2.2
otonom gorevde kablodan araca komut gonderilmesini yasakliyor, 7.3.2.3 yaptirimi
gorevin sonlandirilmasi. Otonomi Jetson uzerinde kosar.

Kullanim:
    python rc_kopru.py --izle                      kanallari yazdir, hicbir sey gonderme
    python rc_kopru.py --kuru                      gonderilecegi yazdir, gonderme
    python rc_kopru.py --port COM5                 gercek: FC'ye gonder
    python rc_kopru.py --port COM5 --arm-kapali    arm/disarm gonderme, yalniz eksenler
"""

import argparse
import sys
import time

try:
    import serial
except ImportError:
    sys.exit("pyserial gerekli:  pip install pyserial")

# --- kanal kalibrasyonu ------------------------------------------------------
# AT9S varsayilani ~1000..2000 us. --izle ile gercek uclari olc ve burayi duzelt.
CH_MIN, CH_MID, CH_MAX = 1000, 1500, 2000
OLU_BOLGE_US = 30          # 1500 +- 30 us nötr sayilir, surukenmeyi keser
ARM_ESIGI_US = 1700        # CH5 bunun ustunde = arm istegi
# Baslangicta cubuklarin ortada sayilmasi icin izin verilen en buyuk eksen degeri.
# Olu bolge disinda kucuk bir pay: trim kaymasi gecsin, gercek sapma gecmesin.
NOTR_TOLERANS = 0.10

# --- eksen esleme ------------------------------------------------------------
# Arduino satirindaki sira: CH1 yanal, CH2 ileri/geri, CH3 dikey, CH4 yaw, CH5 arm
# Yon ters cikarsa ilgili TERS degerini -1 yap. Motor yonleri FC'de ayarli ve
# degistirilmeyecek (mekanige teslim edildi), yani duzeltme BURADA yapilir.
TERS_YANAL, TERS_ILERI, TERS_DIKEY, TERS_YAW = 1, 1, 1, 1

# --- zamanlama ---------------------------------------------------------------
GONDERIM_HZ = 20
SERI_ZAMAN_ASIMI_S = 0.30   # bu sure satir gelmezse sinyal kayip sayilir
NOTR_TEKRAR = 5             # kayipta kac kez nötr gonderilsin

FC_ADRES = "tcp:192.168.3.30:5760"


def us_to_eksen(us: int, ters: int = 1) -> float:
    """1000..2000 us -> -1.0..+1.0. Olculemeyen kanal (0) nötr doner."""
    if us == 0:
        return 0.0
    if abs(us - CH_MID) <= OLU_BOLGE_US:
        return 0.0
    if us >= CH_MID:
        v = (us - CH_MID) / float(CH_MAX - CH_MID)
    else:
        v = (us - CH_MID) / float(CH_MID - CH_MIN)
    return max(-1.0, min(1.0, v)) * ters


def satir_coz(satir: str):
    """'RC 1500 1500 1000 1500 1000 0' -> ([5 kanal], kayip_maskesi) ya da None."""
    parca = satir.strip().split()
    if len(parca) != 7 or parca[0] != "RC":
        return None
    try:
        ch = [int(x) for x in parca[1:6]]
        lost = int(parca[6])
    except ValueError:
        return None
    return ch, lost


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", help="Arduino seri portu, orn. COM5 ya da /dev/ttyACM0")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--fc", default=FC_ADRES)
    ap.add_argument("--izle", action="store_true", help="yalniz kanallari yazdir")
    ap.add_argument("--kuru", action="store_true", help="FC'ye baglanma, gonderilecegi yazdir")
    ap.add_argument("--arm-kapali", action="store_true", help="arm/disarm komutu gonderme")
    ap.add_argument("--servo", action="store_true",
                    help="FC'nin gercek motor cikislarini (SERVO_OUTPUT_RAW) yan yana goster")
    a = ap.parse_args()

    if not a.port:
        return ap.error("--port gerekli")

    ser = serial.Serial(a.port, a.baud, timeout=0.1)
    print("seri acildi: %s @ %d" % (a.port, a.baud))

    m = None
    if not (a.izle or a.kuru):
        from pymavlink import mavutil
        print("FC'ye baglaniliyor: %s" % a.fc)
        m = mavutil.mavlink_connection(a.fc, source_system=255, source_component=190)
        m.wait_heartbeat(timeout=20)
        print("FC bulundu: sysid=%d mode=%s armed=%s"
              % (m.target_system, m.flightmode, bool(m.motors_armed())))
        if a.servo:
            # FC varsayilan yayinina guvenme, hizi acikca iste.
            m.mav.command_long_send(
                m.target_system, m.target_component,
                mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0,
                mavutil.mavlink.MAVLINK_MSG_ID_SERVO_OUTPUT_RAW, 100000, 0, 0, 0, 0, 0)
            print("SERVO_OUTPUT_RAW 10 Hz istendi.")
            print("NOT: motor cikislari yalniz ARM halde kipirdar. DISARM iken")
            print("     sekizi de disarm degerinde (tipik 1500) kalir.")
        if m.motors_armed():
            ser.close()
            return hata("Arac ZATEN ARM DURUMDA. Once disarm edin, sonra bu betigi baslatin.")

    # --- baslangic emniyeti ---
    # Iki sey dogrulanir, ikisi de gercek bir tehlikeyi kapatir:
    #   1. CH5 anahtari ASAGIDA. Yukaridayken baslatilirsa arac aninda ARM olur.
    #   2. Butun cubuklar ORTADA. AT9S'te gaz cubugu kendiliginden ortaya DONMEZ;
    #      ucta birakilmis bir gaz cubugu dikey eksene tam itis demektir, yani
    #      betik baslar baslamaz arac tam yukari ya da tam asagi komutu alir.
    if not a.izle:
        print("Baslangic emniyeti: CH5 asagida mi, cubuklar ortada mi...")
        t0 = time.time()
        ilk = None
        while time.time() - t0 < 10 and ilk is None:
            ilk = satir_coz(ser.readline().decode("ascii", "replace"))
        if ilk is None:
            ser.close()
            return hata("Arduino'dan gecerli satir gelmedi. Kabloyu ve sketch'i kontrol edin.")
        ch, lost = ilk
        if lost:
            ser.close()
            return hata("Alicidan sinyal gelmiyor (kayip maskesi=%d). Kumandayi acin." % lost)
        if not a.arm_kapali and ch[4] and ch[4] >= ARM_ESIGI_US:
            ser.close()
            return hata("CH5 anahtari YUKARIDA (%d us). Asagi alin, sonra tekrar baslatin."
                        % ch[4])
        eksen_adlari = ("CH1 yanal", "CH2 ileri/geri", "CH3 dikey", "CH4 yaw")
        sapan = [(eksen_adlari[i], ch[i], us_to_eksen(ch[i]))
                 for i in range(4) if abs(us_to_eksen(ch[i])) > NOTR_TOLERANS]
        if sapan:
            ser.close()
            return hata("Cubuklar ortada degil, baslatilmadi:\n" + "\n".join(
                "    %-14s %d us  ->  eksen %+.2f" % (ad, us, ek) for ad, us, ek in sapan)
                + "\n  Cubuklari ortaya alin. Gaz cubugu kendiliginden ortaya donmez,"
                  "\n  elle ortalayin. Uclar yanlissa once --izle ile kalibre edin.")
        print("Emniyet kontrolu gecti: CH5 asagida, cubuklar ortada.")

    periyot = 1.0 / GONDERIM_HZ
    son_satir_t = time.time()
    notr_kalan = 0
    arm_istegi_onceki = False
    yazdir_t = 0.0

    servo = None
    print("calisiyor. Ctrl+C ile cik.")
    try:
        while True:
            dongu_t = time.time()

            # seride biriken her satiri oku, en yenisini kullan
            taze = None
            while ser.in_waiting:
                v = satir_coz(ser.readline().decode("ascii", "replace"))
                if v is not None:
                    taze = v
            if taze is not None:
                son_satir_t = dongu_t

            kayip = (dongu_t - son_satir_t) > SERI_ZAMAN_ASIMI_S
            if taze is None and not kayip:
                time.sleep(0.005)
                continue

            if kayip or taze is None or taze[1] != 0:
                # Sinyal kayip. Once NOTR gonder (iticiler hemen dursun), sonra
                # gondermeyi kes: FC'de FS_PILOT_INPUT=2 devreye girip DISARM eder.
                # Yalniz gondermeyi kesmek yetmez, ArduSub son setpoint'i tutar.
                ileri = yanal = dikey = yaw = 0.0
                if notr_kalan == 0:
                    notr_kalan = NOTR_TEKRAR
                    print("SINYAL KAYIP -> notr, sonra FC failsafe")
            else:
                ch, _ = taze
                notr_kalan = 0
                yanal = us_to_eksen(ch[0], TERS_YANAL)
                ileri = us_to_eksen(ch[1], TERS_ILERI)
                dikey = us_to_eksen(ch[2], TERS_DIKEY)
                yaw   = us_to_eksen(ch[3], TERS_YAW)

                arm_istegi = bool(ch[4] and ch[4] >= ARM_ESIGI_US)
                if m is not None and not a.arm_kapali and arm_istegi != arm_istegi_onceki:
                    from pymavlink import mavutil
                    m.mav.command_long_send(
                        m.target_system, m.target_component,
                        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0,
                        1.0 if arm_istegi else 0.0, 0, 0, 0, 0, 0, 0)
                    print("%s komutu gonderildi" % ("ARM" if arm_istegi else "DISARM"))
                    arm_istegi_onceki = arm_istegi

            if a.izle:
                if taze:
                    print("CH %s  kayip=%d" % (taze[0], taze[1]))
                time.sleep(periyot)
                continue

            if a.servo and m is not None:
                while True:
                    msg = m.recv_match(type="SERVO_OUTPUT_RAW", blocking=False)
                    if msg is None:
                        break
                    servo = [getattr(msg, "servo%d_raw" % i) for i in range(1, 9)]

            if dongu_t - yazdir_t > 0.5:
                satir = ("ileri=%+.2f yanal=%+.2f dikey=%+.2f yaw=%+.2f%s"
                         % (ileri, yanal, dikey, yaw, "  [KAYIP]" if kayip else ""))
                if a.servo:
                    satir += "  | motor " + (
                        " ".join("%4d" % v for v in servo) if servo else "(veri yok)")
                print(satir)
                yazdir_t = dongu_t

            if m is not None:
                if kayip and notr_kalan <= 0:
                    # nötr gonderildi, artik sus: FC failsafe disarm etsin
                    time.sleep(periyot)
                    continue
                # ArduSub MANUAL_CONTROL: x,y,r -1000..1000 ; z 0..1000 (500 = nötr)
                m.mav.manual_control_send(
                    m.target_system,
                    int(ileri * 1000), int(yanal * 1000),
                    int(500 + dikey * 500), int(yaw * 1000), 0)
                m.mav.heartbeat_send(6, 8, 0, 0, 0)   # GCS heartbeat; kesilirse FS_GCS disarm eder
                if kayip:
                    notr_kalan -= 1

            uyku = periyot - (time.time() - dongu_t)
            if uyku > 0:
                time.sleep(uyku)
    except KeyboardInterrupt:
        print("\ncikiliyor, notr gonderiliyor")
        if m is not None:
            for _ in range(NOTR_TEKRAR):
                m.mav.manual_control_send(m.target_system, 0, 0, 500, 0, 0)
                time.sleep(0.05)
    finally:
        ser.close()
    return 0


def hata(mesaj: str) -> int:
    print("HATA: " + mesaj, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
