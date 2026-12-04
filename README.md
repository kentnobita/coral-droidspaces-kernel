# Pixel 4 XL (`coral`) — Droidspaces Kernel Builder (GitHub Actions)

Bộ cấu hình và GitHub Actions workflow để tự động biên dịch kernel mở **Linux 4.14 (`LineageOS/android_kernel_google_msm-4.14`, nhánh `lineage-24.0` cho Android 17)** có hỗ trợ đầy đủ **Droidspaces** + **KernelSU-Next (`legacy`, manual hooks)** + **Droidspaces 4.14 systemd backports** cho **Google Pixel 4 XL (`coral`)**.

## Sản phẩm đầu ra (2 file `.zip` trong GitHub Actions Artifacts)

1. **`AnyKernel3-coral-droidspaces.zip`** — Kernel `Image.lz4` + `dtb` (`sm8150.dtb` + `sm8150-v2.dtb`) đóng gói sẵn theo chuẩn boot header v2 cho `coral`/`flame` (A/B slot `boot`).
2. **`KSU-Modules-coral-droidspaces.zip`** — Module KernelSU-Next / Magisk chứa toàn bộ `.ko` tương thích đúng `vermagic` của kernel mới (`wlan.ko`, bộ audio `*_dlkm.ko`, `incrementalfs.ko`, `modules.dep`, `modules.load`) để **Wi-Fi và âm thanh hoạt động đầy đủ** mà không cần sửa phân vùng `/vendor` chỉ đọc.

---

## Bước 1 — Sao lưu `boot_b` hiện tại trước khi flash (BẮT BUỘC)

Nếu chẳng may kernel mới không boot được, bạn chỉ cần flash lại file backup này qua `fastboot`.

1. Mở **KernelSU Next Manager** trên Pixel 4 XL → mục **Superuser** → cấp quyền root cho **Shell (`com.android.shell`)** (hoặc dùng app **Kernel Flasher** / **Horizon Kernel Flasher** có sẵn tính năng Backup Boot).
2. Nếu dùng ADB trên PC sau khi cấp quyền root cho Shell:
   ```powershell
   adb shell "su -c 'dd if=/dev/block/by-name/boot_b of=/sdcard/boot_b_aegiscore.img'"
   adb pull /sdcard/boot_b_aegiscore.img .
   ```

---

## Bước 2 — Đẩy repo này lên GitHub và chạy build (~10–15 phút)

1. Tạo một repository mới trên GitHub (ví dụ `coral-droidspaces-kernel`, public hay private đều được).
2. Trong thư mục này, chạy:
   ```powershell
   git init -b main
   git add .
   git commit -m "Initial Pixel 4 XL Droidspaces kernel builder"
   git remote add origin https://github.com/<USERNAME>/coral-droidspaces-kernel.git
   git push -u origin main
   ```
3. Mở repo trên GitHub → tab **Actions** → chọn **Build Pixel 4 XL (coral) Droidspaces Kernel** → bấm **Run workflow** (giữ nguyên mặc định `lineage-24.0`, `enable_ksun: true`, `enable_backports: true`).
4. Chờ build xong, tải artifact `coral-droidspaces-kernel-<số>` về và giải nén lấy 2 file `.zip`.

---

## Bước 3 — Flash lên Pixel 4 XL

1. Chép cả 2 file `AnyKernel3-coral-droidspaces.zip` và `KSU-Modules-coral-droidspaces.zip` vào bộ nhớ máy:
   ```powershell
   adb push AnyKernel3-coral-droidspaces.zip /sdcard/Download/
   adb push KSU-Modules-coral-droidspaces.zip /sdcard/Download/
   ```
2. **Cài module trước (chưa khởi động lại)**:
   - Mở **KernelSU Next Manager** → tab **Modules** → **Install** → chọn `KSU-Modules-coral-droidspaces.zip` → cài xong **đừng reboot vội**.
3. **Flash kernel** (không cài file AnyKernel3 qua mục Modules của KernelSU):
   - Dùng **Kernel Flasher** / **Horizon Kernel Flasher** / **Franco Kernel Manager** (hoặc **TWRP** / **OrangeFox** / **LineageOS Recovery `adb sideload`**) flash `AnyKernel3-coral-droidspaces.zip` vào slot hiện tại (`_a` hoặc `_b`).
4. **Khởi động lại máy**.

---

## Bước 4 — Kiểm tra Droidspaces

1. Mở app **Droidspaces** → kiểm tra mục trạng thái chuyển sang hỗ trợ (Supported).
2. Hoặc chạy qua ADB (sau khi cấp root cho Shell trong KernelSU Next):
   ```powershell
   adb shell "uname -r"
   adb shell "su -c droidspaces check"
   ```

---

## Khôi phục nếu máy không boot (bootloop)

Giữ **Nguồn + Giảm âm lượng** để vào **Fastboot Mode**, cắm cáp vào PC rồi chạy:
```powershell
fastboot flash boot_b boot_b_aegiscore.img
fastboot reboot
```
