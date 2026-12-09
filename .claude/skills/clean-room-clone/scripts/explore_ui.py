#!/usr/bin/env python3
"""explore_ui: black-box GUI explorer (clean-room behavioral recording).

Launches (or attaches to) a Windows GUI application and records its
observable interface ONLY through the operating system's window messages:
top-level windows, child controls (class/text/id), and transitions caused
by clicking buttons by their visible text. No binary reading, no hooks,
no injection — the same information any user's eyes receive.

Outputs exploration.json: screens (fingerprinted by control sets),
transitions (from --action--> to), skipped destructive clicks, errors.
Optional BMP screenshots per screen via PrintWindow (--screenshots DIR).

Destructive-looking buttons (حذف/مسح/delete/format...) are NOT clicked
unless --allow-destructive is passed. The launched process is terminated
at the end unless --keep-open (attach mode never kills).

Exit codes: 0 = explored, 2 = launch/input error, 3 = not Windows (SKIP).
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import struct
import subprocess
import sys
import time
from pathlib import Path

DESTRUCTIVE_WORDS = (
    "حذف", "مسح", "إفراغ", "تهيئة", "إيقاف", "إنهاء", "إزالة", "تنسيق القرص",
    "delete", "remove", "erase", "format", "shutdown", "clear all", "wipe",
)

BM_CLICK = 0x00F5
PW_RENDERFULLCONTENT = 2


# ---------------------------------------------------------------------------
# Pure helpers (platform-independent, unit-tested by scripts/validate.py)
# ---------------------------------------------------------------------------

def fingerprint_controls(controls: list[dict]) -> str:
    canon = sorted(
        (c.get("class", ""), c.get("text", ""), c.get("id", -1)) for c in controls
    )
    return hashlib.sha256(json.dumps(canon, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def is_destructive_text(text: str) -> bool:
    t = (text or "").strip().lower()
    return any(word in t for word in DESTRUCTIVE_WORDS)


def find_control(controls: list[dict], text: str) -> dict | None:
    for c in controls:
        if c.get("text", "").strip() == text.strip():
            return c
    for c in controls:
        if text.strip() in c.get("text", ""):
            return c
    return None


# ---------------------------------------------------------------------------
# Win32 layer (Windows only)
# ---------------------------------------------------------------------------

class Win32:
    def __init__(self):
        self.user32 = ctypes.windll.user32
        self.kernel32 = ctypes.windll.kernel32
        self.gdi32 = ctypes.windll.gdi32
        self.WNDENUMPROC = ctypes.WINFUNCTYPE(
            ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def window_text(self, hwnd) -> str:
        buf = ctypes.create_unicode_buffer(1024)
        self.user32.GetWindowTextW(hwnd, buf, 1024)
        return buf.value

    def window_class(self, hwnd) -> str:
        buf = ctypes.create_unicode_buffer(256)
        self.user32.GetClassNameW(hwnd, buf, 256)
        return buf.value

    def process_id_of(self, hwnd) -> int:
        pid = ctypes.c_ulong(0)
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def top_windows_for_pid(self, pid: int) -> list[int]:
        found: list[int] = []
        cb_type = self.WNDENUMPROC

        def cb(hwnd, _lparam):
            if self.process_id_of(hwnd) == pid and self.user32.IsWindowVisible(hwnd):
                found.append(hwnd)
            return True

        cb = cb_type(cb)
        self.user32.EnumWindows(cb, 0)
        return found

    def child_controls(self, hwnd) -> list[dict]:
        controls: list[dict] = []
        cb_type = self.WNDENUMPROC

        def cb(child, _lparam):
            controls.append({
                "class": self.window_class(child),
                "text": self.window_text(child),
                "id": self.user32.GetDlgCtrlID(child),
                "visible": bool(self.user32.IsWindowVisible(child)),
                "enabled": bool(self.user32.IsWindowEnabled(child)),
                "hwnd": int(child),
            })
            return True

        cb = cb_type(cb)
        self.user32.EnumChildWindows(hwnd, cb, 0)
        return controls

    def click(self, hwnd) -> None:
        self.user32.SendMessageW(hwnd, BM_CLICK, 0, 0)

    def find_pid_by_image_name(self, image_name: str) -> int | None:
        """First pid whose image name matches (fallback for packaged/single-instance apps)."""
        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
                ("th32ProcessID", ctypes.c_ulong), ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
                ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_wchar * 260),
            ]
        snap = self.kernel32.CreateToolhelp32Snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
        if snap == ctypes.c_void_p(-1).value:
            return None
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        found = None
        try:
            if self.kernel32.Process32FirstW(snap, ctypes.byref(entry)):
                while True:
                    if entry.szExeFile.lower() == image_name.lower():
                        found = int(entry.th32ProcessID)
                        break
                    if not self.kernel32.Process32NextW(snap, ctypes.byref(entry)):
                        break
        finally:
            self.kernel32.CloseHandle(snap)
        return found

    def capture_bmp(self, hwnd, path: Path) -> None:
        """Best-effort PrintWindow capture written as 24-bit BMP (stdlib)."""
        rect = ctypes.create_string_buffer(16)
        if not self.user32.GetWindowRect(hwnd, rect):
            raise OSError("GetWindowRect failed")
        left, top, right, bottom = struct.unpack("<iiii", rect.raw)
        width, height = right - left, bottom - top
        if width <= 0 or height <= 0:
            raise OSError("empty window rect")
        screen_dc = self.user32.GetDC(hwnd)
        mem_dc = self.gdi32.CreateCompatibleDC(screen_dc)
        bmp = self.gdi32.CreateCompatibleBitmap(screen_dc, width, height)
        self.gdi32.SelectObject(mem_dc, bmp)
        ok = self.user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT)
        if not ok:
            self.gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc, 0, 0, 0x00CC0020)
        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [
                ("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32),
            ]
        header = BITMAPINFOHEADER()
        header.biSize = ctypes.sizeof(header)
        header.biWidth = width
        header.biHeight = height
        header.biPlanes = 1
        header.biBitCount = 24
        row_stride = ((width * 3 + 3) // 4) * 4
        img_size = row_stride * height
        buffer = ctypes.create_string_buffer(img_size)
        self.gdi32.GetDIBits(mem_dc, bmp, 0, height, buffer, ctypes.byref(header), 0)
        self.gdi32.DeleteObject(bmp)
        self.gdi32.DeleteDC(mem_dc)
        self.user32.ReleaseDC(hwnd, screen_dc)

        file_header = struct.pack("<2sIHHI", b"BM", 54 + img_size, 0, 0, 54)
        info_header = struct.pack(
            "<IiiHHIIiiII", 40, width, -height, 1, 24, 0, img_size, 2835, 2835, 0, 0)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(file_header + info_header + buffer.raw)


def snapshot_process(w32: Win32, pid: int, screenshots_dir: Path | None,
                     screen_index: int) -> list[dict]:
    screens = []
    for hwnd in w32.top_windows_for_pid(pid):
        controls = w32.child_controls(hwnd)
        screen = {
            "title": w32.window_text(hwnd),
            "class": w32.window_class(hwnd),
            "controls": [{k: v for k, v in c.items() if k != "hwnd"} for c in controls],
            "hwnds": {str(c["hwnd"]): c for c in controls},
            "_top_hwnd": int(hwnd),
        }
        screen["fingerprint"] = fingerprint_controls(screen["controls"])
        if screenshots_dir is not None:
            shot = screenshots_dir / f"screen-{screen_index}-{screen['fingerprint'][:8]}.bmp"
            try:
                w32.capture_bmp(hwnd, shot)
                screen["screenshot"] = str(shot)
            except Exception as exc:  # best-effort per window
                screen["screenshot_error"] = str(exc)
        screens.append(screen)
    return screens


# ---------------------------------------------------------------------------
# Main exploration driver
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Black-box GUI explorer (clean-room recording).")
    parser.add_argument("--exe", default=None, help="Executable to launch (Windows .exe)")
    parser.add_argument("--args", default="", help="Command-line args string for --exe")
    parser.add_argument("--pid", type=int, default=None, help="Attach to a running process instead")
    parser.add_argument("--wait", type=float, default=3.0, help="Seconds to wait after launch (default 3)")
    parser.add_argument("--actions", default=None,
                        help='JSON list of button texts to click in order, e.g. \'["دخول","حفظ"]\'')
    parser.add_argument("--action-wait", type=float, default=0.8)
    parser.add_argument("--allow-destructive", action="store_true",
                        help="Click buttons whose text looks destructive (default: skip + record)")
    parser.add_argument("--screenshots", default=None, help="Directory for optional BMP screenshots")
    parser.add_argument("--keep-open", action="store_true", help="Do not terminate the launched process")
    parser.add_argument("--out", required=True, help="exploration.json output path")
    args = parser.parse_args(argv)

    if not sys.platform.startswith("win"):
        print("SKIP: GUI exploration requires Windows (Win32 window messages). "
              "The skeleton generator (generate_skeleton.py) works on any platform.",
              file=sys.stderr)
        return 3
    if not args.exe and not args.pid:
        print("error: pass --exe or --pid", file=sys.stderr)
        return 2

    actions: list[str] = []
    if args.actions:
        try:
            actions = json.loads(args.actions)
            if not isinstance(actions, list):
                raise ValueError("actions must be a JSON list")
        except (json.JSONDecodeError, ValueError) as exc:
            print(f"error: invalid --actions JSON: {exc}", file=sys.stderr)
            return 2

    w32 = Win32()
    proc = None
    pid: int
    launched = False
    if args.pid:
        pid = args.pid
    else:
        exe = Path(args.exe)
        if not exe.is_file() and shutil_which(exe.name) is None:
            print(f"error: executable not found: {args.exe}", file=sys.stderr)
            return 2
        cmd = [str(exe)] + (args.args.split() if args.args else [])
        try:
            proc = subprocess.Popen(cmd)
        except OSError as exc:
            print(f"error: cannot launch {args.exe}: {exc}", file=sys.stderr)
            return 2
        pid = proc.pid
        launched = True

    screenshots_dir = Path(args.screenshots) if args.screenshots else None
    known: dict[str, dict] = {}   # fingerprint -> screen record
    screens_out: list[dict] = []
    transitions: list[dict] = []
    skipped_destructive: list[str] = []
    errors: list[str] = []

    def register(snapshot_screens):
        ids = []
        for s in snapshot_screens:
            fp = s["fingerprint"]
            if fp not in known:
                sid = f"screen-{len(screens_out) + 1}"
                rec = {
                    "id": sid,
                    "title": s["title"],
                    "class": s["class"],
                    "fingerprint": fp,
                    "controls": s["controls"],
                }
                if s.get("screenshot"):
                    rec["screenshot"] = s["screenshot"]
                known[fp] = rec
                screens_out.append(rec)
            ids.append(known[fp]["id"])
        return ids

    target_pid = pid
    try:
        time.sleep(args.wait)
        current = snapshot_process(w32, target_pid, screenshots_dir, 0)
        if not current and launched and args.exe:
            # Packaged/single-instance apps (e.g. modern Notepad) host their real
            # window under a different pid than the launched stub. Fall back to
            # the image-name owner; that process is NOT ours to terminate.
            resolved = w32.find_pid_by_image_name(Path(args.exe).name)
            if resolved and resolved != target_pid:
                retry = snapshot_process(w32, resolved, screenshots_dir, 0)
                if retry:
                    target_pid = resolved
                    current = retry
        current_ids = register(current)
        primary = current_ids[0] if current_ids else None

        for text in actions:
            target_hwnd = find_hwnd_by_text(w32, target_pid, text)
            if target_hwnd is None:
                errors.append(f"action button not found: {text!r}")
                transitions.append({"from": primary, "action": {"click_text": text},
                                      "to": None, "result": "not_found"})
                continue
            if is_destructive_text(text) and not args.allow_destructive:
                skipped_destructive.append(text)
                transitions.append({"from": primary, "action": {"click_text": text},
                                      "to": primary, "result": "skipped_destructive"})
                continue
            hwnd_val = target_hwnd["hwnd"] if isinstance(target_hwnd, dict) else target_hwnd
            w32.click(hwnd_val)
            time.sleep(args.action_wait)
            after = snapshot_process(w32, target_pid, screenshots_dir, len(transitions) + 1)
            after_ids = register(after)
            new_primary = next((i for i in after_ids if i != primary), primary)
            if not new_primary:
                new_primary = primary
            transitions.append({"from": primary, "action": {"click_text": text},
                                  "to": new_primary, "result": "clicked"})
            primary = new_primary
    finally:
        if launched and proc is not None and not args.keep_open:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    exploration = {
        "app": {"exe": args.exe or "", "pid": target_pid, "launched": launched,
                "launched_pid": pid, "resolved_via_image_name": target_pid != pid},
        "screens": screens_out,
        "transitions": transitions,
        "skipped_destructive": skipped_destructive,
        "errors": errors,
        "method": "clean-room: Win32 window texts/classes + BM_CLICK only; no binary reading",
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(exploration, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"explore: screens={len(screens_out)} transitions={len(transitions)} "
          f"skipped_destructive={len(skipped_destructive)} errors={len(errors)} -> {out_path}")
    return 0


def shutil_which(name: str):
    import shutil
    return shutil.which(name)


def find_hwnd_by_text(w32: Win32, pid: int, text: str):
    for hwnd in w32.top_windows_for_pid(pid):
        for c in w32.child_controls(hwnd):
            if c.get("text", "").strip() == text.strip():
                return c
        hit = find_control(w32.child_controls(hwnd), text)
        if hit:
            return hit
    return None


if __name__ == "__main__":
    sys.exit(main())
