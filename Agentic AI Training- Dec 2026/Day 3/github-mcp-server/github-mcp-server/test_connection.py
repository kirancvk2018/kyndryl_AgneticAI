#!/usr/bin/env python
import os
from dotenv import load_dotenv
import httpx

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_API_URL = os.getenv("GITHUB_API_URL", "https://api.github.com").rstrip("/")

if not GITHUB_TOKEN:
    print("❌ GITHUB_TOKEN not found in .env")
    exit(1)

print(f"📝 Token found (starts with {GITHUB_TOKEN[:10]}...)")

try:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    with httpx.Client(timeout=30.0) as client:
        # Test 1: Get current user
        response = client.request(
            method="GET",
            url=f"{GITHUB_API_URL}/user",
            headers=headers,
        )
        response.raise_for_status()
        user_data = response.json()

        print(f"✓ Connection successful!")
        print(f"✓ Authenticated as: {user_data.get('login')}")
        print(f"✓ Name: {user_data.get('name')}")
        print(f"✓ Public repos: {user_data.get('public_repos')}")
        print(f"✓ Followers: {user_data.get('followers')}")

        # Test 2: Test search
        response = client.request(
            method="GET",
            url=f"{GITHUB_API_URL}/search/repositories",
            headers=headers,
            params={"q": "python", "per_page": 1}
        )
        response.raise_for_status()
        print(f"✓ Repository search working")

        print("\n✅ All tests passed! MCP GitHub connection is working correctly.")

except httpx.HTTPStatusError as e:
    print(f"❌ HTTP Error: {e.response.status_code}")
    print(f"❌ Response: {e.response.text}")
except Exception as e:
    print(f"❌ Error: {e}")
    exit(1)
