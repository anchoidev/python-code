#!/usr/bin/env python3
"""
Demo script showing how to use Global API Key for Rules permissions
"""

from cf_core import CloudflareAPI

def demo_api_methods():
    """Demo các phương thức authentication khác nhau"""

    print("=" * 60)
    print("CLOUDFLARE API AUTHENTICATION METHODS")
    print("=" * 60)

    # API Token (có thể không có Rules permission)
    print("\n1. Testing API Token (may not have Rules permission):")
    api_token = "j2iqHmXpZ5_5aOis8ZDnkIVTkTSX9tLbvkqlHge6"  # Replace with your token

    cf_token = CloudflareAPI(api_token)
    print("   Checking rules permission...")
    token_result = cf_token.check_rules_permission()
    print(f"   Has rules permission: {token_result['has_rules_permission']}")
    print(f"   Auth method: {token_result['auth_method']}")

    # Global API Key (có Rules permission)
    print("\n2. Testing Global API Key (has Rules permission):")
    print("   To use Global API Key, you need:")
    print("   - Go to Cloudflare Dashboard -> My Profile -> API Keys")
    print("   - Create or view Global API Key")
    print("   - Use it like this:")
    print()
    print("   # Example code:")
    print("   global_api_key = 'your_global_api_key_here'")
    print("   email = 'your_email@example.com'")
    print("   cf = CloudflareAPI(global_api_key, email)")
    print()
    print("   # Now you can create redirect rules:")
    print("   result = cf.setup_redirect_301('yourdomain.com', 'https://target.com')")
    print("   # This will work with Global API Key!")

    print("\n" + "=" * 60)
    print("SUMMARY:")
    print("=" * 60)
    print("OK: API Token: Good for basic operations (DNS, Zones)")
    print("OK: Global API Key: Required for Rules (Redirect 301, Firewall)")
    print()
    print("SOLUTION: To fix the redirect error:")
    print("   1. Get Global API Key from Cloudflare Dashboard")
    print("   2. Update app to use Global API Key + Email")
    print("   3. Try redirect again")

if __name__ == "__main__":
    demo_api_methods()
