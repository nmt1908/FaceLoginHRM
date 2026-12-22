#!/usr/bin/env python3
# ==============================================================================
# Helper tự động tìm tọa độ và cài đặt chứng chỉ CA cho Chrome trên Android
# Hỗ trợ cả giao diện Tiếng Anh & Tiếng Việt (One UI / Android 12-16)
# ==============================================================================

from __future__ import annotations

import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


def run_adb(device_id: str | None, cmd_args: list[str], timeout: float = 20) -> subprocess.CompletedProcess:
    base = ['adb']
    if device_id:
        base += ['-s', device_id]
    cmd = base + cmd_args
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, '', 'adb timeout')


def dump_ui_xml(device_id: str | None) -> tuple[str, str]:
    """Dump UI hierarchy mới nhất (xóa file cũ trước, ưu tiên --compressed để tránh lỗi idle trên One UI)."""
    run_adb(device_id, ['shell', 'rm', '-f', '/sdcard/dyn_ui.xml'], timeout=8)

    # Thử --compressed trước (nhanh hơn, ít bị 'could not get idle state' khi có notification đang chạy)
    res = run_adb(
        device_id,
        ['shell', 'uiautomator', 'dump', '--compressed', '/sdcard/dyn_ui.xml'],
        timeout=15,
    )
    err = (res.stderr or res.stdout or '').strip()
    if res.returncode != 0 or 'UI hierchary dumped to' not in (res.stdout + res.stderr):
        # Fallback không dùng --compressed
        res2 = run_adb(
            device_id,
            ['shell', 'uiautomator', 'dump', '/sdcard/dyn_ui.xml'],
            timeout=15,
        )
        err = (res2.stderr or res2.stdout or err).strip()

    cat_res = run_adb(device_id, ['shell', 'cat', '/sdcard/dyn_ui.xml'], timeout=10)
    xml = cat_res.stdout or ''
    if '<hierarchy' not in xml:
        return '', err
    return xml[xml.find('<hierarchy'):], ''


def parse_bounds_center(bounds: str) -> tuple[int, int] | None:
    m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds or '')
    if not m:
        return None
    x1, y1, x2, y2 = map(int, m.groups())
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1 + x2) // 2, (y1 + y2) // 2


def find_center_in_xml(xml: str, text_pattern: str) -> tuple[int, int] | None:
    """Parse XML bằng ElementTree để khớp chính xác cả tiếng Việt Unicode, ^...$ và content-desc."""
    if not xml or '<hierarchy' not in xml:
        return None
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return None

    regex = re.compile(text_pattern, re.IGNORECASE | re.UNICODE)

    # Ưu tiên khớp text trước
    for node in root.iter('node'):
        t = (node.attrib.get('text') or '').strip()
        if t and regex.search(t):
            center = parse_bounds_center(node.attrib.get('bounds', ''))
            if center:
                return center

    # Nếu không thấy text thì tìm theo content-desc
    for node in root.iter('node'):
        cd = (node.attrib.get('content-desc') or '').strip()
        if cd and regex.search(cd):
            center = parse_bounds_center(node.attrib.get('bounds', ''))
            if center:
                return center

    return None


def wait_and_tap(
    device_id: str | None,
    text_pattern: str,
    step_name: str,
    timeout: float = 18.0,
    min_attempts: int = 4,
) -> bool:
    start = time.time()
    attempt = 0
    last_err = ''
    while attempt < min_attempts or (time.time() - start < timeout):
        attempt += 1
        xml, err = dump_ui_xml(device_id)
        if err and not xml:
            last_err = err
        center = find_center_in_xml(xml, text_pattern)
        if center:
            x, y = center
            print(f"  [+] {step_name}: Tìm thấy tại ({x}, {y}) -> Đang bấm...", flush=True)
            run_adb(device_id, ['shell', 'input', 'tap', str(x), str(y)], timeout=10)
            return True
        if attempt >= min_attempts and (time.time() - start >= timeout):
            break
        time.sleep(0.8)

    if last_err:
        print(f"  [!] Cảnh báo: Không tìm thấy '{text_pattern}' cho bước: {step_name} (uiautomator lỗi: {last_err})", flush=True)
    else:
        print(f"  [!] Cảnh báo: Không tìm thấy '{text_pattern}' cho bước: {step_name}", flush=True)
    return False


def main() -> None:
    device_id = sys.argv[1] if len(sys.argv) > 1 else None
    cert_name = sys.argv[2] if len(sys.argv) > 2 else 'gmo021_ca.crt'
    if not device_id or device_id == 'unknown':
        res = subprocess.run(['adb', 'get-serialno'], capture_output=True, text=True)
        device_id = res.stdout.strip()

    print(f"[*] Bắt đầu quy trình tự động cài đặt chứng chỉ CA trên: {device_id}", flush=True)

    # 0. Đánh thức màn hình và mở khóa (nếu đang khóa vuốt)
    run_adb(device_id, ['shell', 'input', 'keyevent', 'KEYCODE_WAKEUP'])
    run_adb(device_id, ['shell', 'wm', 'dismiss-keyguard'])

    # Kiểm tra file chứng chỉ có tồn tại trên /sdcard/Download chưa
    chk = run_adb(device_id, ['shell', f'ls /sdcard/Download/{cert_name}'])
    if chk.returncode != 0:
        print(f"  [!] LỖI: Không thấy file /sdcard/Download/{cert_name} trên máy bảng!")
        print(f"      Hãy kiểm tra thư mục certificate/{cert_name} trên máy tính rồi chạy lại.")
        sys.exit(1)

    # Quét lại MediaStore để Samsung My Files thấy ngay file vừa push
    run_adb(
        device_id,
        [
            'shell',
            'am', 'broadcast',
            '-a', 'android.intent.action.MEDIA_SCANNER_SCAN_FILE',
            '-d', f'file:///sdcard/Download/{cert_name}',
        ],
    )

    # 1. Khôi phục quyền trình quản lý file My Files để mở được file picker
    run_adb(device_id, ['shell', 'pm', 'default-state', '--user', '0', 'com.sec.android.app.myfiles'])
    run_adb(device_id, ['shell', 'pm', 'enable', 'com.sec.android.app.myfiles'])

    # 2. Reset ứng dụng Settings và mở màn hình cài đặt chứng chỉ
    run_adb(device_id, ['shell', 'am', 'force-stop', 'com.android.settings'])
    time.sleep(0.5)
    run_adb(
        device_id,
        ['shell', 'am', 'start', '-n', r'com.android.settings/.Settings\$InstallCertificateFromStorageActivity'],
    )
    time.sleep(2.0)

    # 3. Bấm 'CA certificate' / 'Chứng chỉ CA'
    if not wait_and_tap(device_id, r'CA certificate|Chứng chỉ CA', 'Chọn Chứng chỉ CA', timeout=18, min_attempts=4):
        print("  [*] Thử bấm tọa độ dự phòng (160, 173)...", flush=True)
        run_adb(device_id, ['shell', 'input', 'tap', '160', '173'])
    time.sleep(1.5)

    # 4. Bấm 'Install anyway' / 'Tiếp tục cài đặt' / 'Vẫn cài đặt'
    if not wait_and_tap(
        device_id,
        r'Install anyway|Tiếp tục cài đặt|Vẫn cài đặt|Cài đặt dù sao',
        'Xác nhận Tiếp tục cài đặt',
        timeout=15,
        min_attempts=4,
    ):
        print("  [*] Thử bấm tọa độ dự phòng (290, 1227)...", flush=True)
        run_adb(device_id, ['shell', 'input', 'tap', '290', '1227'])
    time.sleep(2.0)

    # 5. Trên file picker Samsung My Files:
    #    - Nếu file cert đã hiện ngay ở 'File gần đây' / 'Recent files' thì chọn luôn.
    #    - Nếu chưa thấy, bấm tab 'Bộ nhớ trong' / 'Internal storage' rồi mở 'Download'.
    cert_regex = re.escape(cert_name)
    xml, _ = dump_ui_xml(device_id)
    if not find_center_in_xml(xml, cert_regex):
        if not find_center_in_xml(xml, r'^(Download|Tải về)$'):
            wait_and_tap(device_id, r'Bộ nhớ trong|Internal storage', 'Mở tab Bộ nhớ trong', timeout=10, min_attempts=3)
            time.sleep(1.2)
        wait_and_tap(device_id, r'^(Download|Tải về)$|Download', 'Mở thư mục Download', timeout=12, min_attempts=3)
        time.sleep(1.2)

    # 6. Chọn file chứng chỉ
    if not wait_and_tap(device_id, cert_regex, f'Chọn file {cert_name}', timeout=15, min_attempts=4):
        print(f"  [!] Không chọn được file {cert_name}.")
        sys.exit(1)
    time.sleep(1.2)

    # 7. Bấm 'Done' / 'Hoàn tất' / 'OK'
    if not wait_and_tap(device_id, r'^(Done|Hoàn tất|OK)$|Hoàn tất', 'Bấm nút Hoàn tất (Done)', timeout=12, min_attempts=3):
        run_adb(device_id, ['shell', 'input', 'tap', '460', '1227'])
    time.sleep(2.0)

    # Dọn file XML tạm
    run_adb(device_id, ['shell', 'rm', '-f', '/sdcard/dyn_ui.xml'], timeout=8)
    print("[OK] Quy trình cài đặt chứng chỉ hoàn tất!", flush=True)


if __name__ == '__main__':
    main()
