#include "../model_generated.h"
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using namespace stage3;

int main(int argc, char** argv) {
  if (!MODEL_READY) { std::cerr << "No trained model; parity not evaluated.\n"; return 2; }
  if (argc != 2) { std::cerr << "Usage: model_parity parity_vectors.csv\n"; return 2; }
  std::ifstream file(argv[1]);
  std::string line;
  if (!std::getline(file, line)) return 2;
  if (!line.empty() && line.back() == '\r') line.pop_back();
  if (line != "distance_cm,pitch_deg,roll_deg,delta_cm,expected_class,confidence") {
    std::cerr << "Incorrect CSV header\n"; return 2;
  }
  size_t count = 0, mismatch = 0;
  while (std::getline(file, line)) {
    if (!line.empty() && line.back() == '\r') line.pop_back();
    if (line.empty()) continue;
    std::istringstream stream(line);
    std::vector<std::string> fields; std::string v;
    while (std::getline(stream, v, ',')) fields.push_back(v);
    if (fields.size() != 6) return 2;
    try {
      auto number = [](const std::string& x) {
        size_t pos = 0; float a = std::stof(x, &pos);
        if (pos != x.size() || !std::isfinite(a)) throw std::invalid_argument("invalid number");
        return a;
      };
      Features features{number(fields[0]), number(fields[1]), number(fields[2]), number(fields[3])};
      const float expectedConfidence = number(fields[5]);
      if (expectedConfidence < 0 || expectedConfidence > 1) return 2;
      if (fields[4] != "SAFE_FLOOR" && fields[4] != "EDGE" && fields[4] != "OBSTACLE") return 2;
      Prediction p = predictGround(features); ++count;
      if (!validPrediction(p) || fields[4] != className(p.cls) ||
          std::fabs(p.confidence - expectedConfidence) > 0.0001f) {
        ++mismatch; std::cerr << "Mismatch row " << count << "\n";
      }
    } catch (const std::exception&) { return 2; }
  }
  std::cout << "Compared " << count << " rows; " << mismatch << " mismatches\n";
  return count && mismatch == 0 ? 0 : 1;
}
