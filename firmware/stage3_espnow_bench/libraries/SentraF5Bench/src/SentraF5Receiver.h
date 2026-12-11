#pragma once

#include <esp_idf_version.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include "SentraF5BenchRadio.h"

namespace sentra_f5 {

// ESP-NOW registers one receive callback per board.
class Receiver {
 public:
  static Receiver &instance() {
    static Receiver receiver;
    return receiver;
  }

  void begin(const char *prefix = "") {
    logPrefix = prefix;
    if (!startRadio()) return;

    printStationMac("RECEIVER", logPrefix);
    queue = xQueueCreate(8, sizeof(Reception));
    if (!queue) {
      Serial.println("ERROR could not allocate F5 receive queue");
      return;
    }
    if (!checkRadio("register receiver", esp_now_register_recv_cb(onReceive))) {
      vQueueDelete(queue);
      queue = nullptr;
      return;
    }
    Serial.printf("%sF5 LINK=UNKNOWN waiting for sender\n", logPrefix);
  }

  void poll() {
    if (!queue) return;

    // Service one frame per loop so queued radio traffic cannot monopolize the loop.
    Reception reception;
    if (xQueueReceive(queue, &reception, 0) == pdTRUE) accept(reception);
    if (live && !linkState.fresh(millis())) {
      live = false;
      Serial.printf("%sF5 LINK=UNKNOWN packet timeout\n", logPrefix);
    }
  }

  const char *displayClass(uint32_t now) const {
    return linkState.fresh(now) ? mqttClassName(lastClass) : "UNKNOWN";
  }

 private:
  struct Reception {
    uint32_t receivedMs;
    uint8_t source[6];
    Payload payload;
  };

  Receiver() = default;
  QueueHandle_t queue = nullptr;
  LinkState linkState;
  uint8_t senderMac[6] = {};
  uint8_t lastClass = CLASS_COUNT;
  bool live = false;
  const char *logPrefix = "";

#if ESP_IDF_VERSION_MAJOR >= 5
  static void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int length) {
    const uint8_t *source = info ? info->src_addr : nullptr;
#else
  static void onReceive(const uint8_t *source, const uint8_t *data, int length) {
#endif
    if (!source || !data || length != static_cast<int>(sizeof(Payload))) return;

    Reception reception;
    reception.receivedMs = millis();
    memcpy(reception.source, source, sizeof(reception.source));
    memcpy(reception.payload, data, sizeof(reception.payload));
    xQueueSend(instance().queue, &reception, 0);
  }

  void accept(const Reception &reception) {
    if (linkState.received && memcmp(senderMac, reception.source, sizeof(senderMac)) != 0) return;
    if (millis() - reception.receivedMs >= STALE_MS) return;

    Frame frame;
    if (!decode(reception.payload, sizeof(reception.payload), frame)) return;
    uint32_t missed;
    const bool newBoot = !linkState.received || linkState.bootId != frame.bootId;
    if (!linkState.accept(frame, reception.receivedMs, missed)) return;

    memcpy(senderMac, reception.source, sizeof(senderMac));
    lastClass = frame.classIndex;
    if (!live) Serial.printf("%sF5 LINK=LIVE\n", logPrefix);
    live = true;
    Serial.printf("%sRX seq=%lu boot=%08lx new_boot=%u missed=%lu class=%s "
                  "prob=%u,%u,%u,%u camera_ms=%lu rx_ms=%lu mqtt_class=%s\n",
                  logPrefix, static_cast<unsigned long>(frame.sequence),
                  static_cast<unsigned long>(frame.bootId), static_cast<unsigned>(newBoot),
                  static_cast<unsigned long>(missed), className(frame.classIndex),
                  static_cast<unsigned>(frame.probabilities[0]),
                  static_cast<unsigned>(frame.probabilities[1]),
                  static_cast<unsigned>(frame.probabilities[2]),
                  static_cast<unsigned>(frame.probabilities[3]),
                  static_cast<unsigned long>(frame.cameraMs),
                  static_cast<unsigned long>(reception.receivedMs), mqttClassName(frame.classIndex));
  }
};

}  // namespace sentra_f5
