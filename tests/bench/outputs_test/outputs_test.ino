// SENTRA wiring test 3: vibration module, passive buzzer, SOS button (bench only, not team firmware).
// Wiring: vibration IN -> D17 (TX2), VCC -> 5V rail, GND -> GND
//         buzzer + leg -> 100-220 ohm resistor -> D14, other leg -> GND
//         button: one leg -> D13, the other leg -> GND (internal pull-up, pressed = LOW)
// Serial Monitor at 115200.
const int PIN_MOTOR = 17;
const int PIN_BUZZER = 14;
const int PIN_SOS = 13;

void pulse(const char* what) {
  Serial.printf("startup: %s\n", what);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MOTOR, OUTPUT);
  pinMode(PIN_SOS, INPUT_PULLUP);
  digitalWrite(PIN_MOTOR, LOW);
  delay(500);
  pulse("vibration 0.5 s");
  digitalWrite(PIN_MOTOR, HIGH); delay(500); digitalWrite(PIN_MOTOR, LOW);
  delay(500);
  // Frequency sweep: small passive buzzers are loudest near their resonance (often 2-4 kHz)
  const int freqs[] = {600, 1200, 2000, 2300, 2700, 3000, 3500, 4000};
  for (int f : freqs) {
    Serial.printf("startup: buzzer %d Hz 0.5 s\n", f);
    tone(PIN_BUZZER, f, 500); delay(800);
  }
  Serial.println("Now hold the button: vibration + beep while held");
}

bool wasDown = false;
void loop() {
  bool down = digitalRead(PIN_SOS) == LOW;
  if (down != wasDown) {
    Serial.println(down ? "button DOWN" : "button UP");
    wasDown = down;
    if (down) { digitalWrite(PIN_MOTOR, HIGH); tone(PIN_BUZZER, 1000); }
    else      { digitalWrite(PIN_MOTOR, LOW);  noTone(PIN_BUZZER); }
  }
  delay(20);
}
