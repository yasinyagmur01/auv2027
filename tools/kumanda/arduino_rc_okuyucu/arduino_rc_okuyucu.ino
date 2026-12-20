// arduino_rc_okuyucu — AT9S alicisindan 5 kanal PWM okur, USB seriden satir basar.
//
// Zincir:  kumanda -> alici -> BU ARDUINO -> USB seri -> laptop (rc_kopru.py)
//          -> MAVLink MANUAL_CONTROL -> mavlink-router -> CUAV V6X
//
// Arduino SU USTUNDE kalir, araca girmez. Telsiz su altina gecmez; bu yuzden
// alici kiyida durur ve komutlar kablodan iner (docs/MIMARI.md, HABERLESME.md).
//
// Baglanti (alici -> Arduino Uno/Nano):
//   CH1 sinyal -> D2   saga/sola (yanal)
//   CH2 sinyal -> D3   ileri/geri
//   CH3 sinyal -> D4   yukari/asagi
//   CH4 sinyal -> D5   donus (yaw)
//   CH5 sinyal -> D6   arm / mod anahtari
//   herhangi bir kanalin + -> 5V      besleme
//   herhangi bir kanalin - -> GND     ortak toprak  (SART: ortak toprak olmadan
//                                     darbe genisligi olculemez)
//
// Cikti satiri:  RC <ch1> <ch2> <ch3> <ch4> <ch5> <kayip_maskesi>
//   kanal degerleri mikrosaniye (tipik 1000..2000), olculemeyen kanal 0
//   kayip_maskesi: bit0=CH1 ... bit4=CH5, 1 = o kanalda darbe yok
// Ornek:  RC 1500 1500 1000 1500 1000 0

const uint8_t PIN[5] = {2, 3, 4, 5, 6};

// pulseIn'in varsayilan zaman asimi 1 SANIYEDIR. Sinyal yoksa Arduino bir saniye
// kilitlenir ve cikti akisi durur. 25 ms, 50 Hz cerceveyi kacirmayacak kadar kisa,
// 2 ms'lik en genis darbeyi yakalayacak kadar uzun.
const unsigned long PULSE_TIMEOUT_US = 25000UL;

// Alici kapanınca bazi modeller son konumu TUTAR. Arduino bunu goremez; bu yuzden
// kayip tespiti laptop tarafinda da var (300 ms satir gelmezse gonderme durur) ve
// asil emniyet FC'dedir: FS_PILOT_INPUT=2 -> MANUAL_CONTROL kesilince DISARM.

void setup() {
  Serial.begin(115200);
  for (uint8_t i = 0; i < 5; i++) pinMode(PIN[i], INPUT);
}

void loop() {
  unsigned int ch[5];
  uint8_t lost = 0;

  for (uint8_t i = 0; i < 5; i++) {
    unsigned long us = pulseIn(PIN[i], HIGH, PULSE_TIMEOUT_US);
    if (us < 800UL || us > 2200UL) {   // 0 (zaman asimi) ve sacma degerler
      ch[i] = 0;
      lost |= (1 << i);
    } else {
      ch[i] = (unsigned int)us;
    }
  }

  Serial.print("RC ");
  for (uint8_t i = 0; i < 5; i++) { Serial.print(ch[i]); Serial.print(' '); }
  Serial.println(lost);

  delay(20);   // ~40 Hz. Bes kanal x 2 ms = 10 ms, 20 ms cerceveye sigar.
}
