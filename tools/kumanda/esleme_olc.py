#!/usr/bin/env python3
"""Kumanda kanal eslemesini OLCEREK bulur. FC'ye hic baglanmaz.

Kanal numarasinin hangi fiziksel cubuga karsilik geldigini tahmin etmek yerine
olcer: kullanici tek tek cubuk oynatirken hangi kanalin kipirdadigini kaydeder.
Yanlis esleme, suda insan varken ileri beklenen cubukta dikey itis demektir.

    python tools/kumanda/esleme_olc.py --port COM10

Cikti: her kanal icin dinlenme degeri, gorulen en kucuk/en buyuk, ve cubuk
birakilinca ortaya donup donmedigi (yayli mi, kademeli mi).
"""
import argparse
import sys
import time

try:
    import serial
except ImportError:
    sys.exit('pyserial yok: pip install pyserial')

KANAL_SAYISI = 5
ONEMLI_SAPMA = 60          # us. Bunun altindaki oynama gurultu sayilir.


def oku(s):
    """Bir satir oku, kanal listesi dondur. Bozuksa None."""
    ham = s.readline().decode('ascii', 'replace').strip()
    if not ham.startswith('RC '):
        return None
    parca = ham.split()
    if len(parca) < 1 + KANAL_SAYISI:
        return None
    try:
        return [int(x) for x in parca[1:1 + KANAL_SAYISI]]
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', required=True)
    ap.add_argument('--baud', type=int, default=115200)
    ap.add_argument('--sure', type=float, default=90.0, help='olcum suresi, saniye')
    a = ap.parse_args()

    s = serial.Serial(a.port, a.baud, timeout=1)
    time.sleep(2.2)        # Uno seri port acilinca sifirlanir
    s.reset_input_buffer()

    print('Dinlenme degeri olculuyor — CUBUKLARA DOKUNMAYIN (3 sn)...')
    dinlenme = [[] for _ in range(KANAL_SAYISI)]
    t0 = time.time()
    while time.time() - t0 < 3.0:
        ch = oku(s)
        if ch:
            for i, v in enumerate(ch):
                dinlenme[i].append(v)
    if not dinlenme[0]:
        sys.exit('HATA: kumandadan veri gelmiyor. Alici ve Arduino bagli mi?')
    dinlenme = [sum(v) // len(v) for v in dinlenme]
    print('dinlenme: ' + '  '.join('CH%d=%d' % (i + 1, v)
                                   for i, v in enumerate(dinlenme)))
    print()
    print('Simdi cubuklari TEK TEK sonuna kadar oynatin. Her hareketten sonra')
    print('cubugu birakin. Hangi kanalin kipirdadigi yazilacak.')
    print('Bitince Ctrl+C.')
    print()

    enaz = list(dinlenme)
    encok = list(dinlenme)
    son_bildirilen = [0] * KANAL_SAYISI
    t0 = time.time()
    try:
        while time.time() - t0 < a.sure:
            ch = oku(s)
            if not ch:
                continue
            for i, v in enumerate(ch):
                enaz[i] = min(enaz[i], v)
                encok[i] = max(encok[i], v)
                sapma = v - dinlenme[i]
                if abs(sapma) >= ONEMLI_SAPMA and abs(sapma - son_bildirilen[i]) >= 80:
                    son_bildirilen[i] = sapma
                    print('  CH%d  %d us  (dinlenmeden %+d)  %s'
                          % (i + 1, v, sapma, 'YUKARI/ILERI' if sapma > 0 else 'ASAGI/GERI'))
    except KeyboardInterrupt:
        pass

    print()
    print('=== OLCUM SONUCU ===')
    print('%-6s %-10s %-8s %-8s %-10s %s'
          % ('kanal', 'dinlenme', 'en kucuk', 'en buyuk', 'aralik', 'yorum'))
    for i in range(KANAL_SAYISI):
        aralik = encok[i] - enaz[i]
        if aralik < ONEMLI_SAPMA:
            yorum = 'OYNATILMADI'
        elif abs(dinlenme[i] - 1500) < 120:
            yorum = 'ortada duruyor — yayli cubuk'
        elif dinlenme[i] < 1200:
            yorum = 'altta duruyor — kademeli gaz ya da anahtar'
        elif dinlenme[i] > 1800:
            yorum = 'ustte duruyor — kademeli gaz ya da anahtar'
        else:
            yorum = 'ara konumda'
        print('%-6s %-10d %-8d %-8d %-10d %s'
              % ('CH%d' % (i + 1), dinlenme[i], enaz[i], encok[i], aralik, yorum))
    s.close()


if __name__ == '__main__':
    main()
