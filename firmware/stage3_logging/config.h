#pragma once
#include <stdint.h>

// PROPOSED Stage 3 pins from the schema PR. Gebi must approve the actual
// board, level shifting and wiring before this sketch is flashed.
constexpr int PIN_TRIG = 26;
constexpr int PIN_ECHO = 27;
constexpr int PIN_IMU_SDA = 21;
constexpr int PIN_IMU_SCL = 22;
constexpr uint8_t BNO055_ADDRESS = 0x28;  // use 0x29 if the breakout selects it
constexpr uint32_t SAMPLE_PERIOD_MS = 125;  // target 8 Hz, not a measured rate
constexpr uint32_t ECHO_TIMEOUT_US = 25000;
constexpr uint16_t I2C_TIMEOUT_MS = 25;
constexpr uint32_t IMU_RETRY_MS = 1000;
constexpr unsigned long SERIAL_BAUD = 115200;
