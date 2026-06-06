#!/usr/bin/env python3
"""
Simple demo for Global API Key usage
"""

from cf_core import CloudflareAPI

print("=== CLOUDFLARE API METHODS ===")

# Test API Token (current method)
print("\n1. API Token method:")
cf_token = CloudflareAPI("j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6")
print("   Auth method:", cf_token.auth_method)

# Test Global API Key method (would need real credentials)
print("\n2. Global API Key method:")
print("   To use Global API Key:")
print("   cf_global = CloudflareAPI('your_global_key', 'your_email@example.com')")
print("   print('Auth method:', cf_global.auth_method)")

print("\n3. To fix redirect 301 error:")
print("   - Get Global API Key from Cloudflare Dashboard")
print("   - Use Global API Key + Email in the app")
print("   - Try redirect again")

