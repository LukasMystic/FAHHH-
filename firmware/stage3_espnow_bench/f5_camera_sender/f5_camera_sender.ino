#include <SIC_8_inferencing.h>
#include "edge-impulse-sdk/dsp/image/processing.hpp"
#include <SentraF5Bench.h>
#include <SentraF5BenchRadio.h>
#include <esp_camera.h>
#include <esp_heap_caps.h>
#include <esp_idf_version.h>
#include <esp_random.h>
#include <img_converters.h>
#include "f5_smoothing.h"

using namespace sentra_f5;

#if !defined(EI_CLASSIFIER_SENSOR) || EI_CLASSIFIER_SENSOR != EI_CLASSIFIER_SENSOR_CAMERA
#error "Install the SIC_8_inferencing Arduino export from PR #25."
#endif

static_assert(EI_CLASSIFIER_INPUT_WIDTH == 96 && EI_CLASSIFIER_INPUT_HEIGHT == 96,
              "F5 requires the 96 x 96 E2b export.");
static_assert(EI_CLASSIFIER_LABEL_COUNT == CLASS_COUNT, "F5 requires four labels.");
static_assert(EI_CLASSIFIER_RESIZE_MODE == EI_CLASSIFIER_RESIZE_SQUASH,
              "F5 E2b was trained on squashed inputs.");

// Use the Wi-Fi station MAC of the ESP32 cane running f5_receiver.ino.
constexpr uint8_t RECEIVER_MAC[6] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
constexpr size_t FRAME_WIDTH = 640;
constexpr size_t FRAME_HEIGHT = 480;
constexpr size_t RGB_BYTES = 3;

static uint8_t *decodedImage = nullptr;
static uint8_t *modelImage = nullptr;
static Smoother smoother;
static bool ready = false;
static uint32_t bootId = 0;
static uint32_t sequence = 0;
static uint32_t lastCaptureStartMs = 0;

static bool startCamera() {
  if (!psramFound()) {
    Serial.println("ERROR no PSRAM found; select AI Thinker ESP32-CAM with PSRAM enabled");
    return false;
  }

  // AI Thinker ESP32-CAM pin assignment from the export's camera example.
  camera_config_t config = {};
  config.pin_pwdn = 32;
  config.pin_reset = -1;
  config.pin_xclk = 0;
#if ESP_IDF_VERSION_MAJOR >= 5
  config.pin_sccb_sda = 26;
  config.pin_sccb_scl = 27;
#else
  config.pin_sscb_sda = 26;
  config.pin_sscb_scl = 27;
#endif
  config.pin_d7 = 35;
  config.pin_d6 = 34;
  config.pin_d5 = 39;
  config.pin_d4 = 36;
  config.pin_d3 = 21;
  config.pin_d2 = 19;
  config.pin_d1 = 18;
  config.pin_d0 = 5;
  config.pin_vsync = 25;
  config.pin_href = 23;
  config.pin_pclk = 22;
  config.xclk_freq_hz = 20000000;
  config.ledc_timer = LEDC_TIMER_0;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_VGA;
  config.jpeg_quality = 12;
  config.fb_count = 1;
  config.fb_location = CAMERA_FB_IN_PSRAM;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  if (!checkRadio("initialize camera", esp_camera_init(&config))) return false;

  const uint32_t memory = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
  decodedImage = static_cast<uint8_t *>(heap_caps_malloc(FRAME_WIDTH * FRAME_HEIGHT * RGB_BYTES, memory));
  modelImage = static_cast<uint8_t *>(heap_caps_malloc(EI_CLASSIFIER_NN_INPUT_FRAME_SIZE, memory));
  if (decodedImage && modelImage) return true;

  heap_caps_free(decodedImage);
  heap_caps_free(modelImage);
  esp_camera_deinit();
  Serial.println("ERROR allocate camera image buffers in PSRAM");
  return false;
}

static bool captureImage(uint32_t &captureMs) {
  camera_fb_t *frame = esp_camera_fb_get();
  if (!frame) {
    Serial.println("ERROR capture image");
    return false;
  }

  captureMs = millis();
  const bool decoded = frame->width == FRAME_WIDTH && frame->height == FRAME_HEIGHT &&
      frame->format == PIXFORMAT_JPEG && fmt2rgb888(frame->buf, frame->len, frame->format, decodedImage);
  esp_camera_fb_return(frame);
  if (!decoded) {
    Serial.println("ERROR decode VGA JPEG");
    return false;
  }

  // Resize the whole photo to reproduce the E2b Squash input geometry.
  const int status = ei::image::processing::resize_image(
      decodedImage, FRAME_WIDTH, FRAME_HEIGHT, modelImage,
      EI_CLASSIFIER_INPUT_WIDTH, EI_CLASSIFIER_INPUT_HEIGHT, RGB_BYTES);
  if (status != 0) Serial.printf("ERROR resize image: %d\n", status);
  return status == 0;
}

static int imageData(size_t offset, size_t length, float *out) {
  const size_t pixels = EI_CLASSIFIER_INPUT_WIDTH * EI_CLASSIFIER_INPUT_HEIGHT;
  if (offset > pixels || length > pixels - offset) return -1;
  const uint8_t *pixel = modelImage + offset * RGB_BYTES;
  for (size_t i = 0; i < length; ++i, pixel += RGB_BYTES) {
    // The ESP32 JPEG converter returns BGR bytes. Edge Impulse expects packed RGB.
    out[i] = (static_cast<uint32_t>(pixel[2]) << 16) |
             (static_cast<uint32_t>(pixel[1]) << 8) | pixel[0];
  }
  return 0;
}

void setup() {
  Serial.begin(115200);
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    if (strcmp(ei_classifier_inferencing_categories[i], className(i)) != 0) {
      Serial.printf("ERROR unexpected E2b label at index %u\n", unsigned(i));
      return;
    }
  }
  if (!startCamera() || !startRadio() || !addReceiver(RECEIVER_MAC)) return;

  printStationMac("E2B SENDER");
  bootId = esp_random();
  lastCaptureStartMs = millis() - SEND_INTERVAL_MS;
  ready = true;
  Serial.println("F5 E2b ready: VGA Squash 96x96, 3-photo average");
}

void loop() {
  const uint32_t now = millis();
  if (!ready || now - lastCaptureStartMs < SEND_INTERVAL_MS) {
    delay(5);
    return;
  }
  lastCaptureStartMs = now;
  uint32_t captureMs;
  if (!captureImage(captureMs)) return;

  ei::signal_t signal = {};
  signal.total_length = EI_CLASSIFIER_INPUT_WIDTH * EI_CLASSIFIER_INPUT_HEIGHT;
  signal.get_data = imageData;
  ei_impulse_result_t result = {};
  const EI_IMPULSE_ERROR inference = run_classifier(&signal, &result, false);
  if (inference != EI_IMPULSE_OK) {
    Serial.printf("ERROR run E2b classifier: %d\n", int(inference));
    return;
  }

  float scores[CLASS_COUNT];
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    const float score = result.classification[i].value;
    if (!(score >= 0.0f && score <= 1.0f)) {
      Serial.println("ERROR invalid E2b class score");
      return;
    }
    scores[i] = score;
  }

  float averaged[CLASS_COUNT];
  const uint8_t classIndex = smoother.push(scores, captureMs, averaged);
  Frame frame = {bootId, sequence++, captureMs, classIndex, {}};
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    frame.probabilities[i] = static_cast<uint16_t>(averaged[i] * FULL_PROBABILITY + 0.5f);
  }

  Payload payload;
  encode(frame, payload);
  const esp_err_t status = esp_now_send(RECEIVER_MAC, payload, sizeof(payload));
  Serial.printf("TX seq=%lu mqtt_class=%s confidence=%.3f frame_ms=%lu %s\n",
                static_cast<unsigned long>(frame.sequence), mqttClassName(classIndex), averaged[classIndex],
                static_cast<unsigned long>(millis() - now), status == ESP_OK ? "queued" : esp_err_to_name(status));
}
