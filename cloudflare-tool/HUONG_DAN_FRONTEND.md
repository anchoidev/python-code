# Hướng dẫn đưa Cloudflare Tool ra trang chủ WordPress

## Cách 1: Dùng Shortcode (Đơn giản nhất) ⭐

### Bước 1: Thêm shortcode vào trang/post

1. Vào **Pages** → **Add New** (hoặc edit page hiện có)
2. Thêm shortcode vào nội dung:
```
[cloudflare_tool]
```

3. Publish page

### Bước 2: Truy cập

- Truy cập URL của page đó (ví dụ: `yoursite.com/cloudflare-tool`)
- Tool sẽ hiển thị đầy đủ chức năng

## Cách 2: Thêm vào trang chủ (Homepage)

### Option A: Dùng Page Template

1. Vào **Pages** → **Add New**
2. Đặt title: "Home" hoặc tên bạn muốn
3. Thêm shortcode: `[cloudflare_tool]`
4. Vào **Settings** → **Reading**
5. Chọn "A static page" → Homepage: chọn page vừa tạo
6. Save

### Option B: Thêm vào theme template

1. Vào **Appearance** → **Theme Editor**
2. Chọn file `front-page.php` hoặc `index.php`
3. Thêm code:
```php
<?php echo do_shortcode('[cloudflare_tool]'); ?>
```

## Cách 3: Tạo Page riêng

1. Tạo page mới: **Pages** → **Add New**
2. Title: "Cloudflare Tool"
3. Slug: `cloudflare-tool`
4. Thêm shortcode: `[cloudflare_tool]`
5. Publish
6. Truy cập: `yoursite.com/cloudflare-tool`

## Shortcode Options

### Yêu cầu đăng nhập:
```
[cloudflare_tool require_login="true"]
```
Chỉ user đã đăng nhập mới thấy tool.

### Không yêu cầu đăng nhập (mặc định):
```
[cloudflare_tool]
```
Ai cũng có thể truy cập.

## Lưu ý bảo mật

⚠️ **Quan trọng:** Nếu để public (không require_login), API Token sẽ được expose trong JavaScript.

**Khuyến nghị:**
- Dùng `require_login="true"` để chỉ admin/user có quyền mới truy cập
- Hoặc tạo user role riêng và kiểm tra capability

## Customize giao diện

Bạn có thể thêm CSS vào **Appearance** → **Customize** → **Additional CSS**:

```css
.cf-tool-frontend-wrapper {
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}

.cf-tool-frontend-wrapper .wrap {
    background: #f9f9f9;
    padding: 30px;
    border-radius: 10px;
}
```

## Troubleshooting

**Shortcode không hiển thị:**
- Kiểm tra plugin đã được kích hoạt chưa
- Kiểm tra có conflict với theme khác không
- Thử deactivate các plugin khác để test

**AJAX không hoạt động:**
- Kiểm tra JavaScript console trong browser
- Đảm bảo jQuery đã được load
- Kiểm tra nonce trong Network tab
