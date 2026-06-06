#!/usr/bin/env python3
"""
Test script for new redirect functionality
"""

from cf_core import CloudflareAPI

API_TOKEN = "j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6"
TARGET_URL = "https://globalstore.example.net"
TEST_DOMAIN = "test-redirect-domain.com"  # Domain for testing

cf = CloudflareAPI(API_TOKEN)

print("Testing new redirect functionality...")
print("=" * 60)

# Test connection
print("1. Testing connection...")
if cf.test_connection():
    print("   Connection OK")
else:
    print("   Connection failed")
    exit(1)

# Get zones
zones = cf.get_zones()
print(f"2. Found {len(zones)} zones")

if zones:
    # Use first domain for testing
    test_domain = zones[0]["name"]
    print(f"3. Using domain: {test_domain}")

    # Test basic redirect 301
    print("\n4. Testing basic redirect 301...")
    result = cf.setup_redirect_301(test_domain, TARGET_URL)
    if result["success"]:
        print("   OK: Basic redirect 301 created")
        rule_id = result.get("rule_id")
        if rule_id:
            print(f"   Rule ID: {rule_id}")
    else:
        print(f"   FAIL: {result['message']}")

    # Test flexible redirect with preserve query string
    print("\n5. Testing flexible redirect with preserve query string...")
    result = cf.setup_flexible_redirect(
        domain=test_domain,
        target_url=TARGET_URL,
        preserve_query_string=True,
        rule_name="test-preserve-query",
        description="Test redirect with query string preservation"
    )
    if result["success"]:
        print("   OK: Flexible redirect created")
        rule_id = result.get("rule_id")
        if rule_id:
            print(f"   Rule ID: {rule_id}")
    else:
        print(f"   FAIL: {result['message']}")

    # Test redirect with wildcard pattern
    print("\n6. Testing redirect with wildcard pattern...")
    result = cf.setup_flexible_redirect(
        domain=test_domain,
        target_url=TARGET_URL,
        match_pattern="*.example.com/*",
        rule_name="test-wildcard",
        description="Test redirect with wildcard pattern"
    )
    if result["success"]:
        print("   OK: Wildcard redirect created")
        rule_id = result.get("rule_id")
        if rule_id:
            print(f"   Rule ID: {rule_id}")
    else:
        print(f"   FAIL: {result['message']}")

    # Test redirect with custom expression
    print("\n7. Testing redirect with custom expression...")
    result = cf.setup_flexible_redirect(
        domain=test_domain,
        target_url=TARGET_URL,
        custom_expression='http.request.uri.path eq "/old-page"',
        rule_name="test-custom-expression",
        description="Test redirect with custom expression"
    )
    if result["success"]:
        print("   OK: Custom expression redirect created")
        rule_id = result.get("rule_id")
        if rule_id:
            print(f"   Rule ID: {rule_id}")
    else:
        print(f"   FAIL: {result['message']}")

    # Test getting redirect rules
    print("\n8. Testing get redirect rules...")
    rules = cf.get_redirect_rules(result["zone_id"])
    print(f"   Found {len(rules)} redirect rules")
    for i, rule in enumerate(rules, 1):
        print(f"   Rule {i}: {rule.get('description', 'No description')}")

print("\n9. Test completed!")
print("\nUsage examples:")
print("===============")
print("# Basic redirect 301")
print("result = cf.setup_redirect_301('example.com', 'https://target.com')")
print()
print("# Redirect with preserve query string")
print("result = cf.setup_flexible_redirect(")
print("    domain='example.com',")
print("    target_url='https://target.com',")
print("    preserve_query_string=True")
print(")")
print()
print("# Redirect with wildcard pattern")
print("result = cf.setup_flexible_redirect(")
print("    domain='example.com',")
print("    target_url='https://target.com',")
print("    match_pattern='*.example.com/*'")
print(")")
print()
print("# Redirect with custom expression")
print("result = cf.setup_flexible_redirect(")
print("    domain='example.com',")
print("    target_url='https://target.com',")
print("    custom_expression='http.request.uri.path eq \"/old-page\"'")
print(")")
