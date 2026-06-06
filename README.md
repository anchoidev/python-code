# 🌐 Cloudflare Domain Management Tool

Công cụ Python hoàn chỉnh để quản lý domain trên Cloudflare với giao diện GUI đẹp.

## 📋 Yêu cầu

- Python 3.7 trở lên
- Tài khoản Cloudflare
- Cloudflare API Token hoặc Global API Key

## 🚀 Cài đặt

1. Cài đặt dependencies:
```bash
pip install -r requirements.txt
```

## 💻 Cách sử dụng

### GUI App (khuyến nghị):
```bash
# Cài dependencies
pip install -r requirements.txt

# Chạy GUI
python cf_app.py
```

**Các tab trong GUI:**
- **➕ Thêm domain**: Thêm domain mới vào Cloudflare, hiển thị NS để cập nhật tại registrar
- **🔗 Trỏ DNS về VPS**: Tạo A record @ và CNAME www về IP VPS (proxy luôn bật)
- **🔄 Redirect 301**: Tạo redirect 301 sử dụng Page Rules về domain đích
- **📋 Xem DNS Records & NS**: Xem DNS records và Name Servers của domain

### CLI Tools (cũ):
```bash
python add_cf.py
```

## 🖥️ GUI (giao diện đẹp)

Chạy app giao diện:

```bash
pip install -r requirements.txt
python cf_app.py
```

Build GUI ra file `.exe` (không hiện console):

```bash
build_gui_exe.bat
```

File EXE tạo tại `dist/CloudflareApp.exe`.

### Tạo file EXE để chạy trên mọi PC:

#### Cách 1: Sử dụng script tự động (Windows)
```bash
build_exe.bat
```

#### Cách 2: Thủ công
```bash
# Cài đặt PyInstaller
pip install pyinstaller

# Build EXE
pyinstaller --onefile --console --name "CloudflareDomainTool" add_cf.py
```

File EXE sẽ được tạo trong thư mục `dist/`

## 🔒 Bảo mật (rất quan trọng)

- Nếu bạn **hardcode API Token** trong code rồi build `.exe`, thì **ai có file exe cũng có thể lấy token**.
- Khuyến nghị: set token qua biến môi trường trước khi chạy GUI:
  - `CF_API_TOKEN`
  - `CF_EMAIL` (không bắt buộc)

## 🔑 Lấy Cloudflare API Token

1. Đăng nhập vào [Cloudflare Dashboard](https://dash.cloudflare.com/)
2. Vào **Profile** → **API Tokens**
3. Click **Create Token**
4. Chọn template **Edit zone DNS** hoặc tạo custom token với quyền:
   - Zone: Read, Edit
   - Zone Settings: Read, Edit
5. Copy token và sử dụng trong chương trình

**Hoặc sử dụng Global API Key:**
- Vào **Profile** → **API Tokens** → **Global API Key**

## 📝 Tính năng

### GUI App (giao diện đồ họa)
- ✅ Thêm domain mới vào Cloudflare
- ✅ Trỏ DNS A record về VPS (với proxy bật)
- ✅ Tạo Redirect 301 sử dụng Page Rules
- ✅ Xem DNS Records của domain
- ✅ Xem Name Servers của domain
- ✅ Kiểm tra kết nối API
- ✅ Giao diện hiện đại với ttkbootstrap

### CLI Tools
- ✅ Thêm domain mới vào Cloudflare
- ✅ Kiểm tra kết nối API
- ✅ Hiển thị danh sách domains hiện có
- ✅ Hiển thị Name Servers cần cập nhật

## ⚠️ Lưu ý

- Sau khi thêm domain, bạn cần cập nhật Name Servers tại nhà cung cấp domain (registrar)
- Domain phải đã được mua và sẵn sàng để thêm vào Cloudflare
- API Token an toàn hơn Global API Key (khuyến nghị sử dụng Token)

## 🛠️ Troubleshooting

### Lỗi kết nối API:
- Kiểm tra internet connection
- Xác nhận API Token/Key đúng
- Kiểm tra quyền của API Token

### Lỗi khi build EXE:
- Đảm bảo đã cài đặt Python và pip
- Chạy với quyền Administrator nếu cần
- Kiểm tra PyInstaller đã được cài đặt đúng

## 📄 License

MIT License - Tự do sử dụng và chỉnh sửa

