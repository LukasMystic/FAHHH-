#include <SentraF5Bench.h>
#include <SentraF5BenchRadio.h>
#include <esp_random.h>

using namespace sentra_f5;

// Replace this with the STA_MAC printed by the receiver, then compile and upload.
constexpr uint8_t RECEIVER_MAC[6] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};

static bool ready = false;
static uint32_t bootId = 0;
static uint32_t sequence = 0;
static uint32_t lastSendMs = 0;

void setup() {
  Serial.begin(115200);
  if (!startRadio()) return;

  printStationMac("DUMMY SENDER");
  if (!addReceiver(RECEIVER_MAC)) return;

  bootId = esp_random();
  lastSendMs = millis() - SEND_INTERVAL_MS;
  ready = true;
}

void loop() {
  const uint32_t now = millis();
  if (ready && now - lastSendMs >= SEND_INTERVAL_MS) {
    lastSendMs = now;
    const uint8_t classIndex = static_cast<uint8_t>(sequence % CLASS_COUNT);
    Frame frame = {bootId, sequence++, now, classIndex, {50, 50, 50, 50}};
    frame.probabilities[classIndex] = 850;

    Payload payload;
    encode(frame, payload);
    const esp_err_t result = esp_now_send(RECEIVER_MAC, payload, sizeof(payload));
    Serial.printf("TX seq=%lu class=%s %s\n", static_cast<unsigned long>(frame.sequence),
                  className(classIndex), result == ESP_OK ? "queued" : esp_err_to_name(result));
  }
  delay(10);
}
