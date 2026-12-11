#include <SentraF5Bench.h>
#include <assert.h>
#include <string.h>

using namespace sentra_f5;

int main() {
  const Frame expected = {0x12345678u, 0x9abcdef0u, 0x01020304u, 3, {50, 50, 50, 850}};
  const Payload golden = {'F', '5', 1, 3, 0x78, 0x56, 0x34, 0x12, 0xf0, 0xde, 0xbc, 0x9a,
                          4, 3, 2, 1, 50, 0, 50, 0, 50, 0, 0x52, 0x03};
  Payload bytes;
  encode(expected, bytes);
  assert(memcmp(bytes, golden, sizeof(bytes)) == 0);

  Frame actual;
  assert(decode(bytes, sizeof(bytes), actual));
  assert(actual.bootId == expected.bootId && actual.sequence == expected.sequence);
  for (uint8_t index = 0; index < CLASS_COUNT; ++index) {
    assert(actual.probabilities[index] == expected.probabilities[index]);
  }
  assert(actual.cameraMs == expected.cameraMs && actual.classIndex == expected.classIndex);
  assert(strcmp(className(actual.classIndex), "warning_block") == 0);
  assert(!decode(bytes, sizeof(bytes) - 1, actual));

  bytes[0] = 'X';
  assert(!decode(bytes, sizeof(bytes), actual));
  bytes[0] = 'F';
  bytes[2] = VERSION + 1;
  assert(!decode(bytes, sizeof(bytes), actual));
  bytes[2] = VERSION;
  bytes[3] = CLASS_COUNT;
  assert(!decode(bytes, sizeof(bytes), actual));
  bytes[3] = expected.classIndex;
  bytes[17] = 4;  // First probability exceeds 1000.
  assert(!decode(bytes, sizeof(bytes), actual));

  LinkState link;
  uint32_t missed;
  assert(!link.fresh(500));
  assert(link.accept(expected, 500, missed) && missed == 0);
  assert(!link.accept(expected, 2000, missed));  // Duplicate does not refresh the link.
  assert(link.fresh(2499));
  assert(!link.fresh(2500));

  Frame next = expected;
  next.sequence += 3;
  assert(link.accept(next, 3000, missed) && missed == 2 && link.fresh(3000));
  assert(!link.accept(expected, 3001, missed));  // Out-of-order packet.
  next.bootId++;
  next.sequence = 0;
  assert(link.accept(next, 3002, missed) && missed == 0);  // Camera reboot.

  LinkState wrap;
  next.sequence = UINT32_MAX;
  assert(wrap.accept(next, UINT32_MAX - 1000, missed));
  next.sequence = 0;
  assert(wrap.accept(next, UINT32_MAX - 999, missed) && missed == 0);
  assert(wrap.fresh(999));
  assert(!wrap.fresh(1000));
}
