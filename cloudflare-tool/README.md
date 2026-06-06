# Cloudflare Tool - WordPress Plugin

Plugin WordPress để quản lý Domain, DNS, và Redirect Cloudflare trực tiếp từ WordPress Admin.

## Cài đặt

1. **Upload plugin:**
   - Upload thư mục `cloudflare-tool` vào `/wp-content/plugins/`
   - Hoặc zip lại và upload qua WordPress Admin → Plugins → Add New → Upload Plugin

2. **Kích hoạt plugin:**
   - Vào WordPress Admin → Plugins
   - Tìm "Cloudflare Tool" và nhấn "Activate"

3. **Cấu hình:**
   - Vào **Cloudflare Tool** trong menu WordPress Admin
   - Nhập Email và API Token cho 2 tài khoản Cloudflare
   - Nhấn "Lưu cấu hình"

## Tính năng

✅ **Thêm domain** vào Cloudflare (chọn tài khoản 1 hoặc 2)
✅ **Trỏ DNS** về VPS (tự động tìm trong cả 2 tài khoản)
✅ **Tạo Redirect 301** (Page Rules)
✅ **Xóa Redirect Rules**
✅ **Xem DNS Records**
✅ **Xem Name Servers**
✅ **Kiểm tra kết nối** API Token

## Cấu trúc file

```
cloudflare-tool/
├── cloudflare-tool.php    # Main plugin file
├── assets/
│   ├── style.css          # CSS styles
│   └── script.js          # JavaScript logic
└── README.md              # Hướng dẫn
```

## Yêu cầu

- WordPress 5.0+
- PHP 7.4+
- API Token Cloudflare với quyền:
  - `Zone:Read`
  - `DNS:Read`
  - `Zone:Edit`
  - `DNS:Edit`

## Sử dụng

1. **Thêm domain:**
   - Chọn tab "➕ Thêm domain"
   - Chọn tài khoản (1 hoặc 2)
   - Nhập danh sách domain
   - Nhấn "Thêm domain"

2. **Trỏ DNS về VPS:**
   - Chọn tab "🔗 Trỏ DNS"
   - Nhập IP VPS
   - Nhập danh sách domain
   - Nhấn "Trỏ DNS"

3. **Redirect 301:**
   - Chọn tab "🔄 Redirect 301"
   - Nhập Target URL
   - Nhập danh sách domain
   - Nhấn "Tạo Redirect 301" hoặc "Xóa Redirect"

4. **Xem DNS/NS:**
   - Chọn tab "📋 Xem DNS"
   - Nhập danh sách domain
   - Nhấn "Xem DNS Records" hoặc "Xem NS"

## Lưu ý

- API Token được lưu trong WordPress database (encrypted)
- Tất cả chức năng tự động tìm domain trong cả 2 tài khoản
- Proxy luôn bật khi trỏ DNS
- Page Rules được dùng cho Redirect (không cần Rules:Edit permission)

## Troubleshooting

**Lỗi "Token không hợp lệ":**
- Kiểm tra lại API Token trong Cloudflare Dashboard
- Đảm bảo token có đủ quyền

**Domain không tìm thấy:**
- Kiểm tra domain đã được thêm vào Cloudflare chưa
- Kiểm tra token có quyền truy cập zone đó không

**Lỗi AJAX:**
- Kiểm tra WordPress nonce
- Kiểm tra JavaScript console trong browser
