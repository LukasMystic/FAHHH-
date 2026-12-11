#pragma once
#include <stdint.h>

// PROPOSED Stage 3 pins from the schema PR. Gebi must approve the actual
// board, level shifting and wiring before this sketch is flashed.
constexpr int PIN_TRIG = 26;
constexpr int PIN_ECHO = 27;
constexpr int PIN_MPU_SDA = 21;
constexpr int PIN_MPU_SCL = 22;
constexpr uint8_t MPU_ADDRESS = 0x68;  // AD0 low; verify actual module
constexpr uint32_t SAMPLE_PERIOD_MS = 125;  // target 8 Hz, not a measured rate
constexpr uint32_t ECHO_TIMEOUT_US = 25000;
constexpr uint16_t I2C_TIMEOUT_MS = 25;
constexpr uint32_t MPU_RETRY_MS = 1000;
constexpr unsigned long SERIAL_BAUD = 115200;
