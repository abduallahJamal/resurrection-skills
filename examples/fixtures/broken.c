/* Fixture "broken clone": two deliberate bugs vs calc.c.
 * - calc_clamp: returns hi-1 when v > hi (off-by-one at the upper bound)
 * - calc_tax: truncates instead of rounding half-up
 * Differential fuzzing must FAIL calc_clamp and calc_tax with counterexamples,
 * and PASS the remaining four functions. */
#include <stdint.h>

#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

EXPORT int32_t calc_add(int32_t a, int32_t b) {
    return (int32_t)((uint32_t)a + (uint32_t)b);
}

EXPORT int32_t calc_clamp(int32_t v, int32_t lo, int32_t hi) {
    if (v < lo) return lo;
    if (v > hi) return hi - 1; /* BUG: off-by-one */
    return v;
}

EXPORT int32_t calc_tax(int32_t cents, int32_t rate_bps) {
    return (int32_t)(((int64_t)cents * (int64_t)rate_bps) / 10000); /* BUG: no rounding */
}

EXPORT int32_t calc_strlen(const char *s) {
    int32_t n = 0;
    if (!s) return -1;
    while (s[n]) n++;
    return n;
}

EXPORT double calc_hypot2(double a, double b) {
    return a * a + b * b;
}

EXPORT uint32_t calc_mix(uint32_t x) {
    x ^= x >> 16;
    x *= 0x7feb352dU;
    x ^= x >> 15;
    x *= 0x846ca68bU;
    x ^= x >> 16;
    return x;
}
