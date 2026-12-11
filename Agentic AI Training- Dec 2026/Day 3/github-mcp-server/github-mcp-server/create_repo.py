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

try:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    payload = {
        "name": "Siemens-Sep26",
        "description": "Siemens project - September 2026",
        "private": False,
        "auto_init": True
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.request(
            method="POST",
            url=f"{GITHUB_API_URL}/user/repos",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        repo_data = response.json()

        print("✅ Repository created successfully!")
        print(f"\n📊 Repository Details:")
        print(f"   Name: {repo_data.get('name')}")
        print(f"   Full Name: {repo_data.get('full_name')}")
        print(f"   Owner: {repo_data.get('owner', {}).get('login')}")
        print(f"   URL: {repo_data.get('html_url')}")
        print(f"   Clone URL (HTTPS): {repo_data.get('clone_url')}")
        print(f"   Clone URL (SSH): {repo_data.get('ssh_url')}")
        print(f"   Description: {repo_data.get('description')}")
        print(f"   Private: {repo_data.get('private')}")
        print(f"   Created At: {repo_data.get('created_at')}")

except httpx.HTTPStatusError as e:
    print(f"❌ HTTP Error: {e.response.status_code}")
    print(f"❌ Response: {e.response.text}")
except Exception as e:
    print(f"❌ Error: {e}")
    exit(1)
