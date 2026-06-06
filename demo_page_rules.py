#!/usr/bin/env python3
"""
Demo script showing how to use Page Rules for redirects
"""

from cf_core import CloudflareAPI

print("=== CLOUDFLARE PAGE RULES FOR REDIRECTS ===")

# API Token (may not have Rules permission)
print("\n1. API Token method:")
cf_token = CloudflareAPI("j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6")
print("   Auth method:", cf_token.auth_method)

print("\n2. How Page Rules work:")
print("   - Uses simple URL forwarding")
print("   - Pattern: domain.com/* -> target.com/$1")
print("   - $1 preserves the path from original URL")
print("   - Example: domain.com/page -> target.com/page")

print("\n3. Page Rules vs Rules API:")
print("   OK: Page Rules: Simple, works with basic permissions")
print("   ERROR: Rules API: Complex, needs advanced permissions")

print("\n4. To use Page Rules in app:")
print("   - Select 'Page Rules (Simple)' in Redirect 301 tab")
print("   - Enter target URL")
print("   - Click 'Create Redirect'")
print("   - Works even if Rules API fails!")

print("\n5. Page Rules format:")
print("   Pattern: domain.com/*")
print("   Forwarding URL: https://target.com/$1")
print("   Status: 301")

print("\n=== PAGE RULES IS NOW THE DEFAULT METHOD ===")
print("It works with basic API tokens and doesn't require Rules permissions!")
