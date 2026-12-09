#!/usr/bin/env python3
"""diff_fuzz: differential equivalence fuzzer for resurrected libraries.

Loads the original and candidate libraries with ctypes, calls each exported
function (per a signatures JSON) with identical generated inputs on both,
and compares outputs. Produces a machine-readable certificate: per-function
PASS/FAIL with counterexamples (inputs where outputs diverged).

Deterministic for a given --seed. Supported arg/return types:
i32 u32 i64 u64 f32 f64 bool cstr. Pure value semantics only (v1):
no output pointers, no struct returns, no stateful functions.

Exit codes: 0 = every function PASS, 1 = any FAIL, 2 = load/signature error.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import random
import struct
import sys
from pathlib import Path

TYPE_MAP = {
    "i32": ctypes.c_int32,
    "u32": ctypes.c_uint32,
    "i64": ctypes.c_int64,
    "u64": ctypes.c_uint64,
    "f32": ctypes.c_float,
    "f64": ctypes.c_double,
    "bool": ctypes.c_bool,
    "cstr": ctypes.c_char_p,
}

INT_EDGES = {
    "i32": [0, 1, -1, 2, -2, 100, -100, 65535, 65536, 2**31 - 1, -(2**31)],
    "u32": [0, 1, 2, 100, 65535, 65536, 2**31, 2**32 - 1],
    "i64": [0, 1, -1, 100, -100, 2**63 - 1, -(2**63), 10**12],
    "u64": [0, 1, 2, 100, 2**63, 2**64 - 1, 10**12],
}
INT_RANGES = {
    "i32": (-(2**31), 2**31 - 1),
    "u32": (0, 2**32 - 1),
    "i64": (-(2**63), 2**63 - 1),
    "u64": (0, 2**64 - 1),
}
FLOAT_EDGES = [0.0, -0.0, 1.0, -1.0, 0.5, -0.5, 1e308, -1e308, 1e-308, 123456.789]
CSTR_CORPUS = [
    b"", b"a", b"hello", b"Hello, World!", b"  padded  ", b"with\ttab",
    "مرحبا بالعالم".encode("utf-8"), "شركة النور للتجارة".encode("utf-8"),
    b"x" * 500, b"12345", b"line1 line2",
]


def gen_value(rng: random.Random, type_name: str):
    if type_name in INT_EDGES:
        roll = rng.random()
        if roll < 0.30:
            return rng.choice(INT_EDGES[type_name])
        if roll < 0.65:
            return rng.randint(-1000, 1000)
        lo, hi = INT_RANGES[type_name]
        return rng.randint(lo, hi)
    if type_name in ("f32", "f64"):
        roll = rng.random()
        if roll < 0.20:
            return rng.choice(FLOAT_EDGES)
        if roll < 0.70:
            return rng.uniform(-1000.0, 1000.0)
        return rng.uniform(-1e150, 1e150)
    if type_name == "bool":
        return rng.choice([0, 1])
    if type_name == "cstr":
        roll = rng.random()
        if roll < 0.45:
            return rng.choice(CSTR_CORPUS)
        n = rng.randint(0, 64)
        return bytes(rng.choice(b"abcdefghijklmnopqrstuvwxyz0123456789 ") for _ in range(n))
    raise ValueError(f"unsupported type: {type_name}")


def load_library(path: str):
    if sys.platform.startswith("win"):
        return ctypes.WinDLL(path)
    return ctypes.CDLL(path)


def display(value, type_name):
    if type_name == "cstr" and isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, float):
        return repr(value)
    return value


def values_equal(a, b, ret_type) -> bool:
    if ret_type in ("f32", "f64"):
        fa, fb = float(a), float(b)
        if math.isnan(fa) and math.isnan(fb):
            return True
        if math.isinf(fa) or math.isinf(fb):
            return fa == fb
        tol = 1e-9 * max(1.0, abs(fa), abs(fb))
        return abs(fa - fb) <= tol
    return a == b


def run_diff(orig_path: str, clone_path: str, signatures: list[dict],
             cases: int = 2000, seed: int = 42) -> dict:
    orig = load_library(orig_path)
    clone = load_library(clone_path)
    rng = random.Random(seed)
    functions: dict[str, dict] = {}

    for spec in signatures:
        name = spec["name"]
        arg_types = spec.get("args", [])
        ret_type = spec.get("ret", "i32")
        entry = {"verdict": "PASS", "cases": cases, "passed": 0, "failed": 0,
                 "counterexamples": [], "args": arg_types, "ret": ret_type}
        try:
            fn_orig = getattr(orig, name)
            fn_clone = getattr(clone, name)
        except AttributeError as exc:
            entry["verdict"] = "ERROR"
            entry["error"] = f"missing export: {exc}"
            functions[name] = entry
            continue
        fn_orig.argtypes = [TYPE_MAP[t] for t in arg_types]
        fn_orig.restype = TYPE_MAP[ret_type]
        fn_clone.argtypes = [TYPE_MAP[t] for t in arg_types]
        fn_clone.restype = TYPE_MAP[ret_type]

        for _ in range(cases):
            raw_args = [gen_value(rng, t) for t in arg_types]
            call_args = [bytes(a) if t == "cstr" else a for a, t in zip(raw_args, arg_types)]
            try:
                out_orig = fn_orig(*call_args)
            except Exception as exc:  # ctypes errors, not segfaults (unknowable)
                out_orig = f"<exception: {exc}>"
            try:
                out_clone = fn_clone(*call_args)
            except Exception as exc:
                out_clone = f"<exception: {exc}>"
            if values_equal(out_orig, out_clone, ret_type):
                entry["passed"] += 1
            else:
                entry["failed"] += 1
                if len(entry["counterexamples"]) < 5:
                    entry["counterexamples"].append({
                        "input": [display(v, t) for v, t in zip(raw_args, arg_types)],
                        "orig": display(out_orig, ret_type),
                        "clone": display(out_clone, ret_type),
                    })
        if entry["failed"]:
            entry["verdict"] = "FAIL"
        functions[name] = entry

    all_pass = all(f["verdict"] == "PASS" for f in functions.values())
    return {
        "orig": str(orig_path),
        "clone": str(clone_path),
        "seed": seed,
        "cases_per_function": cases,
        "all_pass": all_pass,
        "functions": functions,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Differential equivalence fuzzer (original vs clone).")
    parser.add_argument("--orig", required=True, help="Original library (.dll/.so)")
    parser.add_argument("--clone", required=True, help="Resurrected candidate library")
    parser.add_argument("--signatures", required=True, help="Signatures JSON ({functions:[...]})")
    parser.add_argument("--cases", type=int, default=2000, help="Cases per function (default 2000)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=None, help="Certificate JSON output (default: stdout)")
    args = parser.parse_args(argv)

    sig_path = Path(args.signatures)
    if not sig_path.is_file():
        print(f"error: signatures file not found: {sig_path}", file=sys.stderr)
        return 2
    try:
        signatures = json.loads(sig_path.read_text(encoding="utf-8")).get("functions", [])
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"error: invalid signatures JSON: {exc}", file=sys.stderr)
        return 2
    for spec in signatures:
        for t in list(spec.get("args", [])) + [spec.get("ret", "i32")]:
            if t not in TYPE_MAP:
                print(f"error: unsupported type {t!r} in signatures", file=sys.stderr)
                return 2

    try:
        cert = run_diff(args.orig, args.clone, signatures, cases=args.cases, seed=args.seed)
    except OSError as exc:
        print(f"error: cannot load library: {exc}", file=sys.stderr)
        return 2

    text = json.dumps(cert, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"diff_fuzz: wrote {args.out}")
    for name, f in cert["functions"].items():
        print(f"  {name}: {f['verdict']} ({f['passed']}/{f['cases']} passed)")
    print(f"diff_fuzz: {'ALL PASS' if cert['all_pass'] else 'FAILURES PRESENT'}")
    return 0 if cert["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
