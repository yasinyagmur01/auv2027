"""Testler kardes paketleri (auv_control, auv_state) kaynak agacindan bulsun.

colcon build sonrasi install/ uzerinden zaten bulunur; bu dosya paketi
derlemeden `python -m pytest test/` kosabilmek icindir.
"""
import os
import sys

_src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _paket in ('auv_control', 'auv_state', 'auv_mission'):
    _yol = os.path.join(_src, _paket)
    if _yol not in sys.path:
        sys.path.insert(0, _yol)
