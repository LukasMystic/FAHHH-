// SENTRA Stage 3: real ESP32 -> HiveMQ public broker -> Streamlit dashboard.
//
// Stanley's connectivity test, NOT the team firmware. Stage 2 only ran this
// path in Wokwi; this checks it on the real board:
//   1. The ESP32 joins real Wi-Fi and reaches broker.hivemq.com over TLS (8883).
//   2. The dashboard (dashboard/app.py, Live, ground preset) shows it Online,
//      then No data and Offline (Last Will) when the board is unplugged.
//   3. loop() keeps running on time while the network task works.
//
// Payloads follow the C3 v5 DRAFT the dashboard reads (not agreed yet).
// The predicted class is MADE UP (it cycles every 10 s, confidence fixed at
// 0.50, source CONNECTIVITY_TEST): this board has no sensors or model.
// The three readings are real: Wi-Fi signal, free memory, slowest loop.
// Never use the class or confidence from this sketch as test evidence.
//
// Do not run it at the same time as fake_publisher_v5.py or the real firmware:
// all of them report as unit-01 and the dashboard would mix their messages.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <atomic>
#include "secrets.h"   // WIFI_SSID, WIFI_PASSWORD (copy secrets.example.h; git-ignored)

constexpr char MQTT_HOST[] = "broker.hivemq.com";
constexpr uint16_t MQTT_PORT = 8883;
constexpr char CLIENT_ID[] = "fahhh-esp32-real-test-stanley";  // own id, never the firmware's
constexpr char T_STATUS[] = "sic8/fahhh/device/status";
constexpr char T_EVENTS[] = "sic8/fahhh/device/events";
constexpr char T_ONLINE[] = "sic8/fahhh/device/online";

constexpr int PIN_LED = 17;                 // the LED from the bench wiring (through its resistor)
constexpr uint32_t STATUS_EVERY_MS = 2000;  // heartbeat, as in C3
constexpr uint32_t CLASS_EVERY_MS = 10000;  // made-up class change, to exercise device/events
constexpr uint32_t REPORT_EVERY_MS = 5000;  // [TEST] line on Serial

const char* CLASSES[] = {"SAFE_FLOOR", "EDGE", "OBSTACLE"};

// ---------------------------------------------------------------- network task (C3 pattern)

struct Tx { bool event; char json[256]; };
QueueHandle_t txQueue = nullptr;
std::atomic<bool> mqttReady{false};
std::atomic<uint32_t> published{0}, publishFailed{0}, dropped{0}, connects{0}, lastConnectMs{0};

// Called from loop() only. Never waits: while offline, messages are dropped (QoS 0, as in C3).
bool queueJson(bool event, const char* json) {
  if (!txQueue || !mqttReady.load()) { dropped++; return false; }
  Tx m{};
  m.event = event;
  int n = snprintf(m.json, sizeof(m.json), "%s", json);
  if (n < 0 || n >= (int)sizeof(m.json)) { dropped++; return false; }
  if (xQueueSend(txQueue, &m, 0) != pdTRUE) { dropped++; return false; }
  return true;
}

void mqttTask(void*) {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  WiFiClientSecure net;
  // Test only: the connection is encrypted, but the broker's certificate is NOT checked.
  // The real firmware should verify it (listed as a follow-up in the README).
  net.setInsecure();
  PubSubClient mqtt(net);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(30);       // as in C3: the broker sends the Last Will about 45 s after silence
  mqtt.setSocketTimeout(5);

  Tx m{};
  bool tried = false;
  uint32_t lastTry = 0, wifiSince = millis();
  bool wifiReported = false;
  // Telemetry waits until publish() accepts the retained online "1" (PR #21 review): the dashboard
  // uses that "1" to start a new session, so readings must never resume without it. At QoS 0,
  // "accepted" means written to the connection; the broker sends no confirmation.
  bool announced = false, announceTried = false;
  uint32_t lastAnnounce = 0, announceFailed = 0;

  for (;;) {
    if (WiFi.status() != WL_CONNECTED) {
      mqttReady.store(false);
      wifiReported = false;
      while (xQueueReceive(txQueue, &m, 0) == pdTRUE) {}
      if (millis() - wifiSince >= 15000UL) {
        wifiSince = millis();
        Serial.println("[NET] Wi-Fi not connected yet, retrying");
        WiFi.reconnect();
      }
      vTaskDelay(pdMS_TO_TICKS(100));
      continue;
    }
    if (!wifiReported) {
      wifiReported = true;
      Serial.printf("[NET] Wi-Fi connected, IP %s, signal %d dBm\n",
                    WiFi.localIP().toString().c_str(), WiFi.RSSI());
    }
    if (!mqtt.connected()) {
      mqttReady.store(false);
      announced = false;
      announceTried = false;
      while (xQueueReceive(txQueue, &m, 0) == pdTRUE) {}
      if (!tried || millis() - lastTry >= 5000UL) {
        tried = true;
        lastTry = millis();
        Serial.printf("[NET] connecting to %s:%u (TLS)...\n", MQTT_HOST, MQTT_PORT);
        uint32_t t0 = millis();
        bool ok = mqtt.connect(CLIENT_ID, nullptr, nullptr, T_ONLINE, 1, true, "0");  // Last Will "0", retained
        lastConnectMs.store(millis() - t0);
        if (ok) {
          connects++;
          Serial.printf("[NET] MQTT connected in %lu ms\n", (unsigned long)lastConnectMs.load());
          // The online "1" is sent just below, before any telemetry.
        } else {
          Serial.printf("[NET] MQTT connect FAILED after %lu ms, state=%d\n",
                        (unsigned long)lastConnectMs.load(), mqtt.state());
        }
      }
      vTaskDelay(pdMS_TO_TICKS(50));
      continue;
    }
    mqtt.loop();
    if (!announced) {
      // "1", retained, after every connect (C3). Retry every 1 s until it is accepted.
      if (!announceTried || millis() - lastAnnounce >= 1000UL) {
        announceTried = true;
        lastAnnounce = millis();
        if (mqtt.publish(T_ONLINE, "1", true)) {
          announced = true;
          mqttReady.store(true);
          Serial.println("[NET] online 1 published (retained); telemetry on");
        } else {
          announceFailed++;
          Serial.printf("[NET] online 1 publish FAILED (%lu so far); telemetry held back, retrying in 1 s\n",
                        (unsigned long)announceFailed);
        }
      }
      vTaskDelay(pdMS_TO_TICKS(10));
      continue;
    }
    if (xQueueReceive(txQueue, &m, 0) == pdTRUE) {
      if (mqtt.publish(m.event ? T_EVENTS : T_STATUS, m.json)) published++;
      else publishFailed++;
    }
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

// ---------------------------------------------------------------- main loop

uint32_t lastStatus = 0, lastClass = 0, lastReport = 0, lastLoop = 0, loopMaxMs = 0;
int cls = 0;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  delay(200);
  Serial.println("# SENTRA real ESP32 -> HiveMQ test. Class is MADE UP; readings are real. Not the firmware.");
  txQueue = xQueueCreate(8, sizeof(Tx));
  xTaskCreatePinnedToCore(mqttTask, "mqtt", 16384, nullptr, 1, nullptr, 0);
  lastLoop = millis();
}

void loop() {
  const uint32_t now = millis();
  const uint32_t gap = now - lastLoop;
  lastLoop = now;
  if (gap > loopMaxMs) loopMaxMs = gap;

  const bool ready = mqttReady.load();
  // LED: slow blink (0.5 s) when connected to the broker, fast blink (0.1 s) when not
  digitalWrite(PIN_LED, ((now / (ready ? 500 : 100)) % 2) ? HIGH : LOW);

  char buf[256];
  if (now - lastClass >= CLASS_EVERY_MS) {
    lastClass = now;
    cls = (cls + 1) % 3;
    snprintf(buf, sizeof(buf),
             "{\"device_id\":\"unit-01\",\"uptime_s\":%lu,\"event\":\"CLASS_CHANGED\","
             "\"predicted_class\":\"%s\",\"confidence\":0.50,\"source\":\"CONNECTIVITY_TEST\"}",
             (unsigned long)(now / 1000), CLASSES[cls]);
    queueJson(true, buf);
  }
  if (now - lastStatus >= STATUS_EVERY_MS) {
    lastStatus = now;
    const int rssi = WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : -127;
    const int signalPct = rssi <= -100 ? -1 : constrain(2 * (rssi + 100), 0, 100);  // -1 = no reading
    snprintf(buf, sizeof(buf),
             "{\"device_id\":\"unit-01\",\"uptime_s\":%lu,\"predicted_class\":\"%s\",\"confidence\":0.50,"
             "\"help\":0,\"source\":\"CONNECTIVITY_TEST\",\"wifi_signal_pct\":%d,\"free_heap_kb\":%lu,"
             "\"loop_max_ms\":%lu}",
             (unsigned long)(now / 1000), CLASSES[cls], signalPct,
             (unsigned long)(ESP.getFreeHeap() / 1024), (unsigned long)loopMaxMs);
    queueJson(false, buf);
  }
  if (now - lastReport >= REPORT_EVERY_MS) {
    lastReport = now;
    Serial.printf("[TEST] uptime=%lus mqtt=%s published=%lu failed=%lu dropped=%lu connects=%lu "
                  "lastConnectMs=%lu loopMaxMs=%lu\n",
                  (unsigned long)(now / 1000), ready ? "up" : "down",
                  (unsigned long)published.load(), (unsigned long)publishFailed.load(),
                  (unsigned long)dropped.load(), (unsigned long)connects.load(),
                  (unsigned long)lastConnectMs.load(), (unsigned long)loopMaxMs);
    loopMaxMs = 0;
  }
  delay(10);
}
