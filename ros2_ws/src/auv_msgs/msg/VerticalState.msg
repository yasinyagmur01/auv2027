# Dikey durum kestirimi. depth ve altitude AYRI seylerdir:
#   depth    = yuzeyden asagi, basinc sensorunden (+ asagi)
#   altitude = deniz dibinden yukari, altimetre/eko sonar/DVL'den
# Sartname 7.2.2 Oto Irtifa'yi zorunlu tutuyor ve o altitude ister, depth degil.
builtin_interfaces/Time stamp
auv_msgs/Scalar depth_m
auv_msgs/Scalar altitude_m
auv_msgs/Scalar vertical_speed_mps   # + yukari
