#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Modern GUI app for Cloudflare tool (Windows-friendly).
Build EXE: pyinstaller --onefile --noconsole --name "CloudflareApp" cf_app.py
"""

from __future__ import annotations

import os
import threading
import queue
from typing import Any, Dict, List, Tuple

from tkinter import END
import ttkbootstrap as ttk
from ttkbootstrap.constants import BOTH, LEFT, RIGHT, X, Y, TOP, BOTTOM
from ttkbootstrap.dialogs import Messagebox

from cf_core import (
    CloudflareAPI,
    parse_domains_input,
    is_ipv4,
    batch_add_domains,
    batch_setup_dns,
    batch_setup_redirect_301,
    batch_get_dns_records,
    batch_get_ns,
    get_domain_dns_records,
    get_domain_ns,
    get_domain_status,
)


# ====== CONFIG (bạn có thể đổi tại đây trước khi build EXE) ======
# Tài khoản 1
DEFAULT_EMAIL_1 = os.environ.get("CF_EMAIL_1", "707gamebet@gmail.com")
DEFAULT_API_TOKEN_1 = os.environ.get("CF_API_TOKEN_1", "j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6")

# Tài khoản 2
DEFAULT_EMAIL_2 = os.environ.get("CF_EMAIL_2", "dinhminhbinh971@gmail.com")
DEFAULT_API_TOKEN_2 = os.environ.get("CF_API_TOKEN_2", "glmpPEUQjcvFfQcg0XjKbxmQ1V2dgCvGPuSjPFRt")
# DEFAULT_EMAIL_1 = os.environ.get("CF_EMAIL_1", "luci.seot1.tydo88@gmail.com")
# DEFAULT_API_TOKEN_1 = os.environ.get("CF_API_TOKEN_1", "dpergelgOh0zFB7FVVg_IClWaUvjFfDSnRePiBqD")

# # Tài khoản 2 (để trống nếu chỉ dùng 1 tài khoản)
# DEFAULT_EMAIL_2 = os.environ.get("CF_EMAIL_2", "")
# DEFAULT_API_TOKEN_2 = os.environ.get("CF_API_TOKEN_2", "")

# Proxy luôn bật theo yêu cầu
DEFAULT_PROXIED = True


class App(ttk.Window):
    def __init__(self):
        super().__init__(themename="flatly")
        self.title("Cloudflare Tool - Add Domain / Trỏ DNS VPS / View DNS Records & NS")
        self.geometry("940x640")
        self.minsize(860, 580)

        self._q: "queue.Queue[Tuple[str, Any]]" = queue.Queue()
        self._worker: threading.Thread | None = None
        
        # Lưu trữ các CloudflareAPI instances
        self._cf_accounts: Dict[int, CloudflareAPI] = {}
        self._cf_accounts_cache: Dict[int, Dict[str, Any]] = {}  # Cache zones cho mỗi account
        self._origin_ssl_results: List[Dict[str, Any]] = []

        self._build_ui()
        self.after(100, self._drain_queue)

    def _build_ui(self):
        root = ttk.Frame(self, padding=14)
        root.pack(fill=BOTH, expand=True)

        # Header
        header = ttk.Frame(root)
        header.pack(fill=X)

        title = ttk.Label(
            header,
            text="Cloudflare Tool",
            font=("Segoe UI", 18, "bold"),
        )
        title.pack(side=LEFT)

        subtitle = ttk.Label(
            header,
            text="2 Tài khoản Cloudflare | Add Domain (chọn tài khoản) | Trỏ DNS/Redirect/View (tự động tìm trong cả 2) | Proxy luôn bật",
            foreground="#6c757d",
            font=("Segoe UI", 9),
        )
        subtitle.pack(side=LEFT, padx=(12, 0))

        # Main body split: left tabs, right log
        body = ttk.Panedwindow(root, orient="horizontal")
        body.pack(fill=BOTH, expand=True, pady=(14, 0))

        left = ttk.Frame(body, padding=(0, 0, 10, 0))
        right = ttk.Frame(body)
        body.add(left, weight=3)
        body.add(right, weight=2)

        # Credentials card - Tài khoản 1
        cred1 = ttk.Labelframe(left, text="Tài khoản Cloudflare 1", padding=12)
        cred1.pack(fill=X)

        self.var_email_1 = ttk.StringVar(value=DEFAULT_EMAIL_1)
        self.var_token_1 = ttk.StringVar(value=DEFAULT_API_TOKEN_1)

        row1_1 = ttk.Frame(cred1)
        row1_1.pack(fill=X)
        ttk.Label(row1_1, text="Email:", width=18).pack(side=LEFT)
        ent_email_1 = ttk.Entry(row1_1, textvariable=self.var_email_1, state='readonly')
        ent_email_1.pack(side=LEFT, fill=X, expand=True)

        # Hiển thị dòng API Token (mặc định ẩn ký tự)
        row1_2 = ttk.Frame(cred1)
        row1_2.pack(fill=X, pady=(8, 0))
        ttk.Label(row1_2, text="API Token:", width=18).pack(side=LEFT)
        self.ent_token_1 = ttk.Entry(row1_2, textvariable=self.var_token_1, show="•")
        self.ent_token_1.pack(side=LEFT, fill=X, expand=True)
        self.var_show_token_1 = ttk.BooleanVar(value=False)  # Mặc định ẩn token
        ttk.Checkbutton(
            row1_2,
            text="Hiện",
            variable=self.var_show_token_1,
            command=lambda: self._toggle_token_visibility(self.ent_token_1, self.var_show_token_1),
            bootstyle="secondary",
        ).pack(side=LEFT, padx=(10, 0))

        # Credentials card - Tài khoản 2
        cred2 = ttk.Labelframe(left, text="Tài khoản Cloudflare 2", padding=12)
        cred2.pack(fill=X, pady=(10, 0))

        self.var_email_2 = ttk.StringVar(value=DEFAULT_EMAIL_2)
        self.var_token_2 = ttk.StringVar(value=DEFAULT_API_TOKEN_2)

        row2_1 = ttk.Frame(cred2)
        row2_1.pack(fill=X)
        ttk.Label(row2_1, text="Email:", width=18).pack(side=LEFT)
        ent_email_2 = ttk.Entry(row2_1, textvariable=self.var_email_2, state='readonly')
        ent_email_2.pack(side=LEFT, fill=X, expand=True)

        # Hiển thị dòng API Token (mặc định ẩn ký tự)
        row2_2 = ttk.Frame(cred2)
        row2_2.pack(fill=X, pady=(8, 0))
        ttk.Label(row2_2, text="API Token:", width=18).pack(side=LEFT)
        self.ent_token_2 = ttk.Entry(row2_2, textvariable=self.var_token_2, show="•")
        self.ent_token_2.pack(side=LEFT, fill=X, expand=True)
        self.var_show_token_2 = ttk.BooleanVar(value=False)
        ttk.Checkbutton(
            row2_2,
            text="Hiện",
            variable=self.var_show_token_2,
            command=lambda: self._toggle_token_visibility(self.ent_token_2, self.var_show_token_2),
            bootstyle="secondary",
        ).pack(side=LEFT, padx=(10, 0))

        btns = ttk.Frame(cred2)
        btns.pack(fill=X, pady=(10, 0))
        ttk.Button(btns, text="Kiểm tra kết nối (Cả 2 tài khoản)", command=self._test_connection, bootstyle="info").pack(
            side=LEFT
        )
        ttk.Button(btns, text="Refresh Cache Zones", command=self._refresh_zones_cache, bootstyle="secondary").pack(
            side=LEFT, padx=(10, 0)
        )

        # Tabs
        nb = ttk.Notebook(left)
        nb.pack(fill=BOTH, expand=True, pady=(12, 0))

        tab_add = ttk.Frame(nb, padding=12)
        tab_dns = ttk.Frame(nb, padding=12)
        tab_redirect = ttk.Frame(nb, padding=12)
        tab_view_dns = ttk.Frame(nb, padding=12)
        tab_check_status = ttk.Frame(nb, padding=12)
        tab_ssl = ttk.Frame(nb, padding=12)
        nb.add(tab_add, text="➕ Thêm domain")
        nb.add(tab_dns, text="🔗 Trỏ DNS về VPS")
        nb.add(tab_redirect, text="🔄 Redirect 301")
        nb.add(tab_view_dns, text="📋 Xem DNS Records & NS")
        nb.add(tab_check_status, text="📌 Check trạng thái domain")
        nb.add(tab_ssl, text="🔒 SSL domain")

        # Add domains tab
        account_select_frame = ttk.Frame(tab_add)
        account_select_frame.pack(fill=X, pady=(0, 8))
        ttk.Label(
            account_select_frame,
            text="Chọn tài khoản để thêm domain:",
            font=("Segoe UI", 10, "bold"),
        ).pack(side=LEFT)
        self.var_selected_account = ttk.IntVar(value=1)
        ttk.Radiobutton(
            account_select_frame,
            text="Tài khoản 1",
            variable=self.var_selected_account,
            value=1,
            bootstyle="success",
        ).pack(side=LEFT, padx=(20, 0))
        ttk.Radiobutton(
            account_select_frame,
            text="Tài khoản 2",
            variable=self.var_selected_account,
            value=2,
            bootstyle="success",
        ).pack(side=LEFT, padx=(20, 0))
        
        ttk.Label(
            tab_add,
            text="Nhập domain (có thể nhiều dòng / hoặc phân cách dấu phẩy):",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        self.txt_domains_add = ttk.Text(tab_add, height=10)
        self.txt_domains_add.pack(fill=BOTH, expand=True, pady=(8, 12))
        self.txt_domains_add.insert(END, "example.com, test.com\n")

        add_actions = ttk.Frame(tab_add)
        add_actions.pack(fill=X)
        ttk.Button(add_actions, text="Thêm domain", command=self._run_add_domains, bootstyle="success").pack(
            side=LEFT
        )
        ttk.Button(add_actions, text="Xóa input", command=lambda: self._clear_text(self.txt_domains_add)).pack(
            side=LEFT, padx=(10, 0)
        )

        # DNS tab
        top_dns = ttk.Frame(tab_dns)
        top_dns.pack(fill=X)

        self.var_vps_ip = ttk.StringVar(value="")
        ttk.Label(top_dns, text="IP VPS:", width=10, font=("Segoe UI", 10, "bold")).pack(side=LEFT)
        ttk.Entry(top_dns, textvariable=self.var_vps_ip).pack(side=LEFT, fill=X, expand=True)
        ttk.Label(
            top_dns, text="Proxy: Bật (Proxied)", foreground="#198754", font=("Segoe UI", 10, "bold")
        ).pack(side=LEFT, padx=(12, 0))

        ttk.Label(
            tab_dns,
            text="Nhập domain cần trỏ DNS (A @ -> IP VPS, CNAME www -> domain):",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(12, 0))
        self.txt_domains_dns = ttk.Text(tab_dns, height=10)
        self.txt_domains_dns.pack(fill=BOTH, expand=True, pady=(8, 12))
        self.txt_domains_dns.insert(END, "example.com, test.com\n")

        dns_actions = ttk.Frame(tab_dns)
        dns_actions.pack(fill=X)
        ttk.Button(dns_actions, text="Trỏ DNS", command=self._run_setup_dns, bootstyle="primary").pack(side=LEFT)
        ttk.Button(dns_actions, text="Xóa input", command=lambda: self._clear_text(self.txt_domains_dns)).pack(
            side=LEFT, padx=(10, 0)
        )

        # Redirect 301 tab
        top_redirect = ttk.Frame(tab_redirect)
        top_redirect.pack(fill=X)
        ttk.Label(top_redirect, text="Target URL:", width=12, font=("Segoe UI", 10, "bold")).pack(side=LEFT)
        self.var_target_url = ttk.StringVar(value="globalstore.example.net")
        ttk.Entry(top_redirect, textvariable=self.var_target_url).pack(side=LEFT, fill=X, expand=True)
        ttk.Label(
            top_redirect,
            text="Type: Dynamic | Status: 301",
            foreground="#198754",
            font=("Segoe UI", 10, "bold"),
        ).pack(side=LEFT, padx=(12, 0))

        ttk.Label(
            tab_redirect,
            text="Nhập domain cần tạo Redirect 301 (All incoming requests -> Target URL + path):",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(12, 0))
        self.txt_domains_redirect = ttk.Text(tab_redirect, height=10)
        self.txt_domains_redirect.pack(fill=BOTH, expand=True, pady=(8, 12))
        self.txt_domains_redirect.insert(END, "example.com, test.com\n")

        redirect_actions = ttk.Frame(tab_redirect)
        redirect_actions.pack(fill=X)
        ttk.Button(
            redirect_actions, text="Tạo Redirect 301", command=self._run_setup_redirect, bootstyle="warning"
        ).pack(side=LEFT)
        ttk.Button(
            redirect_actions, text="Xóa trỏ (Redirect)", command=self._run_delete_redirect, bootstyle="danger"
        ).pack(side=LEFT, padx=(10, 0))
        ttk.Button(
            redirect_actions, text="Xóa input", command=lambda: self._clear_text(self.txt_domains_redirect)
        ).pack(side=LEFT, padx=(10, 0))

        # View DNS Records & NS tab
        ttk.Label(
            tab_view_dns,
            text="Nhập domain cần xem DNS Records và Name Servers:",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        self.txt_domains_view_dns = ttk.Text(tab_view_dns, height=10)
        self.txt_domains_view_dns.pack(fill=BOTH, expand=True, pady=(8, 12))
        self.txt_domains_view_dns.insert(END, "example.com, test.com\n")

        view_dns_actions = ttk.Frame(tab_view_dns)
        view_dns_actions.pack(fill=X)
        ttk.Button(view_dns_actions, text="Xem DNS Records", command=self._run_view_dns_records, bootstyle="info").pack(side=LEFT)
        ttk.Button(view_dns_actions, text="Xem NS", command=self._run_view_ns, bootstyle="primary").pack(side=LEFT, padx=(10, 0))
        ttk.Button(view_dns_actions, text="Xóa input", command=lambda: self._clear_text(self.txt_domains_view_dns)).pack(side=LEFT, padx=(10, 0))

        # Check status tab
        ttk.Label(
            tab_check_status,
            text="Nhập domain cần kiểm tra trạng thái (active, pending, ...):",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        self.txt_domains_check_status = ttk.Text(tab_check_status, height=10)
        self.txt_domains_check_status.pack(fill=BOTH, expand=True, pady=(8, 12))
        self.txt_domains_check_status.insert(END, "example.com, test.com\n")
        check_status_actions = ttk.Frame(tab_check_status)
        check_status_actions.pack(fill=X)
        ttk.Button(check_status_actions, text="Kiểm tra trạng thái", command=self._run_check_status, bootstyle="info").pack(side=LEFT)
        ttk.Button(check_status_actions, text="Xóa input", command=lambda: self._clear_text(self.txt_domains_check_status)).pack(side=LEFT, padx=(10, 0))

        # SSL tab
        ttk.Label(
            tab_ssl,
            text="Nhập domain để tạo Origin Certificate (PEM) + Private Key:",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        self.txt_domains_ssl = ttk.Text(tab_ssl, height=10)
        self.txt_domains_ssl.pack(fill=BOTH, expand=True, pady=(8, 12))
        self.txt_domains_ssl.insert(END, "example.com, test.com\n")

        ssl_actions = ttk.Frame(tab_ssl)
        ssl_actions.pack(fill=X)
        ttk.Button(ssl_actions, text="Tạo Origin SSL", command=self._run_get_ssl, bootstyle="info").pack(side=LEFT)
        ttk.Button(ssl_actions, text="Xóa input", command=lambda: self._clear_text(self.txt_domains_ssl)).pack(
            side=LEFT, padx=(10, 0)
        )

        ttk.Label(
            tab_ssl,
            text="Kết quả theo domain (mỗi domain có 2 nút copy):",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(12, 0))
        self.frm_ssl_result = ttk.Frame(tab_ssl)
        self.frm_ssl_result.pack(fill=BOTH, expand=True, pady=(8, 0))

        # Right: log + status
        log_card = ttk.Labelframe(right, text="Log", padding=12)
        log_card.pack(fill=BOTH, expand=True)
        self.txt_log = ttk.Text(log_card, height=20)
        self.txt_log.pack(fill=BOTH, expand=True)

        status = ttk.Frame(right)
        status.pack(fill=X, pady=(10, 0))
        self.var_status = ttk.StringVar(value="Sẵn sàng.")
        ttk.Label(status, textvariable=self.var_status, foreground="#6c757d").pack(side=LEFT, fill=X, expand=True)
        self.pbar = ttk.Progressbar(status, mode="indeterminate", bootstyle="striped")
        self.pbar.pack(side=RIGHT, fill=X, expand=False, padx=(10, 0))

        # Footer
        footer = ttk.Frame(root)
        footer.pack(fill=X, pady=(10, 0))
        ttk.Button(footer, text="Thoát", command=self.destroy, bootstyle="secondary").pack(side=RIGHT)
        ttk.Button(footer, text="Xóa log", command=self._clear_log, bootstyle="light").pack(side=RIGHT, padx=(0, 10))

    def _toggle_token_visibility(self, entry_widget, var_widget):
        entry_widget.configure(show="" if var_widget.get() else "•")

    def _log(self, msg: str):
        self.txt_log.insert(END, msg + "\n")
        self.txt_log.see(END)

    def _set_status(self, msg: str):
        self.var_status.set(msg)

    def _clear_log(self):
        self.txt_log.delete("1.0", END)

    def _clear_text(self, widget: ttk.Text):
        widget.delete("1.0", END)
    
    def _refresh_zones_cache(self):
        """Refresh cache zones cho cả 2 tài khoản"""
        def work():
            self._enqueue("log", "\n== Refresh Zones Cache ==")
            self._enqueue("status", "Đang refresh cache zones...")
            
            for account_num in [1, 2]:
                token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                if not token:
                    self._enqueue("log", f"Tài khoản {account_num}: Bỏ qua (chưa nhập token)")
                    continue
                
                try:
                    cf = self._get_cf(account_num)
                    zones = cf.get_zones()
                    self._cf_accounts_cache[account_num] = zones
                    self._enqueue("log", f"✅ Tài khoản {account_num}: Đã refresh {len(zones)} zones")
                except Exception as e:
                    self._enqueue("log", f"❌ Tài khoản {account_num}: Lỗi - {str(e)}")
            
            self._enqueue("log", "Hoàn tất refresh cache")
            self._enqueue("status", "Đã refresh cache")
            self._enqueue("done", True)
        
        self._run_worker(work)

    def _start_work(self):
        self.pbar.start(10)

    def _stop_work(self):
        self.pbar.stop()

    def _enqueue(self, kind: str, payload: Any):
        self._q.put((kind, payload))

    def _drain_queue(self):
        try:
            while True:
                kind, payload = self._q.get_nowait()
                if kind == "log":
                    self._log(str(payload))
                elif kind == "status":
                    self._set_status(str(payload))
                elif kind == "domains_list":
                    self._set_domains_list(str(payload))
                elif kind == "done":
                    self._stop_work()
                elif kind == "error":
                    self._stop_work()
                    Messagebox.show_error(message=str(payload), title="Lỗi")
        except queue.Empty:
            pass
        self.after(100, self._drain_queue)

    def _set_domains_list(self, text: str):
        # Chỉ update UI từ main thread (thông qua queue)
        if hasattr(self, "txt_domains_all") and self.txt_domains_all:
            self.txt_domains_all.delete("1.0", END)
            self.txt_domains_all.insert(END, text)
            self.txt_domains_all.see("1.0")

    def _get_cf(self, account_num: int = 1, debug: bool = False) -> CloudflareAPI:
        """Lấy CloudflareAPI instance cho tài khoản được chỉ định"""
        if account_num == 1:
            token = self.var_token_1.get().strip()
        else:
            token = self.var_token_2.get().strip()
        
        if debug:
            token_preview = f"{token[:10]}..." if len(token) > 10 else token
            self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Token = {token_preview}")
        
        # Luôn tạo instance mới để đảm bảo dùng token mới nhất
        # (không cache để tránh dùng token cũ)
        # Luôn dùng API Token (Bearer). Không dùng Global API Key header (X-Auth-Email/X-Auth-Key)
        # vì dễ gây lỗi "Invalid request headers" nếu người dùng nhập API Token.
        cf_instance = CloudflareAPI(api_token=token, email=None)
        self._cf_accounts[account_num] = cf_instance
        
        return cf_instance
    
    def _load_zones_for_account(self, account_num: int, debug: bool = False) -> List[Dict]:
        """Load zones cho một account và cache lại"""
        try:
            token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
            if not token:
                if debug:
                    self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Token trống, bỏ qua")
                return []
            
            cf = self._get_cf(account_num, debug=debug)
            
            # Bỏ qua test connection, load zones trực tiếp
            # (vì test connection có thể fail nhưng zones vẫn load được)
            if debug:
                self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Đang load zones từ API...")
                # Log auth method (không log token đầy đủ)
                auth_method = "Bearer Token" if not cf.email else "Global API Key"
                self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Auth method = {auth_method}")
            
            try:
                zones = cf.get_zones()
                self._cf_accounts_cache[account_num] = zones
                if debug:
                    self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Đã load {len(zones)} zones từ API")
                    if len(zones) > 0:
                        sample = [z.get("name") for z in zones[:3]]
                        self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Sample zones: {sample}")
                return zones
            except Exception as e:
                error_msg = str(e)
                if debug:
                    self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Lỗi load zones - {error_msg}")
                    
                    # Phân tích lỗi
                    if "400" in error_msg or "Bad Request" in error_msg:
                        self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Lỗi 400 - Token có thể sai format hoặc không hợp lệ")
                        self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Kiểm tra lại token trong Cloudflare Dashboard")
                    elif "401" in error_msg or "Unauthorized" in error_msg:
                        self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Lỗi 401 - Token không hợp lệ hoặc đã hết hạn")
                    elif "403" in error_msg or "Forbidden" in error_msg:
                        self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Lỗi 403 - Token không có quyền đọc zones")
                        self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Cần quyền 'Zone:Read' trong API Token permissions")
                    
                    # Thử test connection để xem token có hợp lệ không
                    try:
                        test_ok = cf.test_connection()
                        if not test_ok:
                            self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Test connection cũng thất bại. Token có thể sai hoặc không có quyền.")
                        else:
                            self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Test connection OK nhưng không load được zones. Có thể không có quyền đọc zones.")
                    except Exception as test_e:
                        if debug:
                            self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Test connection cũng lỗi - {str(test_e)}")
                return []
        except Exception as e:
            if debug:
                self._enqueue("log", f"  [ERROR] Tài khoản {account_num}: Lỗi khởi tạo API - {str(e)}")
                import traceback
                self._enqueue("log", f"  [ERROR] Traceback: {traceback.format_exc()}")
            return []
    
    def _find_domain_in_accounts(self, domain: str, debug: bool = False, zones_cache: Dict[int, List[Dict]] = None) -> Tuple[Optional[CloudflareAPI], Optional[int]]:
        """
        Tìm domain trong cả 2 tài khoản, trả về CloudflareAPI instance và account number
        Args:
            domain: Domain cần tìm
            debug: Bật debug logging
            zones_cache: Cache zones đã load sẵn (nếu None sẽ load mới)
        Returns: (CloudflareAPI instance, account_number) hoặc (None, None) nếu không tìm thấy
        """
        domain_lower = domain.lower().strip()
        
        # Sử dụng cache zones nếu có, nếu không thì load mới
        if zones_cache is None:
            zones_cache = {}
            for account_num in [1, 2]:
                zones = self._load_zones_for_account(account_num, debug=debug)
                if zones:
                    zones_cache[account_num] = zones
        else:
            # Đảm bảo zones đã được load cho cả 2 accounts
            for account_num in [1, 2]:
                if account_num not in zones_cache:
                    zones = self._load_zones_for_account(account_num, debug=debug)
                    if zones:
                        zones_cache[account_num] = zones
        
        # Tìm domain trong zones đã load
        for account_num in [1, 2]:
            if account_num not in zones_cache:
                continue
                
            zones = zones_cache[account_num]
            if not zones:
                continue
            
            # Tìm domain trong zones (so sánh không phân biệt hoa thường)
            for zone in zones:
                zone_name = zone.get("name", "").lower().strip()
                if zone_name == domain_lower:
                    if debug:
                        self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Tìm thấy domain '{domain}' (zone: '{zone.get('name')}')")
                    cf = self._get_cf(account_num)
                    return cf, account_num
            
            if debug:
                # List một số domain để debug
                sample_domains = [z.get("name") for z in zones[:5]]
                self._enqueue("log", f"  [DEBUG] Tài khoản {account_num}: Không tìm thấy '{domain}'. Sample domains: {sample_domains}")
        
        return None, None

    def _test_connection(self):
        token1 = self.var_token_1.get().strip()
        token2 = self.var_token_2.get().strip()
        if not token1 and not token2:
            Messagebox.show_error("Ít nhất một API Token phải được điền.", title="Lỗi")
            return

        def work():
            self._enqueue("== Test connection ==")
            self._enqueue("status", "Đang kiểm tra kết nối cả 2 tài khoản...")
            
            # Test account 1
            if token1:
                self._enqueue("log", "\n--- Tài khoản 1 ---")
                cf1 = self._get_cf(1)
                ok1 = cf1.test_connection()
                if ok1:
                    self._enqueue("log", "✅ Tài khoản 1: Kết nối thành công")
                else:
                    self._enqueue("log", "❌ Tài khoản 1: Kết nối thất bại")
            else:
                self._enqueue("log", "⚠️ Tài khoản 1: Chưa nhập token")
            
            # Test account 2
            if token2:
                self._enqueue("log", "\n--- Tài khoản 2 ---")
                cf2 = self._get_cf(2)
                ok2 = cf2.test_connection()
                if ok2:
                    self._enqueue("log", "✅ Tài khoản 2: Kết nối thành công")
                else:
                    self._enqueue("log", "❌ Tài khoản 2: Kết nối thất bại")
            else:
                self._enqueue("log", "⚠️ Tài khoản 2: Chưa nhập token")
            
            self._enqueue("status", "Hoàn tất kiểm tra kết nối")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_add_domains(self):
        text = self.txt_domains_add.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        selected_account = self.var_selected_account.get()
        token = self.var_token_1.get().strip() if selected_account == 1 else self.var_token_2.get().strip()
        if not token:
            Messagebox.show_error(f"API Token của tài khoản {selected_account} không được để trống.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang thêm {len(parsed.valid)} domain(s) vào tài khoản {selected_account}...")
            self._enqueue("log", f"\n== Add domains (Tài khoản {selected_account}) ==")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            cf = self._get_cf(selected_account)
            results = batch_add_domains(cf, parsed.valid)
            
            # Clear cache zones cho tài khoản này để domain mới được nhận diện ngay
            if selected_account in self._cf_accounts_cache:
                del self._cf_accounts_cache[selected_account]

            ok = 0
            fail = 0
            # Nhóm domain theo NS
            ns_groups: Dict[tuple, List[Tuple[str, Dict]]] = {}
            failed_domains: List[Tuple[str, str]] = []
            
            for d, r in results:
                if r.get("success"):
                    ok += 1
                    ns = tuple(sorted(r.get("name_servers") or []))
                    if ns not in ns_groups:
                        ns_groups[ns] = []
                    ns_groups[ns].append((d, r))
                else:
                    fail += 1
                    failed_domains.append((d, r.get("message", "Unknown error")))
            
            # Hiển thị kết quả thành công (nhóm theo NS)
            if ns_groups:
                self._enqueue("log", "\n=== KẾT QUẢ THÀNH CÔNG ===")
                for ns_tuple, domain_list in ns_groups.items():
                    # Hiển thị danh sách domain (mỗi domain một dòng)
                    for domain, result in domain_list:
                        self._enqueue("log", domain)
                    # Hiển thị NS (mỗi NS một dòng với prefix "NS: ")
                    if ns_tuple:
                        for ns in sorted(ns_tuple):
                            self._enqueue("log", f"NS: {ns}")
                    self._enqueue("log", "")  # Dòng trống giữa các nhóm
            
            # Hiển thị kết quả thất bại
            if failed_domains:
                self._enqueue("log", "\n=== THẤT BẠI ===")
                for domain, error_msg in failed_domains:
                    self._enqueue("log", f"[FAIL] {domain} | {error_msg}")

            self._enqueue("log", f"\nTổng kết: Thành công={ok} | Thất bại={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_setup_dns(self):
        ip = self.var_vps_ip.get().strip()
        if not ip:
            Messagebox.show_error("IP VPS không được để trống.", title="Lỗi")
            return
        if not is_ipv4(ip):
            Messagebox.show_error("IP không hợp lệ (ví dụ: 45.87.230.26).", title="Lỗi")
            return

        text = self.txt_domains_dns.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang trỏ DNS cho {len(parsed.valid)} domain(s) (tìm trong cả 2 tài khoản)...")
            self._enqueue("log", "\n== Setup DNS to VPS (Tự động tìm trong cả 2 tài khoản) ==")
            self._enqueue("log", f"IP VPS: {ip} | Proxy: ON")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            ok = 0
            fail = 0
            not_found = []
            
            # Thử logic đơn giản: thử setup DNS cho cả 2 accounts
            for domain in parsed.valid:
                self._enqueue("log", f"\n[{domain}] Đang tìm trong cả 2 tài khoản...")
                found = False
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        continue
                    
                    try:
                        self._enqueue("log", f"  Tài khoản {account_num}: Đang thử...")
                        # Tạo CloudflareAPI instance đơn giản (không cache)
                        # Không truyền email để dùng Bearer token (API Token)
                        cf = CloudflareAPI(
                            api_token=token,
                            email=None  # Luôn dùng Bearer token (API Token), không dùng Global API Key
                        )
                        
                        # Gọi trực tiếp như logic cũ
                        result = cf.setup_dns_for_domain(domain, ip, proxied=DEFAULT_PROXIED)
                        
                        if result.get("success"):
                            found = True
                            ok += 1
                            self._enqueue("log", f"[OK] {domain} | A=@->{ip} | CNAME=www->{domain} | proxied=ON | Account: {account_num}")
                            break  # Tìm thấy rồi, không cần thử account khác
                        else:
                            # Kiểm tra xem có phải lỗi "domain not found" không
                            error_msg = result.get("message", "")
                            if "not found" in error_msg.lower() or "không tìm thấy" in error_msg.lower():
                                # Domain không tồn tại trong account này, thử account khác
                                self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                                continue
                            else:
                                # Lỗi khác, log và thử account khác
                                self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                                continue
                    except Exception as e:
                        # Log exception và tiếp tục thử account khác
                        self._enqueue("log", f"  Tài khoản {account_num}: Exception - {str(e)}")
                        continue
                
                if not found:
                    fail += 1
                    not_found.append(domain)
                    self._enqueue("log", f"[NOT FOUND] {domain} | Không tìm thấy trong cả 2 tài khoản")

            if not_found:
                self._enqueue("log", f"\n⚠️ Domains không tìm thấy: {', '.join(not_found)}")

            self._enqueue("log", f"\nDone. OK={ok} FAIL={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_setup_redirect(self):
        target_url = self.var_target_url.get().strip()
        if not target_url:
            Messagebox.show_error("Target URL không được để trống.", title="Lỗi")
            return

        text = self.txt_domains_redirect.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang tạo Redirect 301 cho {len(parsed.valid)} domain(s) (tìm trong cả 2 tài khoản)...")
            self._enqueue("log", "\n== Setup Redirect 301 (Tự động tìm trong cả 2 tài khoản) ==")
            self._enqueue("log", f"Target URL: {target_url}")
            self._enqueue("log", f"Type: Page Rules | 2 rules created (root + www) with $1 wildcard | Old rules auto-deleted")
            self._enqueue("log", f"Status Code: 301")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            ok = 0
            fail = 0
            not_found = []
            
            # Thử logic đơn giản: thử setup redirect cho cả 2 accounts
            for domain in parsed.valid:
                self._enqueue("log", f"\n[{domain}] Đang tìm trong cả 2 tài khoản...")
                found = False
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        continue
                    
                    try:
                        self._enqueue("log", f"  Tài khoản {account_num}: Đang thử...")
                        # Tạo CloudflareAPI instance đơn giản (không cache)
                        # Không truyền email để dùng Bearer token (API Token)
                        cf = CloudflareAPI(
                            api_token=token,
                            email=None  # Luôn dùng Bearer token (API Token), không dùng Global API Key
                        )
                        
                        # Gọi trực tiếp như logic cũ
                        result = cf.setup_redirect_301(domain, target_url)
                        
                        if result.get("success"):
                            found = True
                            ok += 1
                            success_msg = result.get('message', f'Redirect 301 -> {target_url}')
                            if 'đã được xóa' in success_msg:
                                self._enqueue("log", f"[OK] {domain} | ✅ {success_msg} | Account: {account_num}")
                            else:
                                self._enqueue("log", f"[OK] {domain} | {success_msg} | Account: {account_num}")
                            break  # Tìm thấy rồi, không cần thử account khác
                        else:
                            # Kiểm tra xem có phải lỗi "domain not found" không
                            error_msg = result.get("message", "")
                            if "not found" in error_msg.lower() or "không tìm thấy" in error_msg.lower():
                                # Domain không tồn tại trong account này, thử account khác
                                self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                                continue
                            else:
                                # Lỗi khác, log và thử account khác
                                self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                                continue
                    except Exception as e:
                        # Log exception và tiếp tục thử account khác
                        self._enqueue("log", f"  Tài khoản {account_num}: Exception - {str(e)}")
                        continue
                
                if not found:
                    fail += 1
                    not_found.append(domain)
                    self._enqueue("log", f"[NOT FOUND] {domain} | Không tìm thấy trong cả 2 tài khoản")

            if not_found:
                self._enqueue("log", f"\n⚠️ Domains không tìm thấy: {', '.join(not_found)}")

            self._enqueue("log", f"\nDone. OK={ok} FAIL={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_delete_redirect(self):
        text = self.txt_domains_redirect.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang xóa Redirect rules cho {len(parsed.valid)} domain(s) (tìm trong cả 2 tài khoản)...")
            self._enqueue("log", "\n== Delete Redirect rules (Tự động tìm trong cả 2 tài khoản) ==")
            self._enqueue("log", "Type: Page Rules | Xóa forwarding_url rules cho root + www")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            ok = 0
            fail = 0
            not_found = []

            for domain in parsed.valid:
                self._enqueue("log", f"\n[{domain}] Đang tìm trong cả 2 tài khoản...")
                found = False
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        continue

                    try:
                        self._enqueue("log", f"  Tài khoản {account_num}: Đang thử...")
                        cf = CloudflareAPI(api_token=token, email=None)
                        result = cf.delete_redirect_rules(domain)

                        if result.get("success"):
                            found = True
                            ok += 1
                            deleted = result.get("deleted", 0)
                            attempted = result.get("attempted", deleted)
                            msg = result.get("message", f"Deleted {deleted}/{attempted}")
                            self._enqueue("log", f"[OK] {domain} | {msg} | Account: {account_num}")
                            break
                        else:
                            error_msg = result.get("message", "")
                            if "not found" in error_msg.lower() or "không tìm thấy" in error_msg.lower():
                                self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                                continue
                            self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                    except Exception as e:
                        self._enqueue("log", f"  Tài khoản {account_num}: Exception - {str(e)}")
                        continue

                if not found:
                    fail += 1
                    not_found.append(domain)
                    self._enqueue("log", f"[NOT FOUND] {domain} | Không tìm thấy trong cả 2 tài khoản")

            if not_found:
                self._enqueue("log", f"\n⚠️ Domains không tìm thấy: {', '.join(not_found)}")

            self._enqueue("log", f"\nDone. OK={ok} FAIL={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_view_dns_records(self):
        text = self.txt_domains_view_dns.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang lấy DNS Records cho {len(parsed.valid)} domain(s) (tìm trong cả 2 tài khoản)...")
            self._enqueue("log", "\n== View DNS Records (Tự động tìm trong cả 2 tài khoản) ==")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            ok = 0
            fail = 0
            
            # Thử logic đơn giản: gọi trực tiếp get_domain_dns_records cho cả 2 accounts
            # (giống logic cũ nhưng thử cả 2 accounts)
            for domain in parsed.valid:
                self._enqueue("log", f"\n[{domain}] Đang tìm trong cả 2 tài khoản...")
                found = False
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        self._enqueue("log", f"  Tài khoản {account_num}: Token trống, bỏ qua")
                        continue
                    
                    try:
                        self._enqueue("log", f"  Tài khoản {account_num}: Đang thử...")
                        # Tạo CloudflareAPI instance đơn giản (không cache)
                        # Không truyền email để dùng Bearer token (API Token)
                        # Nếu cần Global API Key thì sẽ truyền email
                        cf = CloudflareAPI(
                            api_token=token,
                            email=None  # Luôn dùng Bearer token (API Token), không dùng Global API Key
                        )
                        
                        # Gọi trực tiếp như logic cũ
                        result = get_domain_dns_records(cf, domain)
                        
                        if result.get("success"):
                            found = True
                            ok += 1
                            records = result.get("records", [])
                            self._enqueue("log", f"[OK] {domain} - {len(records)} records (Account: {account_num}):")
                            if records:
                                for record in records:
                                    rec_type = record.get("type", "")
                                    name = record.get("name", "")
                                    content = record.get("content", "")
                                    proxied = record.get("proxied", False)
                                    ttl = record.get("ttl", "")
                                    proxy_str = " (proxied)" if proxied else ""
                                    self._enqueue("log", f"  {rec_type:6} {name:30} -> {content} TTL:{ttl}{proxy_str}")
                            else:
                                self._enqueue("log", "  (No DNS records found)")
                            break  # Tìm thấy rồi, không cần thử account khác
                        else:
                            # Log lỗi nhưng tiếp tục thử account khác
                            error_msg = result.get("message", "Unknown error")
                            self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                    except Exception as e:
                        # Log exception và tiếp tục thử account khác
                        self._enqueue("log", f"  Tài khoản {account_num}: Exception - {str(e)}")
                        continue
                
                if not found:
                    fail += 1
                    self._enqueue("log", f"[NOT FOUND] {domain} | Không tìm thấy trong cả 2 tài khoản")

            self._enqueue("log", f"\nTổng kết: Thành công={ok} | Thất bại={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_view_ns(self):
        text = self.txt_domains_view_dns.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang lấy Name Servers cho {len(parsed.valid)} domain(s) (tìm trong cả 2 tài khoản)...")
            self._enqueue("log", "\n== View Name Servers (Tự động tìm trong cả 2 tài khoản) ==")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            ok = 0
            fail = 0
            
            # Thử logic đơn giản: gọi trực tiếp get_domain_ns cho cả 2 accounts
            # (giống logic cũ nhưng thử cả 2 accounts)
            for domain in parsed.valid:
                self._enqueue("log", f"\n[{domain}] Đang tìm trong cả 2 tài khoản...")
                found = False
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        self._enqueue("log", f"  Tài khoản {account_num}: Token trống, bỏ qua")
                        continue
                    
                    try:
                        self._enqueue("log", f"  Tài khoản {account_num}: Đang thử...")
                        # Tạo CloudflareAPI instance đơn giản (không cache)
                        # Không truyền email để dùng Bearer token (API Token)
                        # Nếu cần Global API Key thì sẽ truyền email
                        cf = CloudflareAPI(
                            api_token=token,
                            email=None  # Luôn dùng Bearer token (API Token), không dùng Global API Key
                        )
                        
                        # Gọi trực tiếp như logic cũ
                        result = get_domain_ns(cf, domain)
                        
                        if result.get("success"):
                            found = True
                            ok += 1
                            ns_list = result.get("name_servers", [])
                            self._enqueue("log", f"[OK] {domain} - {len(ns_list)} name servers (Account: {account_num}):")
                            if ns_list:
                                for ns in ns_list:
                                    self._enqueue("log", f"  NS: {ns}")
                            else:
                                self._enqueue("log", "  (No name servers found)")
                            break  # Tìm thấy rồi, không cần thử account khác
                        else:
                            # Log lỗi nhưng tiếp tục thử account khác
                            error_msg = result.get("message", "Unknown error")
                            self._enqueue("log", f"  Tài khoản {account_num}: {error_msg}")
                    except Exception as e:
                        # Log exception và tiếp tục thử account khác
                        self._enqueue("log", f"  Tài khoản {account_num}: Exception - {str(e)}")
                        continue
                
                if not found:
                    fail += 1
                    self._enqueue("log", f"[NOT FOUND] {domain} | Không tìm thấy trong cả 2 tài khoản")

            self._enqueue("log", f"\nTổng kết: Thành công={ok} | Thất bại={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_check_status(self):
        """Kiểm tra trạng thái domain (active, pending, ...) trong cả 2 tài khoản."""
        text = self.txt_domains_check_status.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang kiểm tra trạng thái {len(parsed.valid)} domain(s)...")
            self._enqueue("log", "\n== Check trạng thái domain (Tự động tìm trong cả 2 tài khoản) ==")
            self._enqueue("log", f"Domains: {', '.join(parsed.valid)}")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            ok = 0
            fail = 0

            for domain in parsed.valid:
                self._enqueue("log", f"\n[{domain}] Đang tìm trong cả 2 tài khoản...")
                found = False
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        continue
                    try:
                        self._enqueue("log", f"  Tài khoản {account_num}: Đang thử...")
                        cf = CloudflareAPI(api_token=token, email=None)
                        result = get_domain_status(cf, domain)
                        if result.get("success"):
                            found = True
                            ok += 1
                            status = result.get("status", "unknown")
                            ns_list = result.get("name_servers", [])
                            # Hiển thị trạng thái rõ ràng: active = đang hoạt động, pending = chờ kích hoạt, ...
                            status_label = {
                                "active": "✅ Active (đang hoạt động)",
                                "pending": "⏳ Pending (chờ trỏ NS)",
                                "initializing": "🔄 Initializing",
                                "moved": "📤 Moved",
                                "deleted": "❌ Deleted",
                                "deactivated": "⚠️ Deactivated",
                            }.get(status, f"📌 {status}")
                            self._enqueue("log", f"[OK] {domain} (Account: {account_num}) | Trạng thái: {status_label}")
                            if ns_list:
                                for ns in ns_list:
                                    self._enqueue("log", f"  NS: {ns}")
                            break
                        else:
                            self._enqueue("log", f"  Tài khoản {account_num}: {result.get('message', 'Unknown error')}")
                    except Exception as e:
                        self._enqueue("log", f"  Tài khoản {account_num}: Exception - {str(e)}")

                if not found:
                    fail += 1
                    self._enqueue("log", f"[NOT FOUND] {domain} | Không tìm thấy trong cả 2 tài khoản")

            self._enqueue("log", f"\nTổng kết: Thành công={ok} | Thất bại={fail}")
            self._enqueue("status", f"Xong: OK={ok} FAIL={fail}")
            self._enqueue("done", True)

        self._run_worker(work)

    def _run_list_all_domains(self):
        def work():
            self._enqueue("log", "\n== List all domains (2 tài khoản) ==")
            self._enqueue("status", "Đang lấy danh sách domains (2 tài khoản)...")

            zones_by_account: Dict[int, List[str]] = {1: [], 2: []}
            errors_by_account: Dict[int, str] = {}

            for account_num in [1, 2]:
                token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                if not token:
                    errors_by_account[account_num] = "Token trống"
                    continue

                try:
                    cf = self._get_cf(account_num)
                    zones = cf.get_zones()
                    names = []
                    for z in zones or []:
                        n = (z.get("name") or "").strip()
                        if n:
                            names.append(n)
                    zones_by_account[account_num] = sorted(set(names), key=str.lower)
                except Exception as e:
                    errors_by_account[account_num] = str(e)

            # Build text list
            lines: List[str] = []
            total_unique: set[str] = set()
            for account_num in [1, 2]:
                if account_num in errors_by_account:
                    lines.append(f"Tài khoản {account_num}: ❌ {errors_by_account[account_num]}")
                    lines.append("")
                    continue

                domains = zones_by_account.get(account_num, [])
                lines.append(f"Tài khoản {account_num}: {len(domains)} domain(s)")
                for d in domains:
                    lines.append(d)
                    total_unique.add(d.lower())
                lines.append("")

            lines.append(f"Tổng unique (2 TK): {len(total_unique)}")
            text_out = "\n".join(lines).rstrip() + "\n"

            # Show in tab + log summary
            self._enqueue("domains_list", text_out)
            self._enqueue("log", f"✅ Done: TK1={len(zones_by_account.get(1, []))} | TK2={len(zones_by_account.get(2, []))} | Unique={len(total_unique)}")
            self._enqueue("status", "Xong: Đã lấy danh sách domains")
            self._enqueue("done", True)

        self._run_worker(work)

    def _copy_all_domains_to_clipboard(self):
        text = self._get_text_content(self.txt_domains_all) if hasattr(self, "txt_domains_all") else ""
        if not text:
            Messagebox.show_warning("Chưa có danh sách để copy. Hãy bấm 'Lấy danh sách' trước.", title="Thông báo")
            return
        self._copy_to_clipboard(text)
        Messagebox.show_info("Đã copy danh sách domain vào clipboard.", title="OK")

    def _fill_view_dns_from_all_domains(self):
        text = self._get_text_content(self.txt_domains_all) if hasattr(self, "txt_domains_all") else ""
        if not text:
            Messagebox.show_warning("Chưa có danh sách để đưa vào. Hãy bấm 'Lấy danh sách' trước.", title="Thông báo")
            return

        # Lọc bỏ các dòng tiêu đề, chỉ giữ dòng giống domain
        lines = []
        for line in (text.splitlines() or []):
            s = (line or "").strip()
            if not s:
                continue
            if s.lower().startswith("tài khoản") or s.lower().startswith("tổng unique"):
                continue
            if "❌" in s or ":" in s and s.lower().startswith("tài khoản"):
                continue
            lines.append(s)

        if not lines:
            Messagebox.show_warning("Không tìm thấy domain hợp lệ trong danh sách.", title="Thông báo")
            return

        self.txt_domains_view_dns.delete("1.0", END)
        self.txt_domains_view_dns.insert(END, "\n".join(lines) + "\n")
        self._enqueue("log", f"Đã đưa {len(lines)} domain vào ô View DNS.")

    def _run_worker(self, fn):
        if self._worker and self._worker.is_alive():
            Messagebox.show_warning("Đang có tác vụ chạy. Vui lòng chờ xong.", title="Đang chạy")
            return
        self._start_work()
        self._worker = threading.Thread(target=fn, daemon=True)
        self._worker.start()

    def _run_get_ssl(self):
        text = self.txt_domains_ssl.get("1.0", END)
        parsed = parse_domains_input(text)
        if not parsed.valid:
            Messagebox.show_error("Không có domain hợp lệ.", title="Lỗi")
            return

        def work():
            self._enqueue("status", f"Đang tạo Origin SSL cho {len(parsed.valid)} domain(s)...")
            self._enqueue("log", "\n== Create Origin Certificate + Private Key ==")
            if parsed.invalid:
                self._enqueue("log", f"Skip invalid: {', '.join(parsed.invalid)}")

            results: List[Dict[str, Any]] = []
            ok = 0
            fail = 0

            for domain in parsed.valid:
                hostnames = [domain, f"*.{domain}"]
                success = False
                last_error = "Không tạo được Origin SSL"
                candidate_accounts: List[int] = []
                probe_errors: Dict[int, str] = {}

                # Ưu tiên account thực sự chứa zone này
                for account_num in [1, 2]:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    if not token:
                        continue
                    try:
                        cf_probe = CloudflareAPI(api_token=token, email=None)
                        zone_id = cf_probe.get_zone_id(domain)
                        if zone_id:
                            candidate_accounts.append(account_num)
                    except Exception:
                        probe_errors[account_num] = "Không đọc được zone (token/permission/API)"
                        continue

                # Nếu không probe được zone thì vẫn thử gọi API để lấy lỗi thật
                if not candidate_accounts:
                    candidate_accounts = [
                        n for n in [1, 2]
                        if (self.var_token_1.get().strip() if n == 1 else self.var_token_2.get().strip())
                    ]
                    if not candidate_accounts:
                        fail += 1
                        last_error = "Không có API token hợp lệ ở cả 2 tài khoản."
                        results.append({"domain": domain, "success": False, "error": last_error})
                        self._enqueue("log", f"[FAIL] {domain} | {last_error}")
                        continue

                for account_num in candidate_accounts:
                    token = self.var_token_1.get().strip() if account_num == 1 else self.var_token_2.get().strip()
                    try:
                        self._enqueue("log", f"  Account {account_num}: Đang tạo Origin SSL...")
                        cf = CloudflareAPI(api_token=token, email=None)
                        res = cf.create_origin_certificate(
                            hostnames=hostnames,
                            request_type="origin-rsa",
                            requested_validity=5475,
                        )
                        if res.get("success"):
                            success = True
                            ok += 1
                            results.append(
                                {
                                    "domain": domain,
                                    "success": True,
                                    "account": account_num,
                                    "certificate": res.get("certificate", ""),
                                    "private_key": res.get("private_key", ""),
                                    "expires_on": res.get("expires_on", ""),
                                }
                            )
                            self._enqueue(
                                "log",
                                f"[OK] {domain} | Tạo Origin Certificate thành công (Account: {account_num})",
                            )
                            break

                        # Fallback: nếu wildcard bị từ chối, thử chỉ domain gốc
                        err_msg = (res.get("message") or "").lower()
                        wildcard_invalid = "failed to validate requested hostname" in err_msg and f"*.{domain}" in err_msg
                        if wildcard_invalid:
                            retry_res = cf.create_origin_certificate(
                                hostnames=[domain],
                                request_type="origin-rsa",
                                requested_validity=5475,
                            )
                            if retry_res.get("success"):
                                success = True
                                ok += 1
                                results.append(
                                    {
                                        "domain": domain,
                                        "success": True,
                                        "account": account_num,
                                        "certificate": retry_res.get("certificate", ""),
                                        "private_key": retry_res.get("private_key", ""),
                                        "expires_on": retry_res.get("expires_on", ""),
                                    }
                                )
                                self._enqueue(
                                    "log",
                                    f"[OK] {domain} | Wildcard bị từ chối, đã tạo cert cho domain gốc (Account: {account_num})",
                                )
                                break
                            last_error = retry_res.get("message", res.get("message", last_error))
                            continue

                        last_error = res.get("message", last_error)
                        self._enqueue("log", f"  Account {account_num}: {last_error}")
                    except Exception as e:
                        last_error = str(e)
                        self._enqueue("log", f"  Account {account_num}: Exception - {last_error}")
                if not success:
                    fail += 1
                    if probe_errors:
                        probe_note = " | ".join([f"Account {k}: {v}" for k, v in probe_errors.items()])
                        last_error = f"{last_error} | Probe: {probe_note}"
                    results.append({"domain": domain, "success": False, "error": last_error})
                    self._enqueue("log", f"[FAIL] {domain} | {last_error}")

            self._enqueue("status", f"Xong Origin SSL: OK={ok} FAIL={fail}")
            self._enqueue("log", f"Tổng kết Origin SSL: Thành công={ok} | Thất bại={fail}")
            self._enqueue("done", True)
            self.after(0, lambda: self._render_ssl_results(results))

        self._run_worker(work)

    def _copy_text(self, text: str, ok_message: str):
        if not text:
            Messagebox.show_warning("Dữ liệu trống, không thể copy.", title="Thông báo")
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        Messagebox.show_info(ok_message, title="OK")

    def _render_ssl_results(self, results: List[Dict[str, Any]]):
        self._origin_ssl_results = results
        for child in self.frm_ssl_result.winfo_children():
            child.destroy()

        if not results:
            ttk.Label(self.frm_ssl_result, text="Chưa có kết quả.", foreground="#6c757d").pack(anchor="w")
            return

        for item in results:
            row = ttk.Frame(self.frm_ssl_result)
            row.pack(fill=X, pady=4)

            domain = item.get("domain", "")
            ttk.Label(row, text=domain, width=28, font=("Segoe UI", 10, "bold")).pack(side=LEFT)

            if item.get("success"):
                cert_text = item.get("certificate", "")
                key_text = item.get("private_key", "")
                account = item.get("account", "")
                expires_on = item.get("expires_on", "")

                ttk.Button(
                    row,
                    text="Copy Origin Certificate",
                    bootstyle="secondary",
                    command=lambda value=cert_text: self._copy_text(value, "Đã copy Origin Certificate."),
                ).pack(side=LEFT, padx=(0, 8))
                ttk.Button(
                    row,
                    text="Copy Private Key",
                    bootstyle="warning",
                    command=lambda value=key_text: self._copy_text(value, "Đã copy Private Key."),
                ).pack(side=LEFT, padx=(0, 8))
                ttk.Label(
                    row,
                    text=f"Account: {account} | Expires: {expires_on}",
                    foreground="#198754",
                ).pack(side=LEFT)
            else:
                ttk.Label(row, text=f"Lỗi: {item.get('error', 'Unknown error')}", foreground="#dc3545").pack(side=LEFT)


if __name__ == "__main__":
    app = App()
    app.mainloop()


