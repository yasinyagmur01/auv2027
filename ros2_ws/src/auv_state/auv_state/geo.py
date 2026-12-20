"""Kucuk mesafeler icin ekvirektangular yaklastirmali cografi yardimcilar.

Yarisma sahasi birkac yuz metre capinda; bu yaklastirmanin hatasi bu olcekte
santimetre mertebesindedir. Varis noktasi kabul yaricapi 4 m (sartname 7.3.1),
yani yaklastirma payi fazlasiyla yeterli.
"""
import math

EARTH_R = 6371000.0   # m


def bearing_distance(lat1, lon1, lat2, lon2):
    """(lat1,lon1) -> (lat2,lon2): kerteriz (derece, 0 = Kuzey) ve mesafe (m)."""
    lat1r, lat2r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    x_east = dlon * math.cos((lat1r + lat2r) / 2.0) * EARTH_R
    y_north = dlat * EARTH_R
    return math.degrees(math.atan2(x_east, y_north)) % 360.0, math.hypot(x_east, y_north)


def offset_to_latlon(lat, lon, x_east_m, y_north_m):
    """Metre ofsetten enlem/boylam."""
    dlat = y_north_m / EARTH_R
    dlon = x_east_m / (EARTH_R * math.cos(math.radians(lat)))
    return lat + math.degrees(dlat), lon + math.degrees(dlon)


def latlon_to_offset(lat0, lon0, lat, lon):
    """Origin'e gore (x_dogu, y_kuzey) metre ofseti."""
    brg, dist = bearing_distance(lat0, lon0, lat, lon)
    a = math.radians(brg)
    return dist * math.sin(a), dist * math.cos(a)
