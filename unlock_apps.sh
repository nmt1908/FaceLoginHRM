#!/usr/bin/env bash
# ==============================================================================
# Script mở lại toàn bộ ứng dụng trên máy tính bảng về trạng thái bình thường 100%
# ==============================================================================

# Tự động lấy Device ID hoặc dùng ID mặc định
DEVICE_ID=$(adb get-serialno 2>/dev/null || true)
if [ -z "$DEVICE_ID" ] || [ "$DEVICE_ID" = "unknown" ]; then
    DEVICE_ID=$(adb devices | grep -w "device" | head -n 1 | awk '{print $1}')
fi

# Kiểm tra adb
if ! command -v adb &> /dev/null; then
    echo "[!] Không tìm thấy lệnh adb. Vui lòng cài đặt Android Platform Tools."
    exit 1
fi

# Kiểm tra thiết bị kết nối
CONNECTED=$(adb devices | grep -w "$DEVICE_ID" | grep -w "device")
if [ -z "$CONNECTED" ]; then
    echo "[!] Thiết bị $DEVICE_ID chưa kết nối hoặc chưa bật USB Debugging."
    echo "[*] Danh sách thiết bị hiện có:"
    adb devices
    exit 1
fi

echo "[*] Thiết bị đang kết nối: $DEVICE_ID"
echo "[*] Đang mở lại toàn bộ ứng dụng..."

PACKAGES=(
  "com.android.vending"
  "com.google.android.apps.docs"
  "com.google.android.apps.maps"
  "com.google.android.apps.messaging"
  "com.google.android.apps.tachyon"
  "com.google.android.apps.youtube.music"
  "com.google.android.gm"
  "com.google.android.googlequicksearchbox"
  "com.google.android.videos"
  "com.google.android.youtube"
  "com.microsoft.office.officehubrow"
  "com.microsoft.office.outlook"
  "com.microsoft.skydrive"
  "com.netflix.mediaclient"
  "com.samsung.android.app.contacts"
  "com.samsung.android.app.find"
  "com.samsung.android.app.notes"
  "com.samsung.android.app.spage"
  "com.samsung.android.calendar"
  "com.samsung.android.dialer"
  "com.samsung.android.galaxycontinuity"
  "com.samsung.android.game.gamehome"
  "com.samsung.android.voc"
  "com.samsung.ecomm.global.gbr"
  "com.samsung.sree"
  "com.sec.android.app.camera"
  "com.sec.android.app.clockpackage"
  "com.sec.android.app.kidshome"
  "com.sec.android.app.myfiles"
  "com.sec.android.app.popupcalculator"
  "com.sec.android.app.samsungapps"
  "com.sec.android.app.sbrowser"
  "com.sec.android.app.shealth"
  "com.sec.android.app.voicenote"
  "com.sec.android.gallery3d"
  "com.spotify.music"
)

COUNT=0
TOTAL=${#PACKAGES[@]}

for pkg in "${PACKAGES[@]}"; do
    adb -s "$DEVICE_ID" shell "pm default-state --user 0 $pkg" >/dev/null 2>&1 || true
    adb -s "$DEVICE_ID" shell "pm enable $pkg" >/dev/null 2>&1 || true
    COUNT=$((COUNT + 1))
    echo -ne "  -> Đã xử lý: $COUNT/$TOTAL\r"
done

echo -e "\n[OK] Đã mở khóa toàn bộ $TOTAL ứng dụng!"
echo "[*] Máy tính bảng đã trở lại trạng thái đầy đủ ứng dụng ban đầu."
