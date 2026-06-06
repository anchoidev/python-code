#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script để kiểm tra fix DNS setup timing issue
"""

from cf_core import CloudflareAPI

# Test với API token thật (có thể thay đổi)
API_TOKEN = "j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6"
TEST_DOMAIN = "test-domain-for-fix.com"  # Domain test (không tồn tại thật)
VPS_IP = "217.216.111.138"

def test_dns_setup():
    """Test việc setup DNS sau khi add domain"""
    print("=" * 60)
    print("TEST DNS SETUP FIX")
    print("=" * 60)

    cf = CloudflareAPI(API_TOKEN)

    # Test connection
    print("\n1. Kiểm tra kết nối...")
    if not cf.test_connection():
        print("❌ Không thể kết nối Cloudflare")
        return

    print("OK: Ket noi thanh cong")

    # Test add domain (se fail vi domain khong ton tai that, nhung de test logic)
    print(f"\n2. Thu add domain '{TEST_DOMAIN}'...")
    result = cf.add_domain(TEST_DOMAIN)
    if result["success"]:
        print("OK: Add domain thanh cong")
        zone_id = result["zone_id"]
        print(f"   Zone ID: {zone_id}")

        # Test setup DNS ngay lap tuc
        print("\n3. Thu setup DNS ngay lap tuc...")
        dns_result = cf.setup_dns_for_domain(TEST_DOMAIN, VPS_IP)
        if dns_result["success"]:
            print("OK: Setup DNS thanh cong ngay lap tuc!")
        else:
            print(f"FAIL: Setup DNS that bai: {dns_result['message']}")

    else:
        print(f"FAIL: Add domain that bai: {result['message']}")

        # Test voi domain co san (neu co)
        print("\n4. Test voi domains co san...")
        zones = cf.get_zones()
        if zones:
            # Lay domain dau tien de test
            test_domain = zones[0]["name"]
            print(f"   Su dung domain co san: {test_domain}")

            dns_result = cf.setup_dns_for_domain(test_domain, VPS_IP)
            if dns_result["success"]:
                print("OK: Setup DNS thanh cong voi domain co san!")
            else:
                print(f"FAIL: Setup DNS that bai: {dns_result['message']}")
        else:
            print("   Khong co domain nao trong account")

if __name__ == "__main__":
    test_dns_setup()
