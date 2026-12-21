#!/usr/bin/env python3
# ==============================================================================
# Helper tự động tìm tọa độ và cài đặt chứng chỉ CA cho Chrome trên Android
# Hỗ trợ cả giao diện Tiếng Anh & Tiếng Việt (One UI / Android 12-16)
# ==============================================================================

import re
import subprocess
import sys
import time


def run_adb(device_id, cmd_args):
    base = ['adb']
    if device_id:
        base += ['-s', device_id]
    cmd = base + cmd_args
    return subprocess.run(cmd, capture_output=True, text=True)


def dump_ui_xml(device_id):
    run_adb(device_id, ['shell', 'uiautomator', 'dump', '/sdcard/dyn_ui.xml'])
    res = run_adb(device_id, ['shell', 'cat', '/sdcard/dyn_ui.xml'])
    return res.stdout


def find_center_in_xml(xml, text_pattern):
    # Tìm theo text (không phân biệt hoa thường)
    m = re.search(
        r'text="[^"]*(?:' + text_pattern + r')[^"]*"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',
        xml,
        re.IGNORECASE,
    )
    if not m:
        # Tìm theo content-desc
        m = re.search(
            r'content-desc="[^"]*(?:' + text_pattern + r')[^"]*"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',
            xml,
            re.IGNORECASE,
        )
    if m:
        x1, y1, x2, y2 = map(int, m.groups())
        return (x1 + x2) // 2, (y1 + y2) // 2
    return None


def wait_and_tap(device_id, text_pattern, step_name, timeout=6):
    start = time.time()
    while time.time() - start < timeout:
        xml = dump_ui_xml(device_id)
        center = find_center_in_xml(xml, text_pattern)
        if center:
            x, y = center
            print(f"  [+] {step_name}: Tìm thấy tại ({x}, {y}) -> Đang bấm...")
            run_adb(device_id, ['shell', f'input tap {x} {y}'])
            return True
        time.sleep(0.7)
    print(f"  [!] Cảnh báo: Không tìm thấy '{text_pattern}' cho bước: {step_name}")
    return False


def main():
    device_id = sys.argv[1] if len(sys.argv) > 1 else None
    cert_name = sys.argv[2] if len(sys.argv) > 2 else 'gmo021_ca.crt'
    if not device_id or device_id == "unknown":
        res = subprocess.run(['adb', 'get-serialno'], capture_output=True, text=True)
        device_id = res.stdout.strip()

    print(f"[*] Bắt đầu quy trình tự động cài đặt chứng chỉ CA trên: {device_id}")

    # 0. Kiểm tra file chứng chỉ có tồn tại trên /sdcard/Download chưa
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
    run_adb(device_id, ['shell', 'pm default-state --user 0 com.sec.android.app.myfiles'])
    run_adb(device_id, ['shell', 'pm enable com.sec.android.app.myfiles'])

    # 2. Reset ứng dụng Settings và mở màn hình cài đặt chứng chỉ
    run_adb(device_id, ['shell', 'am force-stop com.android.settings'])
    run_adb(device_id, ['shell', 'am start -n com.android.settings/.Settings\\$InstallCertificateFromStorageActivity'])
    time.sleep(1.5)

    # 3. Bấm 'CA certificate' / 'Chứng chỉ CA'
    if not wait_and_tap(device_id, r'CA certificate|Chứng chỉ CA', 'Chọn Chứng chỉ CA'):
        run_adb(device_id, ['shell', 'input tap 160 173'])
    time.sleep(1.2)

    # 4. Bấm 'Install anyway' / 'Tiếp tục cài đặt' / 'Vẫn cài đặt'
    if not wait_and_tap(device_id, r'Install anyway|Tiếp tục cài đặt|Vẫn cài đặt', 'Xác nhận Tiếp tục cài đặt'):
        run_adb(device_id, ['shell', 'input tap 290 1227'])
    time.sleep(1.8)

    # 5. Trên file picker Samsung My Files:
    #    - Nếu file cert đã hiện ngay ở 'File gần đây' / 'Recent files' thì chọn luôn.
    #    - Nếu chưa thấy, bấm tab 'Bộ nhớ trong' / 'Internal storage' rồi mở 'Download'.
    cert_regex = re.escape(cert_name)
    xml = dump_ui_xml(device_id)
    if not find_center_in_xml(xml, cert_regex):
        if not find_center_in_xml(xml, r'^Download$|^Tải về$'):
            wait_and_tap(device_id, r'Bộ nhớ trong|Internal storage', 'Mở tab Bộ nhớ trong', timeout=4)
            time.sleep(1.2)
        wait_and_tap(device_id, r'Download|Tải về', 'Mở thư mục Download', timeout=5)
        time.sleep(1.2)

    # 6. Chọn file chứng chỉ
    if not wait_and_tap(device_id, cert_regex, f'Chọn file {cert_name}', timeout=6):
        print(f"  [!] Không chọn được file {cert_name}.")
        sys.exit(1)
    time.sleep(1.0)

    # 7. Bấm 'Done' / 'Hoàn tất'
    if not wait_and_tap(device_id, r'Done|Hoàn tất', 'Bấm nút Hoàn tất (Done)', timeout=5):
        run_adb(device_id, ['shell', 'input tap 460 1227'])
    time.sleep(2.0)

    print("[OK] Quy trình cài đặt chứng chỉ hoàn tất!")


if __name__ == '__main__':
    main()
