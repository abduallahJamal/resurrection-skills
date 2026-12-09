#!/usr/bin/env python3
"""pe_exports: minimal stdlib PE32/PE32+ parser (exports, imports, sections).

Reads a Windows .dll/.exe byte file and reports its machine type, internal
DLL name, export surface (name/ordinal/forwarder per export) and import
surface (per-DLL function/ordinal lists). No external dependencies.

Usage: python3 pe_exports.py <file.dll> [--out exports.json]
Exit codes: 0 = parsed, 2 = not a PE / unreadable.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path


class PEError(Exception):
    pass


def _u16(data: bytes, off: int) -> int:
    return struct.unpack_from("<H", data, off)[0]


def _u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


MACHINES = {
    0x014C: "x86",
    0x8664: "x64",
    0x01C0: "ARM",
    0x01C4: "ARMv7",
    0xAA64: "ARM64",
}


def parse_pe(data: bytes) -> dict:
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise PEError("not a PE file (missing MZ signature)")
    e_lfanew = _u32(data, 0x3C)
    if data[e_lfanew:e_lfanew + 4] != b"PE\x00\x00":
        raise PEError("PE signature not found at e_lfanew")
    coff = e_lfanew + 4
    machine, n_sections, _ts, _symtab, _nsyms, opt_size, _chars = struct.unpack_from(
        "<HHIIIHH", data, coff
    )
    opt = coff + 20
    magic = _u16(data, opt)
    if magic == 0x20B:
        is64 = True
    elif magic == 0x10B:
        is64 = False
    else:
        raise PEError(f"unknown optional-header magic 0x{magic:x}")
    dd_base = opt + (112 if is64 else 96)
    export_rva, export_size = _u32(data, dd_base), _u32(data, dd_base + 4)
    import_rva, import_size = _u32(data, dd_base + 8), _u32(data, dd_base + 12)

    sections = []
    sec_off = opt + opt_size
    for i in range(n_sections):
        base = sec_off + i * 40
        raw_name = data[base:base + 8].split(b"\x00")[0]
        name = raw_name.decode("ascii", errors="replace")
        vsize, vaddr, raw_size, raw_ptr = struct.unpack_from("<IIII", data, base + 8)
        sections.append(
            {"name": name, "vaddr": vaddr, "vsize": vsize, "raw_ptr": raw_ptr, "raw_size": raw_size}
        )

    def rva_to_off(rva: int) -> int:
        for s in sections:
            span = max(s["vsize"], s["raw_size"])
            if s["vaddr"] <= rva < s["vaddr"] + span:
                return s["raw_ptr"] + (rva - s["vaddr"])
        raise PEError(f"RVA 0x{rva:x} not mapped by any section")

    def read_cstr(off: int) -> str:
        end = data.find(b"\x00", off)
        if end == -1:
            raise PEError(f"unterminated string at offset 0x{off:x}")
        return data[off:end].decode("utf-8", errors="replace")

    result: dict = {
        "machine": MACHINES.get(machine, f"0x{machine:04x}"),
        "machine_code": hex(machine),
        "is64": is64,
        "dll_name": None,
        "exports": [],
        "imports": [],
        "sections": [s["name"] for s in sections],
    }

    if export_rva:
        eoff = rva_to_off(export_rva)
        (_chars_e, _ts_e, _maj, _min, name_rva, ordinal_base,
         n_funcs, n_names, addr_funcs, addr_names, addr_ords) = struct.unpack_from(
            "<IIHHIIIIIII", data, eoff
        )
        result["dll_name"] = read_cstr(rva_to_off(name_rva))
        funcs_off = rva_to_off(addr_funcs)
        names_off = rva_to_off(addr_names)
        ords_off = rva_to_off(addr_ords)
        name_by_index: dict[int, str] = {}
        for k in range(n_names):
            idx = _u16(data, ords_off + 2 * k)
            name_by_index[idx] = read_cstr(rva_to_off(_u32(data, names_off + 4 * k)))
        for idx in range(n_funcs):
            frva = _u32(data, funcs_off + 4 * idx)
            entry = {
                "name": name_by_index.get(idx),
                "ordinal": ordinal_base + idx,
                "rva": hex(frva),
                "forwarder": None,
            }
            if export_rva <= frva < export_rva + export_size:
                entry["forwarder"] = read_cstr(rva_to_off(frva))
            result["exports"].append(entry)

    if import_rva:
        doff = rva_to_off(import_rva)
        thunk_size = 8 if is64 else 4
        ordinal_flag = 1 << (63 if is64 else 31)
        i = 0
        while True:
            orig_first, _ts_i, _fwd, name_rva, first_thunk = struct.unpack_from(
                "<IIIII", data, doff + i * 20
            )
            if orig_first == 0 and first_thunk == 0 and name_rva == 0:
                break
            dll_name = read_cstr(rva_to_off(name_rva))
            thunk_rva = orig_first or first_thunk
            functions = []
            if thunk_rva:
                toff = rva_to_off(thunk_rva)
                t = 0
                while True:
                    if is64:
                        val = struct.unpack_from("<Q", data, toff + t * 8)[0]
                    else:
                        val = _u32(data, toff + t * 4)
                    if val == 0:
                        break
                    if val & ordinal_flag:
                        functions.append(f"#{val & 0xFFFF}")
                    else:
                        hint_name_off = rva_to_off(val & 0x7FFFFFFF)
                        functions.append(read_cstr(hint_name_off + 2))
                    t += 1
            result["imports"].append({"dll": dll_name, "functions": functions})
            i += 1

    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Parse PE exports/imports (stdlib only).")
    parser.add_argument("path", help="Path to .dll/.exe")
    parser.add_argument("--out", default=None, help="Write JSON here (default: stdout)")
    args = parser.parse_args(argv)

    path = Path(args.path)
    if not path.is_file():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 2
    try:
        info = parse_pe(path.read_bytes())
    except (PEError, struct.error, IndexError) as exc:
        print(f"error: cannot parse {path}: {exc}", file=sys.stderr)
        return 2

    text = json.dumps(info, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"pe: {path.name} arch={info['machine']} exports={len(info['exports'])} "
              f"imports={sum(len(i['functions']) for i in info['imports'])} -> {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
