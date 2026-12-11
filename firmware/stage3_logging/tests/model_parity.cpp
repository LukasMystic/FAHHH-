#include "../model_generated.h"
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace stage3;

bool readFlag(double value) {
  if (value != 0 && value != 1) throw std::invalid_argument("wrong binary flag");
  return value == 1;
}

Sample readSample(const double* row) {
  if (row[0] < 0 || row[0] > UINT32_MAX || std::floor(row[0]) != row[0]) {
    throw std::invalid_argument("wrong uint32 timestamp");
  }
  const bool echoOk = readFlag(row[10]);
  // The exported fixtures use zero for missing echoes. Serial emits NaN.
  return {
    static_cast<uint32_t>(row[0]), echoOk ? static_cast<float>(row[1]) : NAN,
    static_cast<float>(row[2]), static_cast<float>(row[3]),
    static_cast<float>(row[4]), static_cast<float>(row[5]), static_cast<float>(row[6]),
    static_cast<float>(row[7]), static_cast<float>(row[8]), static_cast<float>(row[9]),
    echoOk, readFlag(row[11])
  };
}

int main(int argc, char** argv) {
  if (argc != 2) {
    std::cerr << "Usage: model_parity f1_parity.csv\n";
    return 2;
  }
  std::ifstream file(argv[1]);
  if (!file) {
    std::cerr << "Could not open vectors\n";
    return 2;
  }

  // V2 exports eight 12-column samples, then the gate, class and probabilities.
  constexpr size_t fieldsPerSample = 12;
  constexpr size_t gateColumn = F1_WIN * fieldsPerSample;
  constexpr size_t classColumn = gateColumn + 1;
  constexpr size_t probabilityColumn = classColumn + 1;
  constexpr double probabilityTolerance = 0.0001;
  size_t count = 0, usable = 0, mismatch = 0;
  double maxProbabilityError = 0;
  std::string line;
  while (std::getline(file, line)) {
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line.empty()) continue;
    ++count;
    try {
      // A float would lose millisecond resolution near the uint32 wrap.
      std::vector<double> fields;
      std::istringstream stream(line);
      std::string value;
      while (std::getline(stream, value, ',')) {
        size_t consumed = 0;
        const double number = std::stod(value, &consumed);
        if (consumed != value.size() || !std::isfinite(number)) {
          throw std::invalid_argument("nonfinite or malformed value");
        }
        fields.push_back(number);
      }
      if (fields.size() != probabilityColumn + F1_N_CLASS || line.back() == ',') {
        throw std::invalid_argument("wrong column count");
      }
      const bool expectedGate = readFlag(fields[gateColumn]);
      const double expectedClass = fields[classColumn];
      if (expectedGate ? (expectedClass < 0 || expectedClass >= F1_N_CLASS ||
                          std::floor(expectedClass) != expectedClass) : expectedClass != -1) {
        throw std::invalid_argument("wrong class index");
      }

      FeatureWindow window;
      Features features{};
      bool ready = false;
      for (size_t i = 0; i < F1_WIN; ++i) {
        ready = window.update(readSample(&fields[i * fieldsPerSample]), features);
        if (ready && i + 1 < F1_WIN) throw std::invalid_argument("window warmed up early");
      }

      bool matches = ready == expectedGate;
      if (ready && expectedGate) {
        ++usable;
        float probabilities[F1_N_CLASS];
        const Prediction p = predictGround(features, probabilities);
        matches = validPrediction(p) &&
                  std::string(F1_CLASS_NAMES[static_cast<int>(expectedClass)]) == className(p.cls);
        for (size_t i = 0; i < F1_N_CLASS; ++i) {
          const double expected = fields[probabilityColumn + i];
          if (expected < 0 || expected > 1) throw std::invalid_argument("wrong probability");
          const double error = std::fabs(probabilities[i] - expected);
          if (error > maxProbabilityError) maxProbabilityError = error;
          matches = matches && error <= probabilityTolerance;
        }
      }
      if (!matches) {
        ++mismatch;
        if (mismatch <= 5) std::cerr << "Mismatch at vector " << count << "\n";
      }
    } catch (const std::exception& error) {
      std::cerr << "Invalid vector " << count << ": " << error.what() << "\n";
      return 2;
    }
  }
  std::cout << "Compared " << count << " windows, " << usable << " usable, "
            << mismatch << " mismatches. Max absolute probability error: "
            << maxProbabilityError << "\n";
  return usable && mismatch == 0 ? 0 : 1;
}
