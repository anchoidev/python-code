#!/usr/bin/env python3
"""
Simple test for DNS fix
"""

from cf_core import CloudflareAPI

API_TOKEN = "j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6"
VPS_IP = "217.216.111.138"

cf = CloudflareAPI(API_TOKEN)

print("Testing connection...")
if cf.test_connection():
    print("Connection OK")
else:
    print("Connection failed")
    exit(1)

print("Getting zones...")
zones = cf.get_zones()
print(f"Found {len(zones)} zones")

if zones:
    test_domain = zones[0]["name"]
    print(f"Testing with domain: {test_domain}")

    # Test get_zone_id with cache
    print("First call to get_zone_id...")
    zone_id1 = cf.get_zone_id(test_domain)
    print(f"Result: {zone_id1}")

    print("Second call to get_zone_id (should use cache)...")
    zone_id2 = cf.get_zone_id(test_domain)
    print(f"Result: {zone_id2}")

    # Test setup DNS
    print("Testing DNS setup...")
    result = cf.setup_dns_for_domain(test_domain, VPS_IP)
    if result["success"]:
        print("DNS setup OK")
    else:
        print(f"DNS setup failed: {result['message']}")

print("Test completed.")
