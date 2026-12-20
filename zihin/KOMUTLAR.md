# ida-2.sezon — KOMUTLAR

> Hazır tarifler (kur, çalıştır, test, dağıt). Şifre / anahtar yazma.

## Haberleşme

```bash
ssh jetson                                        # Jetson'a gir (192.168.3.30)
ssh jetson 'ping -c3 192.168.2.20'                # Jetson -> CUAV
ssh jetson 'ip -4 -br addr'                       # adresler yerinde mi
ssh jetson 'systemctl is-active mavlink-router'   # router ayakta mı
```

Yer istasyonu yazılımı: TCP `192.168.3.30:5760` (Mission Planner, QGroundControl).
Ayrıntı: `HABERLESME.md`.
