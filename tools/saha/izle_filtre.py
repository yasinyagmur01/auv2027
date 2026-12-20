#!/usr/bin/env python3
"""ros2 topic echo /auv/mission/state ciktisini tek satira indirger.

Yalniz DEGISEN durumu basar: 10 Hz'lik ham akis okunamaz, adim degisimleri
arada kaybolur.
"""
import re
import sys

FAZ = {'0': 'BOSTA', '1': 'KOSUYOR', '2': 'DURAKLADI', '3': 'BITTI', '4': 'IPTAL'}
TIRNAKLAR = '\'"'


def main():
    blok, son = [], None
    for satir in sys.stdin:
        if satir.startswith('---'):
            metin = ''.join(blok)
            blok = []

            def al(anahtar, varsayilan=''):
                m = re.search(anahtar + r': (.*)', metin)
                return (m.group(1) if m else varsayilan).strip().strip(TIRNAKLAR)

            imza = (al('phase'), al('step_index'), al('step_name'))
            if imza == son:
                continue
            son = imza
            neden = al('abort_reason')
            print('%-9s %2s/%-2s %-26s %s' % (
                FAZ.get(al('phase'), al('phase')), al('step_index'),
                al('step_count'), al('step_name'),
                ('IPTAL: ' + neden) if neden else ''))
            sys.stdout.flush()
        else:
            blok.append(satir)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
