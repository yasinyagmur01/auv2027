#!/usr/bin/env python3
"""panel — kumandadan gelen veriyi tarayicida canli gosterir.

SALT OKUMA. Seri porttan okur, yerel bir sayfada gosterir. FC'ye hicbir sey
gondermez, arac ARM edilemez. Kanal uclarini olcmek ve hangi cubugun hangi
kanali oynattigini gormek icin --izle'nin gorsel karsiligidir.

Kullanim:
    python panel.py --port COM8
    python panel.py --port COM8 --liman 8750

Sonra Merkez'de web karti acilir ve adres gosterilir.
"""

import argparse
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import serial
except ImportError:
    sys.exit("pyserial gerekli:  pip install pyserial")

from rc_kopru import (ARM_ESIGI_US, CH_MAX, CH_MIN, OLU_BOLGE_US, TERS_DIKEY,
                      TERS_ILERI, TERS_YANAL, TERS_YAW, satir_coz, us_to_eksen)

EKSEN_ADLARI = ("CH1 yanal", "CH2 ileri/geri", "CH3 dikey", "CH4 yaw", "CH5 arm")
SERI_ZAMAN_ASIMI_S = 0.30

# Tek yazar okuyucu is parcacigi, tek okuyucu HTTP is parcaciklari. Sozluk
# yerine butun durumu tek bir nesne olarak degistiriyoruz: okuyan taraf hicbir
# zaman yarim guncellenmis durum gormez, kilide gerek kalmaz.
durum = {"baglandi": False, "hata": None, "ch": [0] * 5, "lost": 0,
         "alt": [None] * 5, "ust": [None] * 5, "hz": 0.0, "yas_s": None,
         "satir": 0, "bozuk": 0}


def okuyucu(port: str, baud: int) -> None:
    global durum
    try:
        ser = serial.Serial(port, baud, timeout=0.5)
    except Exception as e:                                   # noqa: BLE001
        durum = dict(durum, hata="%s acilamadi: %s" % (port, e))
        return
    time.sleep(2.2)          # CH340 acilista karti resetler, onyukleyici gecsin
    ser.reset_input_buffer()

    alt, ust = [None] * 5, [None] * 5
    satir_sayisi = bozuk = 0
    son_veri = None
    pencere, pencere_t0 = 0, time.time()
    hz = 0.0

    while True:
        try:
            ham = ser.readline().decode("ascii", "replace")
        except Exception as e:                               # noqa: BLE001
            durum = dict(durum, baglandi=False, hata="seri okuma hatasi: %s" % e)
            return
        simdi = time.time()

        if ham.strip():
            satir_sayisi += 1
            v = satir_coz(ham)
            if v is None:
                bozuk += 1
            else:
                ch, lost = v
                son_veri = simdi
                pencere += 1
                for i, us in enumerate(ch):
                    # 0 = pulseIn olcemedi. Uc olarak sayma, yoksa alt sinir
                    # her kanalda 0'a yapisir ve kalibrasyon anlamsizlasir.
                    if us:
                        alt[i] = us if alt[i] is None else min(alt[i], us)
                        ust[i] = us if ust[i] is None else max(ust[i], us)
                if simdi - pencere_t0 >= 1.0:
                    hz = pencere / (simdi - pencere_t0)
                    pencere, pencere_t0 = 0, simdi
                durum = {"baglandi": True, "hata": None, "ch": ch, "lost": lost,
                         "alt": list(alt), "ust": list(ust), "hz": round(hz, 1),
                         "yas_s": 0.0, "satir": satir_sayisi, "bozuk": bozuk}
                continue

        # Satir gelmedi ya da bozuktu: yasi buyut, kanallari oldugu gibi birak.
        yas = (simdi - son_veri) if son_veri else None
        durum = dict(durum, yas_s=round(yas, 2) if yas is not None else None,
                     satir=satir_sayisi, bozuk=bozuk,
                     baglandi=bool(son_veri and yas is not None
                                   and yas < SERI_ZAMAN_ASIMI_S))


def paket() -> dict:
    d = dict(durum)
    ch, lost = d["ch"], d["lost"]
    d["eksen"] = {
        "yanal": round(us_to_eksen(ch[0], TERS_YANAL), 3),
        "ileri": round(us_to_eksen(ch[1], TERS_ILERI), 3),
        "dikey": round(us_to_eksen(ch[2], TERS_DIKEY), 3),
        "yaw": round(us_to_eksen(ch[3], TERS_YAW), 3),
    }
    d["arm_istegi"] = bool(ch[4] and ch[4] >= ARM_ESIGI_US)
    d["kanal_kayip"] = [bool(lost & (1 << i)) for i in range(5)]
    d["adlar"] = list(EKSEN_ADLARI)
    d["sabitler"] = {"min": CH_MIN, "max": CH_MAX, "olu": OLU_BOLGE_US,
                     "arm_esigi": ARM_ESIGI_US}
    return d


SAYFA = r"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8">
<title>Kumanda paneli</title>
<style>
 :root{--bg:#11151a;--kart:#1a2027;--ciz:#2b3540;--ak:#e8edf2;--sol:#7d8a97;
       --iyi:#36d399;--uyari:#fbbd23;--kotu:#f87272;--mavi:#60a5fa}
 *{box-sizing:border-box}
 body{margin:0;padding:18px;background:var(--bg);color:var(--ak);
      font:14px/1.5 ui-monospace,"Cascadia Mono",Consolas,monospace}
 h1{font-size:17px;margin:0 0 4px}
 .alt{color:var(--sol);font-size:12px;margin-bottom:14px}
 .kart{background:var(--kart);border:1px solid var(--ciz);border-radius:8px;
       padding:14px;margin-bottom:12px}
 .kart h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;
          color:var(--sol);margin:0 0 10px;font-weight:600}
 table{width:100%;border-collapse:collapse}
 td{padding:5px 8px 5px 0;vertical-align:middle;white-space:nowrap}
 td.ad{color:var(--sol);width:120px}
 td.us{text-align:right;width:62px;font-variant-numeric:tabular-nums}
 td.uc{text-align:right;width:108px;color:var(--sol);font-size:12px;
       font-variant-numeric:tabular-nums}
 td.cubuk{width:auto;padding-right:0}
 .yol{position:relative;height:16px;background:#0d1116;border-radius:3px;
      overflow:hidden}
 .dolu{position:absolute;top:0;bottom:0;background:var(--mavi);
       transition:left .07s linear,width .07s linear}
 .orta{position:absolute;top:0;bottom:0;left:50%;width:1px;background:#3b4652}
 .olu{position:absolute;top:0;bottom:0;background:#222b34}
 .rozet{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px}
 .r-iyi{background:rgba(54,211,153,.15);color:var(--iyi)}
 .r-uyari{background:rgba(251,189,35,.15);color:var(--uyari)}
 .r-kotu{background:rgba(248,114,114,.15);color:var(--kotu)}
 .satir{display:flex;gap:22px;flex-wrap:wrap;align-items:center}
 .satir span{color:var(--sol);font-size:12px}
 .satir b{color:var(--ak);font-weight:600}
 button{background:#232c35;color:var(--ak);border:1px solid var(--ciz);
        border-radius:6px;padding:6px 12px;font:inherit;font-size:12px;
        cursor:pointer}
 button:hover{background:#2b3540}
 .not{color:var(--sol);font-size:12px;margin-top:10px;line-height:1.6}
</style></head><body>
<h1>Kumanda paneli</h1>
<div class="alt" id="ust">baglaniyor...</div>

<div class="kart"><h2>Ham kanallar</h2><table id="kanallar"></table>
<div class="not">Sag sutun bu oturumda gorulen en kucuk ve en buyuk deger.
Her cubugu uctan uca gezdir, 1000 ve 2000'e ne kadar yaklastigini gor.
Koyu serit olu bolge: orada eksen tam sifir.</div></div>

<div class="kart"><h2>Eksenler (FC'ye gidecek olan)</h2>
<table id="eksenler"></table></div>

<div class="kart"><h2>Baglanti</h2>
<div class="satir" id="saglik"></div>
<div class="not">Bu panel SALT OKUMA: FC'ye hicbir sey gondermez, araci ARM edemez.</div>
</div>

<script>
const MIN=1000, MAX=2000;
function yol(ic){return '<div class="yol">'+ic+'</div>';}
function hamCubuk(us,olu){
  if(!us) return yol('<div class="orta"></div>');
  const g=(v)=>Math.max(0,Math.min(100,(v-MIN)/(MAX-MIN)*100));
  const ow=(olu*2)/(MAX-MIN)*100, ol=50-ow/2;
  return yol('<div class="olu" style="left:'+ol+'%;width:'+ow+'%"></div>'+
             '<div class="orta"></div>'+
             '<div class="dolu" style="left:0;width:'+g(us)+'%;opacity:.55"></div>');
}
function eksenCubuk(v){
  const o=50, w=Math.abs(v)*50, l=v>=0?o:o-w;
  return yol('<div class="orta"></div><div class="dolu" style="left:'+l+
             '%;width:'+w+'%"></div>');
}
function rozet(s,k){return '<span class="rozet r-'+k+'">'+s+'</span>';}

async function tik(){
  let d;
  try{ d=await (await fetch('veri',{cache:'no-store'})).json(); }
  catch(e){ document.getElementById('ust').textContent='panel sunucusuna ulasilamiyor'; return; }

  if(d.hata){ document.getElementById('ust').innerHTML=rozet(d.hata,'kotu'); }
  else if(!d.baglandi){ document.getElementById('ust').innerHTML=
    rozet('Arduino\'dan satir gelmiyor','kotu')+
    ' &nbsp;sketch yuklu mu, kablo takili mi'; }
  else if(d.lost){ document.getElementById('ust').innerHTML=
    rozet('alicidan sinyal yok (kayip maskesi '+d.lost+')','uyari')+
    ' &nbsp;kumanda acik mi'; }
  else { document.getElementById('ust').innerHTML=
    rozet('veri akiyor','iyi')+' &nbsp;'+d.hz.toFixed(1)+' Hz'; }

  const olu=d.sabitler.olu;
  document.getElementById('kanallar').innerHTML=d.adlar.map((ad,i)=>{
    const us=d.ch[i], alt=d.alt[i], ust=d.ust[i];
    const uc=(alt===null)?'—':(alt+' / '+ust+'  ('+(ust-alt)+')');
    const g=d.kanal_kayip[i]?' style="color:var(--kotu)"':'';
    return '<tr><td class="ad">'+ad+'</td><td class="us"'+g+'>'+
           (us?us:'—')+'</td><td class="cubuk">'+hamCubuk(us,olu)+
           '</td><td class="uc">'+uc+'</td></tr>';
  }).join('');

  const e=d.eksen;
  const sr=[['ileri / geri',e.ileri],['yanal',e.yanal],['dikey',e.dikey],['yaw',e.yaw]];
  document.getElementById('eksenler').innerHTML=sr.map(([ad,v])=>
    '<tr><td class="ad">'+ad+'</td><td class="us">'+v.toFixed(2)+
    '</td><td class="cubuk">'+eksenCubuk(v)+'</td></tr>').join('')+
    '<tr><td class="ad">CH5 arm</td><td colspan="2">'+
    (d.arm_istegi?rozet('ARM ISTEGI VAR  ('+d.ch[4]+' us)','kotu')
                 :rozet('arm yok  ('+(d.ch[4]||'—')+' us)','iyi'))+'</td></tr>';

  document.getElementById('saglik').innerHTML=
    '<span>satir <b>'+d.satir+'</b></span>'+
    '<span>bozuk <b>'+d.bozuk+'</b></span>'+
    '<span>hiz <b>'+d.hz.toFixed(1)+' Hz</b></span>'+
    '<span>son veri <b>'+(d.yas_s===null?'—':d.yas_s.toFixed(2)+' s')+'</b> once</span>'+
    '<button onclick="sifirla()">uclari sifirla</button>';
}
async function sifirla(){ await fetch('sifirla',{method:'POST'}); }
tik(); setInterval(tik,100);
</script></body></html>
"""


class Sunucu(BaseHTTPRequestHandler):
    def _gonder(self, kod, tur, govde):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self):  # noqa: N802
        yol = self.path.split("?")[0].rstrip("/") or "/"
        if yol == "/":
            self._gonder(200, "text/html; charset=utf-8", SAYFA.encode("utf-8"))
        elif yol == "/veri":
            self._gonder(200, "application/json",
                         json.dumps(paket()).encode("utf-8"))
        else:
            self._gonder(404, "text/plain; charset=utf-8", b"yok")

    def do_POST(self):  # noqa: N802
        global durum
        if self.path.split("?")[0].rstrip("/") == "/sifirla":
            durum = dict(durum, alt=[None] * 5, ust=[None] * 5)
            self._gonder(200, "application/json", b'{"ok":true}')
        else:
            self._gonder(404, "text/plain; charset=utf-8", b"yok")

    def log_message(self, *a):
        pass          # her istek 10 Hz geliyor, konsolu bogmasin


def main() -> int:
    ap = argparse.ArgumentParser(description="kumanda verisini tarayicida goster")
    ap.add_argument("--port", default="COM8", help="Arduino seri portu")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--liman", type=int, default=8750, help="HTTP portu")
    a = ap.parse_args()

    threading.Thread(target=okuyucu, args=(a.port, a.baud), daemon=True).start()
    # 127.0.0.1: panel yalniz bu bilgisayardan acilir, agdaki kimse goremez.
    srv = ThreadingHTTPServer(("127.0.0.1", a.liman), Sunucu)
    print("panel hazir:  http://127.0.0.1:%d" % a.liman)
    print("seri port: %s @ %d  (SALT OKUMA, FC'ye hicbir sey gitmez)"
          % (a.port, a.baud))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nkapatildi")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
