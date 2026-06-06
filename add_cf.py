#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cloudflare Domain Management Tool
Công cụ quản lý domain trên Cloudflare
"""

import sys
import os

# Fix encoding cho Windows console
if sys.platform == 'win32':
    try:
        # Set UTF-8 encoding cho stdout và stderr
        if sys.stdout.encoding != 'utf-8':
            sys.stdout.reconfigure(encoding='utf-8')
        if sys.stderr.encoding != 'utf-8':
            sys.stderr.reconfigure(encoding='utf-8')
    except:
        # Fallback: Set console code page to UTF-8
        os.system('chcp 65001 >nul 2>&1')

import requests
import json
import subprocess
import shutil
import re
from typing import Optional, Dict, Any

class CloudflareAPI:
    """Class để tương tác với Cloudflare API"""
    
    def __init__(self, api_token: str, email: str = None):
        """
        Khởi tạo Cloudflare API client
        
        Args:
            api_token: Cloudflare API Token (khuyến nghị) hoặc Global API Key
            email: Email tài khoản (chỉ cần nếu dùng Global API Key)
        """
        self.api_token = api_token
        self.email = email
        self.base_url = "https://api.cloudflare.com/client/v4"
        
        # Headers cho API request
        if email:
            # Sử dụng Global API Key (cách cũ)
            self.headers = {
                "X-Auth-Email": email,
                "X-Auth-Key": api_token,
                "Content-Type": "application/json"
            }
        else:
            # Sử dụng API Token (khuyến nghị)
            self.headers = {
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json"
            }
    
    def test_connection(self) -> bool:
        """Kiểm tra kết nối với Cloudflare API"""
        try:
            response = requests.get(
                f"{self.base_url}/user/tokens/verify",
                headers=self.headers,
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Lỗi kết nối: {e}")
            return False
    
    def get_zones(self) -> list:
        """Lấy danh sách tất cả zones (domains)"""
        try:
            response = requests.get(
                f"{self.base_url}/zones",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            if data.get("success"):
                return data.get("result", [])
            return []
        except Exception as e:
            print(f"❌ Lỗi khi lấy danh sách zones: {e}")
            return []
    
    def add_domain(self, domain: str, account_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Thêm domain mới vào Cloudflare
        
        Args:
            domain: Tên domain cần thêm (ví dụ: example.com)
            account_id: ID tài khoản Cloudflare (tùy chọn)
        
        Returns:
            Dict chứa kết quả
        """
        url = f"{self.base_url}/zones"
        
        payload = {
            "name": domain,
            "jump_start": True  # Tự động phát hiện DNS records
        }
        
        if account_id:
            payload["account"] = {"id": account_id}
        
        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            result = response.json()
            
            if result.get("success"):
                zone_info = result.get("result", {})
                return {
                    "success": True,
                    "zone_id": zone_info.get("id"),
                    "domain": domain,
                    "status": zone_info.get("status"),
                    "name_servers": zone_info.get("name_servers", []),
                    "message": f"✅ Thêm domain '{domain}' thành công!"
                }
            else:
                errors = result.get("errors", [])
                error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
                return {
                    "success": False,
                    "message": f"❌ Lỗi: {error_msg}"
                }
                
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "message": f"❌ Lỗi kết nối: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"❌ Lỗi không xác định: {str(e)}"
            }
    
    def get_zone_id(self, domain: str) -> Optional[str]:
        """Lấy Zone ID từ domain name"""
        try:
            zones = self.get_zones()
            for zone in zones:
                if zone.get("name") == domain:
                    return zone.get("id")
            return None
        except Exception as e:
            print(f"❌ Lỗi khi lấy Zone ID: {e}")
            return None
    
    def get_dns_records(self, zone_id: str, record_type: str = None) -> list:
        """Lấy danh sách DNS records của zone"""
        try:
            url = f"{self.base_url}/zones/{zone_id}/dns_records"
            params = {}
            if record_type:
                params["type"] = record_type
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get("success"):
                return data.get("result", [])
            return []
        except Exception as e:
            print(f"❌ Lỗi khi lấy DNS records: {e}")
            return []
    
    def create_dns_record(self, zone_id: str, record_type: str, name: str, 
                         content: str, proxied: bool = True, ttl: int = 1) -> Dict[str, Any]:
        """
        Tạo DNS record mới
        
        Args:
            zone_id: Zone ID của domain
            record_type: Loại record (A, CNAME, etc.)
            name: Tên record (ví dụ: @, www, subdomain)
            content: Nội dung record (IP cho A record, domain cho CNAME)
            proxied: Bật Cloudflare proxy (True) hay không (False)
            ttl: TTL (1 = Auto)
        
        Returns:
            Dict chứa kết quả
        """
        url = f"{self.base_url}/zones/{zone_id}/dns_records"
        
        payload = {
            "type": record_type,
            "name": name,
            "content": content,
            "ttl": ttl,
            "proxied": proxied
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            result = response.json()
            
            if result.get("success"):
                return {
                    "success": True,
                    "record": result.get("result", {}),
                    "message": f"✅ Tạo {record_type} record '{name}' thành công!"
                }
            else:
                errors = result.get("errors", [])
                error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
                return {
                    "success": False,
                    "message": f"❌ Lỗi: {error_msg}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"❌ Lỗi kết nối: {str(e)}"
            }
    
    def update_dns_record(self, zone_id: str, record_id: str, record_type: str,
                         name: str, content: str, proxied: bool = True, ttl: int = 1) -> Dict[str, Any]:
        """Cập nhật DNS record đã tồn tại"""
        url = f"{self.base_url}/zones/{zone_id}/dns_records/{record_id}"
        
        payload = {
            "type": record_type,
            "name": name,
            "content": content,
            "ttl": ttl,
            "proxied": proxied
        }
        
        try:
            response = requests.put(url, headers=self.headers, json=payload, timeout=30)
            result = response.json()
            
            if result.get("success"):
                return {
                    "success": True,
                    "record": result.get("result", {}),
                    "message": f"✅ Cập nhật {record_type} record '{name}' thành công!"
                }
            else:
                errors = result.get("errors", [])
                error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
                return {
                    "success": False,
                    "message": f"❌ Lỗi: {error_msg}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"❌ Lỗi kết nối: {str(e)}"
            }
    
    def setup_dns_for_domain(self, domain: str, vps_ip: str, proxied: bool = True) -> Dict[str, Any]:
        """
        Thiết lập DNS cho domain: tạo A record (@) và CNAME (www)
        
        Args:
            domain: Tên domain
            vps_ip: IP của VPS
            proxied: Bật Cloudflare proxy
        
        Returns:
            Dict chứa kết quả
        """
        # Lấy zone_id
        zone_id = self.get_zone_id(domain)
        if not zone_id:
            return {
                "success": False,
                "message": f"❌ Không tìm thấy domain '{domain}' trong Cloudflare. Vui lòng thêm domain trước!"
            }
        
        results = {
            "domain": domain,
            "zone_id": zone_id,
            "a_record": None,
            "cname_record": None,
            "success": False
        }
        
        # Lấy danh sách records hiện có
        existing_records = self.get_dns_records(zone_id)
        existing_a = None
        existing_cname = None
        
        for record in existing_records:
            if record.get("type") == "A" and record.get("name") in [domain, "@"]:
                existing_a = record
            elif record.get("type") == "CNAME" and record.get("name") == "www":
                existing_cname = record
        
        # Tạo hoặc cập nhật A record (@)
        if existing_a:
            result = self.update_dns_record(
                zone_id, existing_a["id"], "A", domain, vps_ip, proxied
            )
        else:
            result = self.create_dns_record(zone_id, "A", domain, vps_ip, proxied)
        
        results["a_record"] = result
        
        # Tạo hoặc cập nhật CNAME record (www)
        if existing_cname:
            result = self.update_dns_record(
                zone_id, existing_cname["id"], "CNAME", "www", domain, proxied
            )
        else:
            result = self.create_dns_record(zone_id, "CNAME", "www", domain, proxied)
        
        results["cname_record"] = result
        
        # Kiểm tra kết quả tổng thể
        if results["a_record"]["success"] and results["cname_record"]["success"]:
            results["success"] = True
            results["message"] = f"✅ Thiết lập DNS cho '{domain}' thành công!"
        else:
            results["success"] = False
            errors = []
            if not results["a_record"]["success"]:
                errors.append(f"A record: {results['a_record']['message']}")
            if not results["cname_record"]["success"]:
                errors.append(f"CNAME record: {results['cname_record']['message']}")
            results["message"] = "❌ " + "; ".join(errors)
        
        return results


def parse_domains_input(input_text: str) -> tuple:
    """Parse input domains và trả về valid và invalid domains"""
    if not input_text:
        return [], []
    
    # Tách domains
    if ',' in input_text or ';' in input_text:
        separator = ',' if ',' in input_text else ';'
        domains_input = [d.strip() for d in input_text.split(separator) if d.strip()]
    else:
        domains_input = [input_text.strip()]
    
    # Validate domains
    valid_domains = []
    invalid_domains = []
    
    for domain in domains_input:
        domain = domain.strip()
        if not domain:
            continue
        
        # Loại bỏ http://, https://, www. nếu có
        domain = domain.replace('http://', '').replace('https://', '').replace('www.', '')
        domain = domain.split('/')[0]  # Loại bỏ path nếu có
        domain = domain.strip()
        
        # Kiểm tra format domain cơ bản
        if '.' in domain and len(domain) > 3:
            if all(c.isalnum() or c in '.-' for c in domain):
                valid_domains.append(domain)
            else:
                invalid_domains.append(domain)
        else:
            invalid_domains.append(domain)
    
    return valid_domains, invalid_domains


def add_domains(cf: CloudflareAPI):
    """Chức năng thêm domain(s) vào Cloudflare"""
    print("=" * 60)
    print("➕ THÊM DOMAIN VÀO CLOUDFLARE")
    print("=" * 60)
    print()
    
    # Hiển thị danh sách domains hiện có
    print("📋 Đang lấy danh sách domains...")
    zones = cf.get_zones()
    if zones:
        print(f"\n📌 Bạn có {len(zones)} domain(s) trong Cloudflare:")
        for i, zone in enumerate(zones[:10], 1):
            status = zone.get("status", "unknown")
            print(f"   {i}. {zone.get('name')} - Status: {status}")
        if len(zones) > 10:
            print(f"   ... và {len(zones) - 10} domain(s) khác")
    else:
        print("   Chưa có domain nào.")
    print()
    
    # Nhập domain(s)
    print("📝 NHẬP DOMAIN:")
    print("   - Có thể nhập 1 domain: example.com")
    print("   - Hoặc nhiều domain (phân cách bằng dấu phẩy): example.com, test.com, demo.org")
    print()
    
    first_line = input("Nhập domain(s) cần thêm: ").strip()
    
    if not first_line:
        print("❌ Domain không được để trống!")
        return
    
    valid_domains, invalid_domains = parse_domains_input(first_line)
    
    if not valid_domains:
        print("\n❌ Không có domain hợp lệ nào!")
        if invalid_domains:
            print("   Domains không hợp lệ:")
            for d in invalid_domains:
                print(f"     - {d}")
        return
    
    # Hiển thị danh sách domains sẽ thêm
    print("\n" + "=" * 60)
    print(f"📋 ĐANG THÊM {len(valid_domains)} DOMAIN(S):")
    for i, domain in enumerate(valid_domains, 1):
        print(f"   {i}. {domain}")
    if invalid_domains:
        print(f"\n⚠️  Domains không hợp lệ (sẽ bỏ qua):")
        for d in invalid_domains:
            print(f"     - {d}")
    print("=" * 60)
    
    # Thêm từng domain
    print(f"\n⏳ Đang thêm {len(valid_domains)} domain(s)...")
    print()
    
    results = []
    success_count = 0
    fail_count = 0
    
    for i, domain in enumerate(valid_domains, 1):
        print(f"[{i}/{len(valid_domains)}] Đang thêm '{domain}'...", end=" ", flush=True)
        result = cf.add_domain(domain)
        results.append((domain, result))
        
        if result["success"]:
            print("✅ Thành công")
            success_count += 1
        else:
            print(f"❌ Thất bại: {result.get('message', 'Unknown error')}")
            fail_count += 1
    
    # Hiển thị kết quả
    print("\n" + "=" * 60)
    print("📊 KẾT QUẢ TỔNG HỢP")
    print("=" * 60)
    print(f"✅ Thành công: {success_count} domain(s)")
    print(f"❌ Thất bại: {fail_count} domain(s)")
    print()
    
    if success_count > 0:
        print("✅ DOMAINS THÀNH CÔNG:")
        print("-" * 60)
        for domain, result in results:
            if result["success"]:
                print(f"\n🌐 {domain}")
                print(f"   - Zone ID: {result.get('zone_id', 'N/A')}")
                print(f"   - Status: {result.get('status', 'N/A')}")
                name_servers = result.get("name_servers", [])
                if name_servers:
                    print(f"   - Name Servers:")
                    for ns in name_servers:
                        print(f"     • {ns}")
        print()
    
    if fail_count > 0:
        print("❌ DOMAINS THẤT BẠI:")
        print("-" * 60)
        for domain, result in results:
            if not result["success"]:
                print(f"   • {domain}: {result.get('message', 'Unknown error')}")
        print()
    
    if success_count > 0:
        print("⚠️  LƯU Ý: Bạn cần cập nhật Name Servers tại nhà cung cấp domain!")
    
    print("=" * 60)


def setup_dns_records(cf: CloudflareAPI):
    """Chức năng trỏ DNS về VPS cho nhiều domain"""
    print("=" * 60)
    print("🔗 TRỎ DNS VỀ VPS")
    print("=" * 60)
    print()
    
    # Nhập IP VPS
    vps_ip = input("Nhập IP VPS: ").strip()
    
    if not vps_ip:
        print("❌ IP VPS không được để trống!")
        return
    
    # Validate IP
    ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(ip_pattern, vps_ip):
        print("❌ IP không hợp lệ! Vui lòng nhập đúng format")
        return
    
    # Cloudflare Proxy luôn bật
    proxied = True
    
    print()
    print("📝 NHẬP DOMAIN:")
    print("   - Có thể nhập 1 domain: example.com")
    print("   - Hoặc nhiều domain (phân cách bằng dấu phẩy): example.com, test.com, demo.org")
    print("   - Sẽ tự động tạo A record (@) và CNAME (www) cho mỗi domain")
    print()
    
    first_line = input("Nhập domain(s) cần trỏ DNS: ").strip()
    
    if not first_line:
        print("❌ Domain không được để trống!")
        return
    
    valid_domains, invalid_domains = parse_domains_input(first_line)
    
    if not valid_domains:
        print("\n❌ Không có domain hợp lệ nào!")
        if invalid_domains:
            print("   Domains không hợp lệ:")
            for d in invalid_domains:
                print(f"     - {d}")
        return
    
    # Hiển thị thông tin
    print("\n" + "=" * 60)
    print(f"📋 THIẾT LẬP DNS CHO {len(valid_domains)} DOMAIN(S):")
    print(f"   IP VPS: {vps_ip}")
    print(f"   Proxy: Bật (Proxied)")
    print()
    for i, domain in enumerate(valid_domains, 1):
        print(f"   {i}. {domain}")
        print(f"      → A record (@): {vps_ip}")
        print(f"      → CNAME (www): {domain}")
    if invalid_domains:
        print(f"\n⚠️  Domains không hợp lệ (sẽ bỏ qua):")
        for d in invalid_domains:
            print(f"     - {d}")
    print("=" * 60)
    
    # Thiết lập DNS cho từng domain
    print(f"\n⏳ Đang thiết lập DNS cho {len(valid_domains)} domain(s)...")
    print()
    
    results = []
    success_count = 0
    fail_count = 0
    
    for i, domain in enumerate(valid_domains, 1):
        print(f"[{i}/{len(valid_domains)}] Đang thiết lập DNS cho '{domain}'...")
        result = cf.setup_dns_for_domain(domain, vps_ip, proxied)
        results.append((domain, result))
        
        if result["success"]:
            print(f"   ✅ A record: {result['a_record']['message']}")
            print(f"   ✅ CNAME record: {result['cname_record']['message']}")
            success_count += 1
        else:
            print(f"   ❌ {result['message']}")
            fail_count += 1
        print()
    
    # Hiển thị kết quả
    print("=" * 60)
    print("📊 KẾT QUẢ TỔNG HỢP")
    print("=" * 60)
    print(f"✅ Thành công: {success_count} domain(s)")
    print(f"❌ Thất bại: {fail_count} domain(s)")
    print()
    
    if success_count > 0:
        print("✅ DOMAINS THÀNH CÔNG:")
        print("-" * 60)
        for domain, result in results:
            if result["success"]:
                print(f"\n🌐 {domain}")
                print(f"   - Zone ID: {result.get('zone_id', 'N/A')}")
                a_record = result.get('a_record', {})
                cname_record = result.get('cname_record', {})
                if a_record.get('success'):
                    print(f"   - A record (@): ✅ {vps_ip}")
                if cname_record.get('success'):
                    print(f"   - CNAME (www): ✅ {domain}")
        print()
    
    if fail_count > 0:
        print("❌ DOMAINS THẤT BẠI:")
        print("-" * 60)
        for domain, result in results:
            if not result["success"]:
                print(f"   • {domain}: {result.get('message', 'Unknown error')}")
        print()
    
    print("=" * 60)


def main():
    """Hàm main để chạy chương trình"""
    print("=" * 60)
    print("🌐 CÔNG CỤ QUẢN LÝ CLOUDFLARE")
    print("=" * 60)
    print()
    
    # Thông tin đăng nhập mặc định
    DEFAULT_EMAIL = "707gamebet@gmail.com"
    DEFAULT_API_TOKEN = "j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6"
    
    # Tự động sử dụng thông tin mặc định
    api_token = DEFAULT_API_TOKEN
    email = None
    print(f"✅ Đang sử dụng thông tin mặc định: {DEFAULT_EMAIL}")
    
    # Khởi tạo API client
    cf = CloudflareAPI(api_token, email)
    
    # Kiểm tra kết nối
    print("\n🔍 Đang kiểm tra kết nối...")
    if not cf.test_connection():
        print("❌ Không thể kết nối với Cloudflare API!")
        print("   Vui lòng kiểm tra lại API Token/Key và kết nối internet.")
        sys.exit(1)
    
    print("✅ Kết nối thành công!")
    print()
    
    # Vòng lặp để tiếp tục làm việc
    while True:
        # Menu chọn chức năng
        print("=" * 60)
        print("📋 CHỌN CHỨC NĂNG:")
        print("   1. ➕ Thêm domain vào Cloudflare")
        print("   2. 🔗 Trỏ DNS về VPS (tạo A record và CNAME)")
        print("   0. ❌ Thoát")
        print("=" * 60)
        print()
        
        choice = input("Chọn chức năng (0/1/2): ").strip()
        print()
        
        if choice == "1":
            add_domains(cf)
        elif choice == "2":
            setup_dns_records(cf)
        elif choice == "0":
            print("✅ Cảm ơn bạn đã sử dụng!")
            break
        else:
            print("❌ Lựa chọn không hợp lệ! Vui lòng chọn 0, 1 hoặc 2.")
        
        print()


def build_exe():
    """Hàm để build file EXE từ script Python"""
    print("=" * 60)
    print("🔨 BUILD FILE EXE")
    print("=" * 60)
    print()
    
    # Kiểm tra PyInstaller đã cài chưa
    print("📦 Đang kiểm tra PyInstaller...")
    try:
        import PyInstaller
        print("✅ PyInstaller đã được cài đặt")
    except ImportError:
        print("⚠️  PyInstaller chưa được cài đặt. Đang cài đặt...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"], 
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("✅ Đã cài đặt PyInstaller thành công")
        except Exception as e:
            print(f"❌ Không thể cài đặt PyInstaller: {e}")
            return False
    
    print()
    print("🔨 Đang build file EXE...")
    print("   (Quá trình này có thể mất vài phút)")
    print()
    
    # Tên file exe
    exe_name = "CloudflareDomainTool"
    
    # Lệnh PyInstaller
    pyinstaller_cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",           # Tạo 1 file exe duy nhất
        "--console",           # Console application
        "--name", exe_name,    # Tên file exe
        "--clean",             # Xóa cache trước khi build
        "--noconfirm",         # Không hỏi xác nhận
        "add_cf.py"
    ]
    
    try:
        # Chạy PyInstaller
        result = subprocess.run(pyinstaller_cmd, check=True, 
                              capture_output=True, text=True, encoding='utf-8')
        
        # Kiểm tra file exe đã được tạo chưa
        exe_path = os.path.join("dist", f"{exe_name}.exe")
        if os.path.exists(exe_path):
            file_size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
            print()
            print("=" * 60)
            print("✅ BUILD THÀNH CÔNG!")
            print("=" * 60)
            print()
            print(f"📁 File EXE: {os.path.abspath(exe_path)}")
            print(f"📊 Kích thước: {file_size:.2f} MB")
            print()
            print("💡 Bạn có thể:")
            print("   - Copy file này sang bất kỳ PC Windows nào")
            print("   - Chạy trực tiếp mà không cần cài Python")
            print("   - Chia sẻ với người khác (lưu ý: chứa thông tin API của bạn)")
            print()
            
            # Hỏi có muốn mở thư mục dist không
            try:
                open_folder = input("Bạn có muốn mở thư mục chứa file EXE? (y/n): ").strip().lower()
                if open_folder in ['y', 'yes']:
                    if sys.platform == 'win32':
                        os.startfile("dist")
                    else:
                        subprocess.run(["open" if sys.platform == 'darwin' else "xdg-open", "dist"])
            except:
                pass
            
            return True
        else:
            print("❌ File EXE không được tạo!")
            return False
            
    except subprocess.CalledProcessError as e:
        print()
        print("❌ Lỗi khi build EXE:")
        if e.stdout:
            print(e.stdout)
        if e.stderr:
            print(e.stderr)
        return False
    except Exception as e:
        print(f"❌ Lỗi không mong muốn: {e}")
        return False


if __name__ == "__main__":
    # Kiểm tra tham số command line
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ['--build', 'build', '-b', '--exe', 'exe']:
            try:
                build_exe()
            except KeyboardInterrupt:
                print("\n\n⚠️  Đã hủy bởi người dùng.")
                sys.exit(0)
            except Exception as e:
                print(f"\n❌ Lỗi: {e}")
                sys.exit(1)
        else:
            print(f"❌ Tham số không hợp lệ: {arg}")
            print("\nCách sử dụng:")
            print("  python add_cf.py          - Chạy chương trình")
            print("  python add_cf.py --build  - Build file EXE")
            sys.exit(1)
    else:
        # Chạy chương trình bình thường
        try:
            main()
        except KeyboardInterrupt:
            print("\n\n⚠️  Đã hủy bởi người dùng.")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Lỗi không mong muốn: {e}")
            sys.exit(1)
