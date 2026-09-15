#!/usr/bin/env python3
"""Example 4: Private Messaging (Inbox Polling, Thread Reading & Replying).

Demonstrates:
- Querying the private message inbox.
- Filtering by unread status.
- Reading a conversation thread.
- Replying safely with dry-run support.
"""

from hfr import HFRClient


def main() -> None:
    client = HFRClient(cookies_path="~/.cache/hfr/cookies.json")

    if not client.is_logged_in():
        print("This example requires an authenticated session. Please log in first.")
        return

    print("Fetching private message inbox...")
    inbox = client.list_mps(page=1, unread_only=False)
    print(f"Total PM threads found on page 1: {len(inbox)}")

    for pm in inbox[:5]:
        status_flag = "[UNREAD]" if pm.is_unread else "[READ]"
        print(f"\n{status_flag} PM ID: {pm.id} | From: @{pm.sender} | Date: {pm.received_at}")
        print(f"  Subject: {pm.subject}")

        # Read the first thread
        if pm == inbox[0]:
            print(f"\n--- Loading messages for thread #{pm.id} ---")
            thread = client.get_mp_page(mp_id=int(pm.id))
            for date_str, msgs in thread.messages.items():
                for msg in msgs.values():
                    print(f"  [{msg.posted_at}] @{msg.author}: {msg.text[:100]}...")

            # Dry-run reply
            print(f"\nSimulating reply to @{pm.sender} on thread #{pm.id} (dry_run=True)...")
            client.post_mp_reply(
                mp_id=int(pm.id),
                recipient=pm.sender,
                content="Merci pour votre message ! Bien cordialement.",
                dry_run=True,
            )


if __name__ == "__main__":
    main()
