import tkinter as tk
from tkinter import messagebox
from CloudflareAPI import CloudflareAPI
import socket
import ssl
from datetime import datetime

# Khởi tạo CloudflareAPI client
DEFAULT_API_TOKEN = "h4jQy_p7Bo2YpzJk2ycF2SdNSPMGlo7lnVkh8VIj"
cf = CloudflareAPI(DEFAULT_API_TOKEN)

# Hàm kiểm tra kết nối Cloudflare
def test_connection():
    if cf.test_connection():
        messagebox.showinfo("Kết nối thành công", "Kết nối với Cloudflare thành công!")
    else:
        messagebox.showerror("Kết nối thất bại", "Không thể kết nối với Cloudflare. Kiểm tra lại API Token!")

# Hàm thêm domain vào Cloudflare
def add_domain():
    domain = domain_entry.get()
    if domain:
        result = cf.add_domain(domain)
        if result["success"]:
            messagebox.showinfo("Thành công", f"Domain {domain} đã được thêm thành công!")
        else:
            messagebox.showerror("Lỗi", result["message"])
    else:
        messagebox.showerror("Lỗi", "Vui lòng nhập tên domain!")

# Hàm thiết lập DNS cho domain
def setup_dns():
    domain = domain_entry.get()
    vps_ip = vps_ip_entry.get()
    if domain and vps_ip:
        result = cf.setup_dns_for_domain(domain, vps_ip, proxied=True)
        if result["success"]:
            messagebox.showinfo("Thành công", f"DNS cho domain {domain} đã được thiết lập thành công!")
        else:
            messagebox.showerror("Lỗi", result["message"])
    else:
        messagebox.showerror("Lỗi", "Vui lòng nhập tên domain và IP VPS!")


def get_ssl_info():
    domain = domain_entry.get().strip()
    if not domain:
        messagebox.showerror("Lỗi", "Vui lòng nhập tên domain!")
        return

    ssl_result_text.delete("1.0", tk.END)

    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as secure_sock:
                cert = secure_sock.getpeercert()

        subject = dict(x[0] for x in cert.get("subject", []))
        issuer = dict(x[0] for x in cert.get("issuer", []))
        not_before_str = cert.get("notBefore", "")
        not_after_str = cert.get("notAfter", "")

        not_before = (
            datetime.strptime(not_before_str, "%b %d %H:%M:%S %Y %Z")
            if not_before_str
            else None
        )
        not_after = (
            datetime.strptime(not_after_str, "%b %d %H:%M:%S %Y %Z")
            if not_after_str
            else None
        )

        ssl_info = (
            f"Domain: {domain}\n"
            f"Common Name (CN): {subject.get('commonName', 'N/A')}\n"
            f"Issuer: {issuer.get('commonName', 'N/A')}\n"
            f"Valid From: {not_before.strftime('%Y-%m-%d %H:%M:%S') if not_before else 'N/A'}\n"
            f"Valid To: {not_after.strftime('%Y-%m-%d %H:%M:%S') if not_after else 'N/A'}\n"
        )

        ssl_result_text.insert(tk.END, ssl_info)
        messagebox.showinfo("Thành công", "Đã lấy thông tin SSL thành công!")
    except Exception as err:
        messagebox.showerror("Lỗi SSL", f"Không thể lấy SSL cho domain {domain}\nChi tiết: {err}")


def copy_ssl_info():
    ssl_text = ssl_result_text.get("1.0", tk.END).strip()
    if not ssl_text:
        messagebox.showwarning("Chưa có dữ liệu", "Chưa có thông tin SSL để copy.")
        return

    root.clipboard_clear()
    root.clipboard_append(ssl_text)
    root.update()
    messagebox.showinfo("Copy thành công", "Thông tin SSL đã được copy vào clipboard.")

# Giao diện chính
root = tk.Tk()
root.title("Cloudflare Domain Management Tool")
root.geometry("650x600")  # Kích thước cửa sổ

# Tiêu đề ứng dụng
title_label = tk.Label(root, text="Cloudflare Domain Management", font=("Arial", 18))
title_label.pack(pady=10)

# Nhập domain
domain_label = tk.Label(root, text="Nhập domain:")
domain_label.pack(pady=5)
domain_entry = tk.Entry(root, width=40)
domain_entry.pack(pady=5)

# Nhập IP VPS
vps_ip_label = tk.Label(root, text="Nhập IP VPS:")
vps_ip_label.pack(pady=5)
vps_ip_entry = tk.Entry(root, width=40)
vps_ip_entry.pack(pady=5)

# Nút kiểm tra kết nối
test_button = tk.Button(root, text="Kiểm tra kết nối", command=test_connection, width=20)
test_button.pack(pady=10)

# Nút thêm domain
add_domain_button = tk.Button(root, text="Thêm Domain", command=add_domain, width=20)
add_domain_button.pack(pady=10)

# Nút thiết lập DNS
setup_dns_button = tk.Button(root, text="Thiết lập DNS", command=setup_dns, width=20)
setup_dns_button.pack(pady=10)

# Nút lấy SSL
ssl_button = tk.Button(root, text="Lấy SSL Domain", command=get_ssl_info, width=20)
ssl_button.pack(pady=10)

# Kết quả SSL
ssl_result_label = tk.Label(root, text="Thông tin SSL:")
ssl_result_label.pack(pady=5)
ssl_result_text = tk.Text(root, width=75, height=8)
ssl_result_text.pack(pady=5)

# Nút copy SSL
copy_ssl_button = tk.Button(root, text="Copy SSL", command=copy_ssl_info, width=20)
copy_ssl_button.pack(pady=10)

# Nút thoát
exit_button = tk.Button(root, text="Thoát", command=root.quit, width=20)
exit_button.pack(pady=10)

# Chạy ứng dụng Tkinter
root.mainloop()
