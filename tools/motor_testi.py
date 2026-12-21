#!/usr/bin/env python3
"""Iticileri TEK TEK, sirayla dondurur (MAV_CMD_DO_MOTOR_TEST).

Neden kumandayla degil de boyle: kumandayla test ARM gerektirir ve
MOT_SPIN_ARM=0.1 oldugu icin ARM komutunun kendisi SEKIZ iticiyi birden
dondurur. O zaman hangi fiziksel iticinin hangi cikisa bagli oldugu anlasilmaz.
DO_MOTOR_TEST tek cikisi, belirtilen yuzdede, belirtilen sure dondurur ve
ArduSub'da ARM GEREKTIRMEZ.

    python tools/motor_testi.py --liste          # ne yapacagini yaz, hicbir sey gonderme
    python tools/motor_testi.py --motor 1        # yalniz 1 numarali cikis
    python tools/motor_testi.py --hepsi          # 1..8 sirayla

Varsayilan %10 gaz, 2 saniye, aralarda 3 saniye bekleme.

GUVENLIK: Bu betik GERCEKTEN PERVANE DONDURUR. Calistirmadan once itici guc
hatti kesik ya da pervaneler sokulu olmali, ya da arac suda ve kimse yakininda
olmamali. Betik her motordan once ne yapacagini yazar ve onay ister.
"""
import argparse
import sys
import time

try:
    from pymavlink import mavutil
except ImportError:
    sys.exit('pymavlink yok: pip install pymavlink')

FC_ADRES = 'tcp:192.168.3.30:5760'

# SERVOn_FUNCTION degeri -> ArduSub motor numarasi. fc/params dokumunden olculdu.
# SERVO1..8 = 37,33,39,35,36,40,38,34  ->  Motor 5,1,7,3,4,8,6,2
CIKIS_MOTOR = {1: 5, 2: 1, 3: 7, 4: 3, 5: 4, 6: 8, 7: 6, 8: 2}

MOTOR_TEST_THROTTLE_PCT = 0   # MAV_CMD_DO_MOTOR_TEST param2: 0 = yuzde


def baglan(adres):
    m = mavutil.mavlink_connection(adres, source_system=252, source_component=190)
    print('heartbeat bekleniyor: %s' % adres)
    if m.wait_heartbeat(timeout=20) is None:
        sys.exit('HATA: heartbeat yok. Once: saha')
    print('bagli — sysid=%d  armed=%s' % (m.target_system, bool(m.motors_armed())))
    return m


def motor_dondur(m, cikis, yuzde, saniye):
    """Tek cikisi dondur. cikis 1..8 (SERVO cikis numarasi)."""
    m.mav.command_long_send(
        m.target_system, m.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOTOR_TEST, 0,
        float(cikis),                    # param1: motor/cikis numarasi
        float(MOTOR_TEST_THROTTLE_PCT),  # param2: throttle tipi (0 = yuzde)
        float(yuzde),                    # param3: deger
        float(saniye),                   # param4: sure
        0, 0, 0)
    ack = m.recv_match(type='COMMAND_ACK', blocking=True, timeout=5)
    if ack is None:
        return 'cevap yok'
    isim = {0: 'KABUL', 1: 'GECICI RED', 2: 'GECERSIZ', 3: 'DESTEKLENMIYOR',
            4: 'BASARISIZ', 5: 'SURUYOR', 6: 'IPTAL'}.get(ack.result, str(ack.result))
    return isim


def durum_oku(m, saniye):
    """Test sirasinda SERVO_OUTPUT_RAW oku, hangi cikisin saptigini gor."""
    enb = {}
    t0 = time.time()
    while time.time() - t0 < saniye:
        msg = m.recv_match(type='SERVO_OUTPUT_RAW', blocking=True, timeout=1)
        if msg is None:
            continue
        for i in range(1, 9):
            v = getattr(msg, 'servo%d_raw' % i, 0)
            if v:
                enb[i] = max(enb.get(i, 0), abs(v - 1500))
    return enb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fc', default=FC_ADRES)
    ap.add_argument('--motor', type=int, help='yalniz bu cikis (1..8)')
    ap.add_argument('--hepsi', action='store_true', help='1..8 sirayla')
    ap.add_argument('--liste', action='store_true', help='hicbir sey gonderme, planı yaz')
    ap.add_argument('--yuzde', type=float, default=10.0)
    ap.add_argument('--sure', type=float, default=2.0)
    ap.add_argument('--ara', type=float, default=3.0, help='motorlar arasi bekleme')
    ap.add_argument('--onaysiz', action='store_true', help='her motordan once sorma')
    a = ap.parse_args()

    if a.motor:
        cikislar = [a.motor]
    elif a.hepsi or a.liste:
        cikislar = list(range(1, 9))
    else:
        sys.exit('--motor N ya da --hepsi ya da --liste verin')

    print()
    print('PLAN: %%%g gaz, %g saniye, aralarda %g saniye' % (a.yuzde, a.sure, a.ara))
    for c in cikislar:
        print('  SERVO%d cikisi  ->  ArduSub Motor %d' % (c, CIKIS_MOTOR[c]))
    print()
    if a.liste:
        print('--liste verildi, hicbir sey gonderilmedi.')
        return

    m = baglan(a.fc)
    if m.motors_armed():
        sys.exit('HATA: arac ARM. Once DISARM edin: python tools/dur.py')

    for c in cikislar:
        print()
        print('--- SERVO%d  (Motor %d) ---' % (c, CIKIS_MOTOR[c]))
        if not a.onaysiz:
            try:
                cevap = input('    dondurmek icin Enter, atlamak icin a, cikmak icin q: ')
            except (EOFError, KeyboardInterrupt):
                print('\n    kesildi'); break
            if cevap.strip().lower() == 'q':
                break
            if cevap.strip().lower() == 'a':
                print('    atlandi'); continue
        sonuc = motor_dondur(m, c, a.yuzde, a.sure)
        print('    FC cevabi: %s' % sonuc)
        sapma = durum_oku(m, a.sure + 0.5)
        if sapma:
            for i in sorted(sapma, key=lambda k: -sapma[k]):
                if sapma[i] >= 10:
                    print('    SERVO%d cikisi 1500 us\'den %d us sapti' % (i, sapma[i]))
        else:
            print('    SERVO_OUTPUT_RAW okunamadi')
        print('    HANGI FIZIKSEL ITICI DONDU? Not alin.')
        if c != cikislar[-1]:
            time.sleep(a.ara)

    print()
    print('Test bitti. Arac hala DISARM olmali: python tools/dur.py ile dogrulayin.')


if __name__ == '__main__':
    main()
