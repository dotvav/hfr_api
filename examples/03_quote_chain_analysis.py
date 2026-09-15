#!/usr/bin/env python3
"""Example 3: Quote Tree Traversal & Dialogue Reconstruction.

Demonstrates:
- Unrolling nested parent citations across a discussion.
- Parsing and extracting author names and referenced message IDs.
- Generating formatted quotation tags.
"""

from hfr import HFRClient, bb


def main() -> None:
    # 1. Parsing BBCode quotes locally
    sample_bbcode = (
        "[quotemsg=75205063,1252,256366]Je pense que cette solution est la plus adaptée.[/quotemsg]\n"
        "Tout à fait d'accord avec cette analyse !"
    )

    print("=== Step 1: Parse Quotes from BBCode ===")
    quotes = bb.parse_quotes(sample_bbcode)
    for q in quotes:
        print(f"Referenced Message ID: {q.message_id}, Ref Index: {q.ref}, Quoted User ID: {q.user_id}")
        print(f"Quoted Text: {q.text}")

    parent_ids = bb.extract_parent_quote_ids(sample_bbcode)
    print(f"Extracted Parent IDs: {parent_ids}")

    # 2. Generating formatted quotation blocks
    new_quote = bb.format_quote(
        message_id=75205063,
        text="Je pense que cette solution est la plus adaptée.",
        ref=1252,
        user_id=256366,
    )
    print(f"\nGenerated Quote Block:\n{new_quote}")

    # 3. Live quote chain traversal (requires active credentials/session)
    print("\n=== Step 2: Live Quote Chain Traversal ===")
    client = HFRClient(cookies_path="~/.cache/hfr/cookies.json")
    if client.is_logged_in():
        cat, subcat, post, msg_id = 13, 432, 73768, 75205063
        print(f"Traversing quote ancestors starting from message #{msg_id}...")
        try:
            chain = client.get_quote_chain(cat=cat, subcat=subcat, post=post, msg_id=msg_id, max_depth=3)
            for idx, msg in enumerate(chain, start=1):
                print(f"  Level {idx}: @{msg.author} (#{msg.id}) - {msg.text[:60]}...")
        except Exception as e:
            print(f"Could not load quote chain (post might not exist): {e}")
    else:
        print("Skipping live traversal (unauthenticated session).")


if __name__ == "__main__":
    main()
