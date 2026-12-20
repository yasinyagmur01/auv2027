#!/usr/bin/env python3
"""rc_kopru'nun saf islevlerini dogrular. Donanim gerekmez:  python test_rc_kopru.py"""
import sys, types

# pyserial kurulu olmayabilir; ice aktarmayi gecici olarak karsila
sys.modules.setdefault("serial", types.ModuleType("serial"))
from rc_kopru import us_to_eksen, satir_coz, CH_MID, OLU_BOLGE_US, ARM_ESIGI_US

def esit(a, b, ne):
    assert abs(a - b) < 1e-9, "%s: %r != %r" % (ne, a, b)

# --- us_to_eksen ---
esit(us_to_eksen(1500), 0.0, "orta nötr")
esit(us_to_eksen(0), 0.0, "olculemeyen kanal nötr")
esit(us_to_eksen(CH_MID + OLU_BOLGE_US), 0.0, "olu bolge ust sinir dahil")
esit(us_to_eksen(CH_MID - OLU_BOLGE_US), 0.0, "olu bolge alt sinir dahil")
esit(us_to_eksen(2000), 1.0, "ust uc")
esit(us_to_eksen(1000), -1.0, "alt uc")
esit(us_to_eksen(1750), 0.5, "yarim ileri")
esit(us_to_eksen(1250), -0.5, "yarim geri")
esit(us_to_eksen(2000, -1), -1.0, "ters cevirme")
# sinir disi degerler kirpilir, asla 1.0'i asmaz
esit(us_to_eksen(2500), 1.0, "ust kirpma")
esit(us_to_eksen(900), -1.0, "alt kirpma")
assert all(-1.0 <= us_to_eksen(us) <= 1.0 for us in range(800, 2201)), "menzil disina cikti"

# --- satir_coz ---
assert satir_coz("RC 1500 1500 1000 1500 1000 0") == ([1500,1500,1000,1500,1000], 0)
assert satir_coz("RC 0 1500 1000 1500 1000 1")    == ([0,1500,1000,1500,1000], 1)
assert satir_coz("  RC 1500 1500 1500 1500 1500 0  \r\n") is not None, "bosluk/CR tolere edilmeli"
for bozuk in ("", "RC", "RC 1 2 3", "RC 1 2 3 4 5", "XY 1 2 3 4 5 0",
              "RC a b c d e 0", "RC 1 2 3 4 5 6 7"):
    assert satir_coz(bozuk) is None, "bozuk satir kabul edildi: %r" % bozuk

# --- arm esigi ---
assert 1000 < ARM_ESIGI_US < 2000, "arm esigi kanal menzilinin disinda"
assert us_to_eksen(ARM_ESIGI_US) > 0, "arm esigi orta noktanin ustunde olmali"

# --- MANUAL_CONTROL donusumu (betikteki ifadenin aynisi) ---
for v, beklenen in ((0.0, 500), (1.0, 1000), (-1.0, 0), (0.5, 750)):
    esit(int(500 + v * 500), beklenen, "dikey eksen z donusumu")
for v, beklenen in ((0.0, 0), (1.0, 1000), (-1.0, -1000)):
    esit(int(v * 1000), beklenen, "yatay eksen donusumu")

print("test_rc_kopru: butun kontroller gecti")
