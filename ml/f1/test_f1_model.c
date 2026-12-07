// Checks f1_model.h against Python: same features, same prediction on every window.
#include <stdio.h>
#include <stdlib.h>
#include "f1_model.h"
int main(int argc, char **argv) {
  FILE *f = fopen(argv[1], "r"); if (!f) return 2;
  int n = 0, ok = 0; char line[8192];
  while (fgets(line, sizeof line, f)) {
    f1_row_t rows[F1_WIN]; char *p = line;
    for (int i = 0; i < F1_WIN; i++) {
      float v[10]; for (int k = 0; k < 10; k++) v[k] = strtof(p, &p), p += (*p == ',');
      rows[i] = (f1_row_t){v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], (int)v[9]};
    }
    int want = (int)strtof(p, &p); float feat[F1_N_FEAT];
    f1_features(rows, feat); int got = f1_predict(feat, NULL);
    n++; ok += got == want;
    if (got != want && n - ok <= 5) printf("mismatch at window %d: C=%d Python=%d\n", n, got, want);
  }
  printf("windows=%d match=%d (%.2f%%)\n", n, ok, 100.0 * ok / n);
  return ok == n ? 0 : 1;
}
