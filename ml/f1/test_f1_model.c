// Parity check: f1_model.h vs Python (same feature path as training) on every stride-1 window.
// Usage: gcc -O2 test_f1_model.c -lm -o test_f1 && ./test_f1 data/f1_parity.csv
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "f1_model.h"
int main(int argc, char **argv) {
  FILE *f = fopen(argc > 1 ? argv[1] : "data/f1_parity.csv", "r"); if (!f) { perror("open"); return 2; }
  static char line[16384]; int n = 0, ok_gate = 0, used = 0, ok_cls = 0; double maxd = 0;
  while (fgets(line, sizeof line, f)) {
    f1_row_t rows[F1_WIN]; char *p = line;
    for (int i = 0; i < F1_WIN; i++) {
      double v[12]; for (int k = 0; k < 12; k++) { v[k] = strtod(p, &p); if (*p == ',') p++; }
      rows[i] = (f1_row_t){(uint32_t)v[0], (float)v[1], (float)v[2], (float)v[3], (float)v[4], (float)v[5], (float)v[6],
                           (float)v[7], (float)v[8], (float)v[9], (uint8_t)v[10], (uint8_t)v[11]};
    }
    double py[5]; for (int k = 0; k < 5; k++) { py[k] = strtod(p, &p); if (*p == ',') p++; }
    n++; int gate = f1_window_ok(rows); ok_gate += gate == (int)py[0];
    if (gate && py[0]) {
      float feat[F1_N_FEAT], pr[F1_N_CLASS]; f1_features(rows, feat); int c = f1_predict(feat, pr);
      used++; ok_cls += c == (int)py[1];
      for (int k = 0; k < F1_N_CLASS; k++) { double d = fabs(pr[k] - py[2 + k]); if (d > maxd) maxd = d; }
    }
  }
  printf("windows=%d gate_match=%d usable=%d class_match=%d max_prob_diff=%.2e\n", n, ok_gate, used, ok_cls, maxd);
  if (n == 0 || used == 0) { printf("FAIL: empty fixture (no windows or no usable predictions)\n"); return 1; }
  return (ok_gate == n && ok_cls == used && maxd < 1e-4) ? 0 : 1;
}
