#pragma once

#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <string.h>
#include "SentraF5Bench.h"

namespace sentra_f5 {

inline bool checkRadio(const char *operation, esp_err_t result) {
  if (result == ESP_OK) return true;
  Serial.printf("ERROR %s: %s\n", operation, esp_err_to_name(result));
  return false;
}

inline bool startRadio() {
  if (!WiFi.mode(WIFI_STA)) {
    Serial.println("ERROR starting Wi-Fi station");
    return false;
  }
  WiFi.setAutoReconnect(false);
  WiFi.disconnect();

  return checkRadio("disable Wi-Fi power save", esp_wifi_set_ps(WIFI_PS_NONE)) &&
         checkRadio("set Wi-Fi channel", esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE)) &&
         checkRadio("initialize ESP-NOW", esp_now_init());
}

inline bool addReceiver(const uint8_t (&mac)[6]) {
  const uint8_t unset[6] = {};
  if ((mac[0] & 1) || memcmp(mac, unset, sizeof(mac)) == 0) {
    Serial.println("ERROR configure RECEIVER_MAC with the receiver's STA_MAC");
    return false;
  }
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, mac, sizeof(mac));
  peer.channel = CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  return checkRadio("add receiver", esp_now_add_peer(&peer));
}

inline void printStationMac(const char *role, const char *prefix = "") {
  uint8_t mac[6] = {};
  const uint8_t unset[6] = {};
  const unsigned channel = CHANNEL;
  if (!checkRadio("read Wi-Fi station MAC", esp_wifi_get_mac(WIFI_IF_STA, mac)) ||
      memcmp(mac, unset, sizeof(mac)) == 0) {
    Serial.printf("%sF5 %s STA_MAC=UNAVAILABLE channel=%u\n", prefix, role, channel);
    return;
  }
  Serial.printf("%sF5 %s STA_MAC=%02X:%02X:%02X:%02X:%02X:%02X channel=%u\n",
                prefix, role, unsigned(mac[0]), unsigned(mac[1]), unsigned(mac[2]),
                unsigned(mac[3]), unsigned(mac[4]), unsigned(mac[5]), channel);
}

}  // namespace sentra_f5
