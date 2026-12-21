#!/usr/bin/env bash
# ==============================================================================
# Script khóa toàn bộ ứng dụng trên máy tính bảng, chỉ giữ lại New HRM Login & Chrome
# ==============================================================================

# Tự động lấy Device ID hoặc dùng ID mặc định
DEVICE_ID=$(adb get-serialno 2>/dev/null)
if [ -z "$DEVICE_ID" ] || [ "$DEVICE_ID" = "unknown" ]; then
    DEVICE_ID="R8YL70H643Z"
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
echo "[*] Đang khóa các ứng dụng thừa, chỉ giữ lại New HRM Login và Chrome..."

# Đảm bảo New HRM Login và Chrome luôn được BẬT
adb -s "$DEVICE_ID" shell "pm enable com.example.facelogin2.newhrm" >/dev/null 2>&1
adb -s "$DEVICE_ID" shell "pm enable com.example.facelogin2" >/dev/null 2>&1
adb -s "$DEVICE_ID" shell "pm enable com.android.chrome" >/dev/null 2>&1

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
    adb -s "$DEVICE_ID" shell "pm disable-user --user 0 $pkg" >/dev/null 2>&1
    COUNT=$((COUNT + 1))
    echo -ne "  -> Đã xử lý: $COUNT/$TOTAL\r"
done

echo -e "\n[OK] Đã khóa thành công toàn bộ $TOTAL ứng dụng!"
echo "[*] Trên màn hình chính chỉ còn lại:"
echo "    1. New HRM Login (com.example.facelogin2.newhrm)"
echo "    2. Google Chrome (com.android.chrome)"
