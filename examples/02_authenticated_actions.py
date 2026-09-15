#!/usr/bin/env python3
"""Example 2: Authenticated Session, Cookie Persistence & Safe Posting.

Demonstrates:
- Initializing HFRClient with persistent cookie storage.
- Safe two-step authentication and session checking.
- Posting a reply with dry-run support and automatic emoji-to-Twemoji CDN conversion.
"""

import os
from pathlib import Path

from hfr import HFRClient


def main() -> None:
    cookies_path = Path("~/.cache/hfr/cookies.json").expanduser()

    username = os.environ.get("HFR_USERNAME", "demo_user")
    password = os.environ.get("HFR_PASSWORD", "")

    client = HFRClient(
        username=username,
        password=password,
        cookies_path=cookies_path,
        max_retries=3,
    )

    print(f"Checking session for user '{username}'...")
    if client.is_logged_in():
        print(f"Session is active and valid! User ID: {client.user_id}")
    else:
        print("Session not active or cookies missing.")
        if password:
            print("Logging in with credentials...")
            success = client.login()
            if success:
                print(f"Login successful! User ID: {client.user_id}")
            else:
                print("Login failed.")
        else:
            print("No password provided in HFR_PASSWORD environment variable; proceeding in read-only / dry-run mode.")

    # Safe posting demonstration using dry_run=True
    cat, subcat, post = 13, 430, 1000
    reply_content = "Bonjour à tous ! Test d'automatisation avec émojis : 🚀 ☕ ✨ [:jap:]"

    print(f"\nSubmitting reply (dry_run=True) to topic {cat}#{subcat}#{post}...")
    success = client.post_reply(
        cat=cat,
        subcat=subcat,
        post=post,
        content=reply_content,
        dry_run=True,  # Set to False only when ready to post live!
    )
    print(f"Post result: {'Success (dry-run simulated)' if success else 'Failed'}")


if __name__ == "__main__":
    main()
