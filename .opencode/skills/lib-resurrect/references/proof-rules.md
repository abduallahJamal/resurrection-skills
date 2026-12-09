# Proof Rules — Differential Fuzzing Semantics (G3/G4)

Read this before trusting or disputing a certificate.

## 1. What "PASS" Means

For one function: every generated input (seeded RNG, `--cases` count) was passed to **both** libraries in-process via ctypes, and every pair of outputs compared equal under §3 rules. PASS = 100% equal. There is no partial credit and no sampled PASS.

This is observational equivalence on the generated domain — strong evidence, not a formal proof. The certificate records seed + case count so anyone can reproduce or extend the run.

## 2. Input Generation (per type)

| Type | Mix |
| :--- | :--- |
| `i32`/`u32`/`i64`/`u64` | 30% edge values (0, ±1, ±100, 65535/6, INT_MIN/MAX…), 35% small range (±1000), 35% full-range uniform |
| `f32`/`f64` | 20% edges (0.0, -0.0, ±1, ±1e308, subnormals), 50% uniform ±1000, 30% uniform ±1e150 |
| `bool` | 0 / 1 equally |
| `cstr` | Fixed corpus (empty, ASCII, **Arabic UTF-8**, 500-char string, whitespace/tab) + random ASCII strings 0–64 chars, passed as bytes |

Generation is seeded (`random.Random(seed)`), consumed in signature order — identical seed + signatures + case count ⇒ identical campaign.

## 3. Output Comparison

- Integers/bool/strings: exact equality.
- Floats: equal iff both NaN, or both infinite with same sign, or `|a−b| ≤ 1e-9 · max(1, |a|, |b|)`.
- Exceptions (ctypes-level) are recorded as the output value string; a crash of the host process cannot be caught — isolate suspect functions in a separate run.

## 4. Hard Limits (v1) — Spec-Only Territory

Excluded from certification, must appear in G2 accounting as spec-only:

- Functions with **state** (globals, static counters, RNG sequence, caches) — outputs depend on call history, not just arguments
- **Out-parameters / pointer returns / structs** — signature language is value-only
- Functions touching files, registry, network, GUI, threads, or time (`GetTickCount`-class volatility)
- Variadic functions and callbacks

These get written specs (interface + observed behavior + counterexamples where probing was possible), never certificates.

## 5. Signatures JSON

```json
{ "functions": [
  { "name": "calc_tax", "args": ["i32", "i32"], "ret": "i32" },
  { "name": "calc_strlen", "args": ["cstr"], "ret": "i32" }
] }
```

Types: `i32 u32 i64 u64 f32 f64 bool cstr`. Derive from the decompiled lift; sanity-check signedness with negative-edge probes (signed vs unsigned shows up immediately as counterexamples, which is the system working as intended).
