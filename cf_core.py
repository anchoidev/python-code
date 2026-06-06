#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Core logic for Cloudflare tool (no UI / no input()).
Used by both CLI (`add_cf.py`) and GUI (`cf_app.py`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import re
import requests
from datetime import datetime, timedelta

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    HAS_CRYPTOGRAPHY = True
except Exception:
    HAS_CRYPTOGRAPHY = False


@dataclass
class DomainParseResult:
    valid: List[str]
    invalid: List[str]


def parse_domains_input(input_text: str) -> DomainParseResult:
    """
    Parse domains from:
    - comma separated: a.com, b.com
    - semicolon separated: a.com; b.com
    - newline separated
    Returns valid/invalid lists (basic validation).
    """
    text = (input_text or "").strip()
    if not text:
        return DomainParseResult(valid=[], invalid=[])

    # Split by newlines first, then by comma/semicolon within each line
    parts: List[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if "," in line:
            parts.extend([p.strip() for p in line.split(",")])
        elif ";" in line:
            parts.extend([p.strip() for p in line.split(";")])
        else:
            parts.append(line)

    valid: List[str] = []
    invalid: List[str] = []

    for domain in parts:
        d = domain.strip()
        if not d:
            continue

        # normalize
        d = d.replace("http://", "").replace("https://", "").strip()
        d = d.split("/")[0].strip()
        if d.lower().startswith("www."):
            d = d[4:]

        # basic validation
        if "." not in d or len(d) <= 3:
            invalid.append(domain)
            continue
        if not all(c.isalnum() or c in ".-" for c in d):
            invalid.append(domain)
            continue
        valid.append(d.lower())

    # de-dup while preserving order
    seen = set()
    uniq_valid: List[str] = []
    for d in valid:
        if d in seen:
            continue
        seen.add(d)
        uniq_valid.append(d)

    return DomainParseResult(valid=uniq_valid, invalid=invalid)


def is_ipv4(ip: str) -> bool:
    ip = (ip or "").strip()
    if not re.match(r"^(\d{1,3}\.){3}\d{1,3}$", ip):
        return False
    try:
        nums = [int(x) for x in ip.split(".")]
        return all(0 <= n <= 255 for n in nums)
    except Exception:
        return False


class CloudflareAPI:
    """Cloudflare API Client."""

    def __init__(self, api_token: str, email: str | None = None):
        self.api_token = api_token
        self.email = email
        self.base_url = "https://api.cloudflare.com/client/v4"

        if email:
            self.headers = {
                "X-Auth-Email": email,
                "X-Auth-Key": api_token,
                "Content-Type": "application/json",
            }
        else:
            self.headers = {
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            }

    @staticmethod
    def _normalize_domain(domain: str) -> str:
        # Normalize input để tránh mismatch do khoảng trắng / dấu chấm cuối
        return (domain or "").strip().lower().rstrip(".")

    def test_connection(self) -> bool:
        """Test connection với Cloudflare API"""
        try:
            # Thử endpoint verify token trước
            response = requests.get(
                f"{self.base_url}/user/tokens/verify",
                headers=self.headers,
                timeout=10,
            )
            if response.status_code == 200:
                return True
            
            # Nếu verify token fail, thử endpoint zones (có thể token không có quyền verify nhưng có quyền zones)
            response = requests.get(
                f"{self.base_url}/zones",
                headers=self.headers,
                params={"per_page": 1},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    return True
            
            return False
        except requests.exceptions.RequestException as e:
            # Log lỗi nhưng không raise
            return False
        except Exception as e:
            return False

    def get_zones(self) -> list:
        """Lấy tất cả zones với pagination"""
        all_zones = []
        page = 1

        while True:
            try:
                params = {"page": page, "per_page": 50}  # Lấy tối đa 50 zones mỗi trang
                response = requests.get(
                    f"{self.base_url}/zones",
                    headers=self.headers,
                    params=params,
                    timeout=10,
                )
                
                # Log response nếu có lỗi
                if response.status_code != 200:
                    try:
                        error_data = response.json()
                        errors = error_data.get("errors", [])
                        error_messages = [err.get("message", "Unknown error") for err in errors]
                        error_code = errors[0].get("code", "") if errors else ""
                        raise Exception(f"HTTP {response.status_code}: {', '.join(error_messages)} (code: {error_code})")
                    except:
                        raise Exception(f"HTTP {response.status_code}: {response.text[:200]}")
                
                response.raise_for_status()
                data = response.json()

                if data.get("success"):
                    zones = data.get("result", [])
                    all_zones.extend(zones)

                    # Kiểm tra còn trang tiếp theo không
                    result_info = data.get("result_info", {})
                    total_pages = result_info.get("total_pages", 1)
                    if page >= total_pages:
                        break

                    page += 1
                else:
                    # Log lỗi từ API
                    errors = data.get("errors", [])
                    error_messages = [err.get("message", "Unknown error") for err in errors]
                    error_codes = [str(err.get("code", "")) for err in errors]
                    raise Exception(f"API returned success=False: {', '.join(error_messages)} (codes: {', '.join(error_codes)})")

            except requests.exceptions.RequestException as e:
                # Thử lấy response body nếu có
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        error_data = e.response.json()
                        errors = error_data.get("errors", [])
                        error_messages = [err.get("message", "Unknown error") for err in errors]
                        error_code = errors[0].get("code", "") if errors else ""
                        raise Exception(f"Request error (HTTP {e.response.status_code}): {', '.join(error_messages)} (code: {error_code})")
                    except:
                        raise Exception(f"Request error: {str(e)}")
                raise Exception(f"Request error: {str(e)}")
            except Exception as e:
                raise Exception(f"Error getting zones: {str(e)}")

        return all_zones

    def get_zone_id(self, domain: str) -> Optional[str]:
        """
        Lấy zone_id theo domain.

        Lưu ý: Không dùng get_zones() full list vì dễ gặp pagination/rate-limit
        và trước đây các lỗi API bị nuốt dẫn tới báo sai "not found".
        """
        domain_norm = self._normalize_domain(domain)
        if not domain_norm:
            return None

        url = f"{self.base_url}/zones"
        params = {"name": domain_norm, "per_page": 1}
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            if response.status_code != 200:
                try:
                    error_data = response.json()
                    errors = error_data.get("errors", [])
                    error_messages = [err.get("message", "Unknown error") for err in errors]
                    error_code = errors[0].get("code", "") if errors else ""
                    raise Exception(
                        f"HTTP {response.status_code}: {', '.join(error_messages)} (code: {error_code})"
                    )
                except Exception:
                    raise Exception(f"HTTP {response.status_code}: {response.text[:200]}")

            data = response.json()
            if not data.get("success"):
                errors = data.get("errors", [])
                error_messages = [err.get("message", "Unknown error") for err in errors]
                error_codes = [str(err.get("code", "")) for err in errors]
                raise Exception(
                    f"API returned success=False: {', '.join(error_messages)} (codes: {', '.join(error_codes)})"
                )

            result = data.get("result") or []
            if not result:
                return None
            return result[0].get("id")
        except requests.exceptions.RequestException as e:
            # Đẩy lỗi lên để UI log đúng (không bị hiểu nhầm là "not found")
            raise Exception(f"Request error while looking up zone '{domain_norm}': {str(e)}")

    def add_domain(self, domain: str, account_id: Optional[str] = None) -> Dict[str, Any]:
        url = f"{self.base_url}/zones"
        payload: Dict[str, Any] = {"name": domain, "jump_start": True}
        if account_id:
            payload["account"] = {"id": account_id}

        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=30,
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
                    "message": f"OK: added '{domain}'",
                }
            errors = result.get("errors", [])
            error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
            return {"success": False, "message": error_msg}
        except requests.exceptions.RequestException as e:
            return {"success": False, "message": str(e)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def create_origin_certificate(
        self,
        hostnames: List[str],
        request_type: str = "origin-rsa",
        requested_validity: int = 5475,
    ) -> Dict[str, Any]:
        """
        Tạo Cloudflare Origin CA certificate + private key (PEM).
        API: POST /certificates
        """
        if not HAS_CRYPTOGRAPHY:
            return {
                "success": False,
                "message": "Thiếu package 'cryptography'. Cài bằng: pip install cryptography",
            }

        if not hostnames:
            return {"success": False, "message": "Danh sách hostnames trống"}

        primary_cn = hostnames[0]
        try:
            private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            private_key_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            ).decode("utf-8")

            csr_builder = x509.CertificateSigningRequestBuilder().subject_name(
                x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, primary_cn)])
            )
            san_hosts = [x509.DNSName(h) for h in hostnames]
            csr_builder = csr_builder.add_extension(
                x509.SubjectAlternativeName(san_hosts),
                critical=False,
            )
            csr = csr_builder.sign(private_key, hashes.SHA256())
            csr_pem = csr.public_bytes(serialization.Encoding.PEM).decode("utf-8")
        except Exception as e:
            return {"success": False, "message": f"Lỗi tạo private key/CSR: {str(e)}"}

        url = f"{self.base_url}/certificates"
        payload: Dict[str, Any] = {
            "csr": csr_pem,
            "hostnames": hostnames,
            "request_type": request_type,
            "requested_validity": requested_validity,
        }
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            result = response.json()
            if result.get("success"):
                cert_data = result.get("result", {}) or {}
                return {
                    "success": True,
                    "id": cert_data.get("id"),
                    "certificate": cert_data.get("certificate", ""),
                    "private_key": private_key_pem,
                    "csr": csr_pem,
                    "expires_on": cert_data.get("expires_on"),
                    "hostnames": cert_data.get("hostnames", hostnames),
                    "request_type": cert_data.get("request_type", request_type),
                    "requested_validity": cert_data.get("requested_validity", requested_validity),
                    "message": "Tạo Origin Certificate thành công",
                }
            errors = result.get("errors", [])
            error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
            return {"success": False, "message": error_msg or "Tạo Origin Certificate thất bại"}
        except requests.exceptions.RequestException as e:
            return {"success": False, "message": str(e)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_dns_records(self, zone_id: str, record_type: str | None = None) -> list:
        try:
            url = f"{self.base_url}/zones/{zone_id}/dns_records"
            params: Dict[str, Any] = {}
            if record_type:
                params["type"] = record_type
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            if data.get("success"):
                return data.get("result", [])
            return []
        except Exception:
            return []

    def create_dns_record(
        self,
        zone_id: str,
        record_type: str,
        name: str,
        content: str,
        proxied: bool = True,
        ttl: int = 1,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/zones/{zone_id}/dns_records"
        payload = {
            "type": record_type,
            "name": name,
            "content": content,
            "ttl": ttl,
            "proxied": proxied,
        }
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            result = response.json()
            if result.get("success"):
                return {"success": True, "record": result.get("result", {}), "message": "OK"}
            errors = result.get("errors", [])
            error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
            return {"success": False, "message": error_msg}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def update_dns_record(
        self,
        zone_id: str,
        record_id: str,
        record_type: str,
        name: str,
        content: str,
        proxied: bool = True,
        ttl: int = 1,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}/zones/{zone_id}/dns_records/{record_id}"
        payload = {
            "type": record_type,
            "name": name,
            "content": content,
            "ttl": ttl,
            "proxied": proxied,
        }
        try:
            response = requests.put(url, headers=self.headers, json=payload, timeout=30)
            result = response.json()
            if result.get("success"):
                return {"success": True, "record": result.get("result", {}), "message": "OK"}
            errors = result.get("errors", [])
            error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
            return {"success": False, "message": error_msg}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def setup_dns_for_domain(self, domain: str, vps_ip: str, proxied: bool = True) -> Dict[str, Any]:
        zone_id = self.get_zone_id(domain)
        if not zone_id:
            return {"success": False, "message": f"Domain '{domain}' not found in Cloudflare", "domain": domain}

        existing_records = self.get_dns_records(zone_id)
        existing_a = None
        existing_cname = None
        for record in existing_records:
            # root A record uses name == domain
            if record.get("type") == "A" and record.get("name") == domain:
                existing_a = record
            if record.get("type") == "CNAME" and record.get("name") == f"www.{domain}":
                existing_cname = record

        if existing_a:
            a_res = self.update_dns_record(zone_id, existing_a["id"], "A", domain, vps_ip, proxied)
        else:
            a_res = self.create_dns_record(zone_id, "A", domain, vps_ip, proxied)

        if existing_cname:
            c_res = self.update_dns_record(zone_id, existing_cname["id"], "CNAME", f"www.{domain}", domain, proxied)
        else:
            c_res = self.create_dns_record(zone_id, "CNAME", f"www.{domain}", domain, proxied)

        ok = bool(a_res.get("success") and c_res.get("success"))
        return {
            "success": ok,
            "domain": domain,
            "zone_id": zone_id,
            "a_record": a_res,
            "cname_record": c_res,
            "message": "OK" if ok else f"A: {a_res.get('message')} | CNAME: {c_res.get('message')}",
        }

    def get_page_rules(self, zone_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách page rules của zone"""
        try:
            url = f"{self.base_url}/zones/{zone_id}/pagerules"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            if data.get("success"):
                return data.get("result", [])
            return []
        except Exception:
            return []

    def delete_page_rule(self, zone_id: str, rule_id: str) -> bool:
        """Xóa page rule"""
        try:
            url = f"{self.base_url}/zones/{zone_id}/pagerules/{rule_id}"
            response = requests.delete(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            result = response.json()
            return result.get("success", False)
        except Exception:
            return False

    def delete_redirect_rules(self, domain: str) -> Dict[str, Any]:
        """
        Xóa redirect rules (forwarding_url) cho root + www của domain.

        Rule pattern được app tạo là:
        - {domain}/*
        - www.{domain}/*
        """
        domain_norm = self._normalize_domain(domain)
        zone_id = self.get_zone_id(domain_norm)
        if not zone_id:
            return {
                "success": False,
                "domain": domain_norm,
                "message": f"Domain '{domain_norm}' not found in Cloudflare",
            }

        rules = self.get_page_rules(zone_id)
        if not rules:
            return {
                "success": True,
                "domain": domain_norm,
                "zone_id": zone_id,
                "deleted": 0,
                "message": f"Không có redirect rules để xóa cho {domain_norm}",
            }

        targets_to_delete = {f"{domain_norm}/*", f"www.{domain_norm}/*"}
        deleted = 0
        attempted = 0

        for rule in rules:
            actions = rule.get("actions", []) or []
            has_forwarding = any(action.get("id") == "forwarding_url" for action in actions)
            if not has_forwarding:
                continue

            matched = False
            for target in (rule.get("targets", []) or []):
                constraint_value = (target.get("constraint", {}) or {}).get("value", "")
                if target.get("target") == "url" and constraint_value in targets_to_delete:
                    matched = True
                    break

            if not matched:
                continue

            attempted += 1
            rule_id = rule.get("id")
            if rule_id and self.delete_page_rule(zone_id, rule_id):
                deleted += 1

        if attempted == 0:
            return {
                "success": True,
                "domain": domain_norm,
                "zone_id": zone_id,
                "deleted": 0,
                "message": f"Không tìm thấy redirect rules (root/www) để xóa cho {domain_norm}",
            }

        ok = deleted == attempted
        return {
            "success": ok,
            "domain": domain_norm,
            "zone_id": zone_id,
            "deleted": deleted,
            "attempted": attempted,
            "message": f"Đã xóa {deleted}/{attempted} redirect rules cho {domain_norm}",
        }

    def update_page_rule(self, zone_id: str, rule_id: str, target_url: str, status_code: int = 301) -> Dict[str, Any]:
        """Cập nhật page rule hiện có"""
        url = f"{self.base_url}/zones/{zone_id}/pagerules/{rule_id}"

        payload = {
            "actions": [
                {
                    "id": "forwarding_url",
                    "value": {
                        "url": f"{target_url}/$1",
                        "status_code": 301
                    }
                }
            ],
            "status": "active"
        }

        try:
            response = requests.patch(url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            if result.get("success"):
                return {
                    "success": True,
                    "rule": result.get("result", {}),
                    "message": f"Cập nhật redirect rule thành công ({status_code} -> {target_url})",
                }
            errors = result.get("errors", [])
            error_msg = "; ".join([err.get("message", "Unknown error") for err in errors])
            return {"success": False, "message": error_msg}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def create_redirect_rule(
        self,
        zone_id: str,
        target_url: str,
        status_code: int = 301,
        description: str = "",
    ) -> Dict[str, Any]:
        """
        Tạo Redirect Rule 301 sử dụng Page Rules API

        Args:
            zone_id: Zone ID của domain
            target_url: URL đích (có thể chỉ domain như globalstore.example.net, sẽ tự động thêm https://)
            status_code: HTTP status code (301 hoặc 302)
            description: Mô tả rule (không sử dụng trong Page Rules)

        Returns:
            Dict chứa kết quả
        """
        # Đảm bảo target_url có https:// (nếu chưa có sẽ tự động thêm)
        if not target_url.startswith("http://") and not target_url.startswith("https://"):
            target_url = f"https://{target_url}"

        # Lấy domain name từ zone_id để tạo pattern
        domain = self.get_domain_from_zone_id(zone_id)
        if not domain:
            return {
                "success": False,
                "message": "Không thể lấy domain name từ zone_id",
            }

        # Kiểm tra và xóa các redirect rules cũ (cho cả root domain và www)
        existing_rules = self.get_page_rules(zone_id)
        deleted_count = 0

        for rule in existing_rules:
            targets = rule.get("targets", [])
            for target in targets:
                constraint_value = target.get("constraint", {}).get("value", "")
                # Kiểm tra xem có phải là redirect rule không (có forwarding_url action)
                actions = rule.get("actions", [])
                has_forwarding = any(action.get("id") == "forwarding_url" for action in actions)

                if (target.get("target") == "url" and has_forwarding and
                    (constraint_value == f"{domain}/*" or constraint_value == f"www.{domain}/*")):
                    # Đây là redirect rule cũ, xóa nó
                    if self.delete_page_rule(zone_id, rule["id"]):
                        deleted_count += 1

        url = f"{self.base_url}/zones/{zone_id}/pagerules"

        # Tạo rule cho root domain (iqam.sa.com/*)
        payload_root = {
            "targets": [
                {
                    "target": "url",
                    "constraint": {
                        "operator": "matches",
                        "value": f"{domain}/*"  # Match tất cả URLs của root domain
                    }
                }
            ],
            "actions": [
                {
                    "id": "forwarding_url",
                    "value": {
                        "url": f"{target_url}/$1",  # $1 là wildcard capture từ pattern /*
                        "status_code": 301
                    }
                }
            ],
            "priority": 1,  # Độ ưu tiên cao nhất
            "status": "active"
        }

        # Tạo rule cho www subdomain (www.iqam.sa.com/*)
        payload_www = {
            "targets": [
                {
                    "target": "url",
                    "constraint": {
                        "operator": "matches",
                        "value": f"www.{domain}/*"  # Match tất cả URLs của www subdomain
                    }
                }
            ],
            "actions": [
                {
                    "id": "forwarding_url",
                    "value": {
                        "url": f"{target_url}/$1",  # $1 là wildcard capture từ pattern /*
                        "status_code": 301
                    }
                }
            ],
            "priority": 2,  # Độ ưu tiên cao hơn cho www (để tránh conflict)
            "status": "active"
        }

        # Tạo rule cho root domain trước
        try:
            response = requests.post(url, headers=self.headers, json=payload_root, timeout=30)
            response.raise_for_status()
            result_root = response.json()
        except Exception as e:
            return {"success": False, "message": f"Lỗi tạo rule cho root domain: {str(e)}"}

        # Tạo rule cho www subdomain
        try:
            response = requests.post(url, headers=self.headers, json=payload_www, timeout=30)
            response.raise_for_status()
            result_www = response.json()
        except Exception as e:
            # Nếu www rule thất bại, có thể bỏ qua hoặc thông báo
            return {
                "success": False,
                "message": f"Root domain rule thành công, nhưng www subdomain rule thất bại: {str(e)}. "
                          f"Root rule đã được tạo."
            }

        # Kiểm tra kết quả cả hai rules
        root_success = result_root.get("success", False)
        www_success = result_www.get("success", False)

        if root_success and www_success:
            message = f"Tạo redirect rules thành công cho {domain} và www.{domain} ({status_code} -> {target_url})"
            if deleted_count > 0:
                message += f" ({deleted_count} rules cũ đã được xóa)"
            return {
                "success": True,
                "rule_root": result_root.get("result", {}),
                "rule_www": result_www.get("result", {}),
                "message": message,
            }
        elif root_success:
            message = f"Tạo redirect rule thành công cho {domain} ({status_code} -> {target_url}). Rule cho www.{domain} thất bại."
            if deleted_count > 0:
                message += f" ({deleted_count} rules cũ đã được xóa)"
            return {
                "success": True,
                "rule_root": result_root.get("result", {}),
                "message": message,
            }
        else:
            errors_root = result_root.get("errors", [])
            error_msg = "; ".join([err.get("message", "Unknown error") for err in errors_root])
            return {"success": False, "message": f"Tạo redirect rules thất bại: {error_msg}"}

    def get_domain_from_zone_id(self, zone_id: str) -> Optional[str]:
        """Lấy domain name từ zone_id"""
        try:
            url = f"{self.base_url}/zones/{zone_id}"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            if data.get("success"):
                return (data.get("result") or {}).get("name")
            return None
        except Exception:
            return None

    def get_zone_status(self, domain: str) -> Dict[str, Any]:
        """
        Kiểm tra trạng thái zone/domain trên Cloudflare.
        Trạng thái: active, pending, initializing, moved, deleted, deactivated.
        """
        domain_norm = self._normalize_domain(domain)
        if not domain_norm:
            return {
                "success": False,
                "domain": domain,
                "message": "Domain không hợp lệ",
            }
        try:
            zone_id = self.get_zone_id(domain_norm)
            if not zone_id:
                return {
                    "success": False,
                    "domain": domain_norm,
                    "message": f"Domain '{domain_norm}' not found in Cloudflare",
                }
            url = f"{self.base_url}/zones/{zone_id}"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            if not data.get("success"):
                errors = data.get("errors", [])
                error_msg = "; ".join([e.get("message", "Unknown error") for e in errors])
                return {
                    "success": False,
                    "domain": domain_norm,
                    "message": error_msg,
                }
            result = data.get("result") or {}
            status = result.get("status", "unknown")
            name_servers = result.get("name_servers", [])
            return {
                "success": True,
                "domain": domain_norm,
                "zone_id": zone_id,
                "status": status,
                "name_servers": name_servers,
                "message": f"Status: {status}",
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "domain": domain_norm,
                "message": str(e),
            }
        except Exception as e:
            return {
                "success": False,
                "domain": domain_norm,
                "message": str(e),
            }

    def setup_redirect_301(self, domain: str, target_url: str) -> Dict[str, Any]:
        """
        Thiết lập Redirect Rule 301 cho domain
        
        Args:
            domain: Domain cần tạo redirect
            target_url: URL đích (có thể chỉ domain như globalstore.example.net, sẽ tự động thêm https://)
        
        Returns:
            Dict chứa kết quả
        """
        zone_id = self.get_zone_id(domain)
        if not zone_id:
            return {
                "success": False,
                "message": f"Domain '{domain}' not found in Cloudflare",
                "domain": domain,
            }

        result = self.create_redirect_rule(zone_id, target_url, status_code=301)
        result["domain"] = domain
        result["zone_id"] = zone_id
        return result


def batch_add_domains(cf: CloudflareAPI, domains: List[str]) -> List[Tuple[str, Dict[str, Any]]]:
    out: List[Tuple[str, Dict[str, Any]]] = []
    for d in domains:
        out.append((d, cf.add_domain(d)))
    return out


def batch_setup_dns(
    cf: CloudflareAPI,
    domains: List[str],
    vps_ip: str,
    proxied: bool = True,
) -> List[Tuple[str, Dict[str, Any]]]:
    out: List[Tuple[str, Dict[str, Any]]] = []
    for d in domains:
        out.append((d, cf.setup_dns_for_domain(d, vps_ip, proxied=proxied)))
    return out


def batch_setup_redirect_301(
    cf: CloudflareAPI,
    domains: List[str],
    target_url: str,
) -> List[Tuple[str, Dict[str, Any]]]:
    """Tạo redirect rule 301 cho nhiều domain cùng lúc"""
    out: List[Tuple[str, Dict[str, Any]]] = []
    for d in domains:
        out.append((d, cf.setup_redirect_301(d, target_url)))
    return out


def get_domain_dns_records(cf: CloudflareAPI, domain: str) -> Dict[str, Any]:
    """
    Lấy DNS records của domain từ Cloudflare

    Args:
        cf: CloudflareAPI instance
        domain: Domain name

    Returns:
        Dict chứa kết quả với success, records, zone_id, message
    """
    # Lấy tất cả zones để debug
    try:
        zones = cf.get_zones()
    except Exception as e:
        return {
            "success": False,
            "domain": domain,
            "message": f"Lỗi khi lấy danh sách zones: {str(e)}",
        }

    # Tìm zone khớp với domain
    matching_zones = []
    for zone in zones:
        zone_name = zone.get("name", "")
        zone_status = zone.get("status", "")
        zone_id = zone.get("id", "")

        if zone_name == domain:
            matching_zones.append({
                "id": zone_id,
                "name": zone_name,
                "status": zone_status,
                "type": zone.get("type", ""),
                "account": zone.get("account", {}).get("name", "")
            })

    if not matching_zones:
        # Không tìm thấy zone nào khớp
        zone_names = [z.get("name", "") for z in zones]
        return {
            "success": False,
            "domain": domain,
            "message": f"Domain '{domain}' không tìm thấy trong Cloudflare. "
                      f"Zones có thể truy cập: {', '.join(zone_names[:5])}{'...' if len(zone_names) > 5 else ''}",
            "available_zones": zone_names,
        }

    # Lấy zone đầu tiên (nếu có nhiều zone trùng tên, lấy cái đầu)
    zone_info = matching_zones[0]
    zone_id = zone_info["id"]
    zone_status = zone_info["status"]

    # Kiểm tra status của zone
    if zone_status not in ["active", "pending"]:
        return {
            "success": False,
            "domain": domain,
            "zone_id": zone_id,
            "zone_status": zone_status,
            "message": f"Zone '{domain}' có status '{zone_status}' (cần 'active' để xem DNS records)",
        }

    try:
        records = cf.get_dns_records(zone_id)
        return {
            "success": True,
            "domain": domain,
            "zone_id": zone_id,
            "zone_status": zone_status,
            "records": records,
            "message": f"Found {len(records)} DNS records",
        }
    except Exception as e:
        return {
            "success": False,
            "domain": domain,
            "zone_id": zone_id,
            "zone_status": zone_status,
            "message": f"Lỗi khi lấy DNS records: {str(e)}",
        }


def get_domain_ns(cf: CloudflareAPI, domain: str) -> Dict[str, Any]:
    """
    Lấy Name Servers của domain từ Cloudflare

    Args:
        cf: CloudflareAPI instance
        domain: Domain name

    Returns:
        Dict chứa kết quả với success, name_servers, message
    """
    # Lấy tất cả zones để debug
    try:
        zones = cf.get_zones()
    except Exception as e:
        return {
            "success": False,
            "domain": domain,
            "message": f"Lỗi khi lấy danh sách zones: {str(e)}",
        }

    # Tìm zone khớp với domain
    matching_zones = []
    for zone in zones:
        zone_name = zone.get("name", "")
        zone_status = zone.get("status", "")
        zone_id = zone.get("id", "")

        if zone_name == domain:
            matching_zones.append({
                "id": zone_id,
                "name": zone_name,
                "status": zone_status,
                "type": zone.get("type", ""),
                "account": zone.get("account", {}).get("name", ""),
                "name_servers": zone.get("name_servers", [])
            })

    if not matching_zones:
        # Không tìm thấy zone nào khớp
        zone_names = [z.get("name", "") for z in zones]
        return {
            "success": False,
            "domain": domain,
            "message": f"Domain '{domain}' không tìm thấy trong Cloudflare. "
                      f"Zones có thể truy cập: {', '.join(zone_names[:5])}{'...' if len(zone_names) > 5 else ''}",
            "available_zones": zone_names,
        }

    # Lấy zone đầu tiên (nếu có nhiều zone trùng tên, lấy cái đầu)
    zone_info = matching_zones[0]
    zone_id = zone_info["id"]
    zone_status = zone_info["status"]
    name_servers = zone_info["name_servers"]

    return {
        "success": True,
        "domain": domain,
        "zone_id": zone_id,
        "zone_status": zone_status,
        "name_servers": name_servers,
        "message": f"Found {len(name_servers)} name servers",
    }


def batch_get_dns_records(cf: CloudflareAPI, domains: List[str]) -> List[Tuple[str, Dict[str, Any]]]:
    """
    Lấy DNS records cho nhiều domain cùng lúc

    Args:
        cf: CloudflareAPI instance
        domains: List of domain names

    Returns:
        List of tuples (domain, result_dict)
    """
    out: List[Tuple[str, Dict[str, Any]]] = []
    for d in domains:
        out.append((d, get_domain_dns_records(cf, d)))
    return out


def batch_get_ns(cf: CloudflareAPI, domains: List[str]) -> List[Tuple[str, Dict[str, Any]]]:
    """
    Lấy Name Servers cho nhiều domain cùng lúc

    Args:
        cf: CloudflareAPI instance
        domains: List of domain names

    Returns:
        List of tuples (domain, result_dict)
    """
    out: List[Tuple[str, Dict[str, Any]]] = []
    for d in domains:
        out.append((d, get_domain_ns(cf, d)))
    return out


def get_domain_status(cf: CloudflareAPI, domain: str) -> Dict[str, Any]:
    """
    Kiểm tra trạng thái domain/zone trên Cloudflare (active, pending, ...).
    """
    return cf.get_zone_status(domain)


