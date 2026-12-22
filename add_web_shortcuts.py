#!/usr/bin/env python3
# ==============================================================================
# Script cài đặt 10 Web Shortcut (lối tắt web mở bằng Chrome) thẳng vào
# Màn hình ứng dụng (App Drawer) của máy tính bảng Android (Samsung One UI).
# - Cài 1 phát mất < 1 giây, không hiện popup xác nhận, không mất khi reset Launcher.
# - Cách dùng:
#     python3 add_web_shortcuts.py              # Cài 10 web shortcut vào App Drawer
#     python3 add_web_shortcuts.py <DEVICE_ID>  # Chỉ định serial ADB
#     python3 add_web_shortcuts.py --uninstall  # Gỡ toàn bộ 10 web shortcut
# ==============================================================================

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PACKAGE_NAME = "com.vg.webshortcuts"

WEB_SHORTCUTS: list[tuple[str, str]] = [
    ("PLM", "http://vg-plm.sportsgear.com/"),
    ("BPM", "http://10.1.1.35/UOF/"),
    ("RFID生產看板", "http://10.1.16.89/exp/di-rfid-chart/"),
    ("生產儀表板", "https://gmo021.cansportsvg.com/exp/manufacture-dashboard/#/?tab=DI"),
    ("EMS設備管理系統", "http://10.1.16.89/ems/scheduled-maintenance/"),
    ("Synology Drive", "https://10.1.16.107:5001/?launchApp=SYNO.SDS.Drive.Application#file_id=977552718172303359"),
    ("DI 射出IOT", "http://10.1.16.89/iot/f1/#/"),
    ("VG Portal自製系統管控中心", "http://10.1.16.89/dashboard.html"),
    ("量產上線追蹤系統", "http://gmo021.cansportsvg.com:7310/"),
    ("安東系統", "http://10.13.34.166:4101/"),
]


def run_adb(device_id: str | None, args: list[str], timeout: float = 30) -> subprocess.CompletedProcess:
    cmd = ["adb"]
    if device_id:
        cmd += ["-s", device_id]
    cmd += args
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def get_device_id(requested: str | None) -> str:
    if requested:
        return requested
    res = run_adb(None, ["devices"])
    for line in res.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            return parts[0]
    print("[!] LỖI: Không tìm thấy thiết bị Android nào đang kết nối qua ADB.")
    sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cài đặt 10 Web Shortcut vào App Drawer (Màn hình ứng dụng).")
    parser.add_argument("device_id", nargs="?", default=None, help="Serial ADB (tùy chọn)")
    parser.add_argument("--uninstall", action="store_true", help="Gỡ bỏ toàn bộ 10 web shortcut khỏi máy")
    args = parser.parse_args()

    device_id = get_device_id(args.device_id)

    if args.uninstall:
        print(f"[*] Đang gỡ {PACKAGE_NAME} khỏi thiết bị {device_id}...")
        r = run_adb(device_id, ["uninstall", PACKAGE_NAME])
        if r.returncode == 0:
            print("[OK] Đã gỡ toàn bộ 10 web shortcut khỏi App Drawer!")
        else:
            print(f"[!] Kết quả: {(r.stdout or r.stderr).strip()}")
        return

    script_dir = Path(__file__).resolve().parent
    apk_path = script_dir / "vg_web_shortcuts.apk"
    if not apk_path.is_file():
        print(f"[!] LỖI: Không tìm thấy file APK: {apk_path}")
        sys.exit(1)

    print("==================================================================")
    print(f"  🌐 CÀI ĐẶT {len(WEB_SHORTCUTS)} WEB SHORTCUT VÀO APP DRAWER")
    print(f"  Thiết bị: {device_id}")
    print("==================================================================")

    # Cài APK (nếu trước đó từng cài bản khác chữ ký thì tự gỡ cài lại)
    inst = run_adb(device_id, ["install", "-r", "-d", str(apk_path)])
    if inst.returncode != 0 and "UPDATE_INCOMPATIBLE" in (inst.stdout + inst.stderr):
        run_adb(device_id, ["uninstall", PACKAGE_NAME])
        inst = run_adb(device_id, ["install", "-r", "-d", str(apk_path)])

    if inst.returncode != 0:
        print(f"[!] LỖI cài đặt: {(inst.stderr or inst.stdout).strip()}")
        sys.exit(1)

    # Đảm bảo Chrome và gói web shortcuts luôn ở trạng thái BẬT
    run_adb(device_id, ["shell", "pm", "default-state", "--user", "0", PACKAGE_NAME])
    run_adb(device_id, ["shell", "pm", "enable", PACKAGE_NAME])
    run_adb(device_id, ["shell", "pm", "default-state", "--user", "0", "com.android.chrome"])
    run_adb(device_id, ["shell", "pm", "enable", "com.android.chrome"])

    print("[OK] Đã cài xong 10 Web Shortcut vào App Drawer (Màn hình ứng dụng):\n")
    for idx, (label, url) in enumerate(WEB_SHORTCUTS, 1):
        print(f"  {idx:02d}. {label:<26} -> {url}")
    print("\n==================================================================")
    print("  ✅ Hoàn tất! Vuốt lên mở App Drawer để thấy đủ 10 icon web.")
    print("==================================================================")


if __name__ == "__main__":
    main()
