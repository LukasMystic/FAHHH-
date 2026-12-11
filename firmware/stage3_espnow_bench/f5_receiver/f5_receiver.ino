#include <SentraF5Receiver.h>

void setup() {
  Serial.begin(115200);
  sentra_f5::Receiver::instance().begin();
}

void loop() {
  sentra_f5::Receiver::instance().poll();
  delay(10);
}
