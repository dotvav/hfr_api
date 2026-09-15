#!/usr/bin/env python3
"""Example 1: Public Topic & Category Browsing (Unauthenticated).

Demonstrates:
- Discovering topics within a forum category.
- Loading a topic page and iterating over its messages.
- Accessing structured message metadata (author, user_id, timestamp, text, signature).
"""

from hfr import Category, Topic


def main() -> None:
    print("=== Step 1: Browse Category 13 (Discussions) ===")
    category = Category(13)
    # Load first page of topics from Category 13
    result = category.load_page(page=1)
    print(f"Loaded {len(category.topics)} topics (Earliest: {result['ts_min']}, Latest: {result['ts_max']})")

    if category.topics:
        sample_topic = category.topics[0]
        print(f"Sample topic post ID: {sample_topic.post} (Sticky: {sample_topic.sticky})")

    print("\n=== Step 2: Read Topic Messages ===")
    # Initialize a specific topic (Discussions > Vie pratique)
    topic = Topic(cat=13, subcat=432, post=73768)
    topic.load_page(page=1)

    print(f"Title: {topic.title}")
    print(f"Max Page: {topic.max_page}")
    print(f"Latest Date: {topic.max_date}")

    print("\n--- Recent Messages on Page 1 ---")
    message_count = 0
    for date_str, messages_dict in topic.messages.items():
        print(f"\n[Date: {date_str}]")
        for msg_id, message in messages_dict.items():
            print(f"  - #{message.id} by @{message.author} (UID: {message.user_id}) at {message.posted_at}:")
            # Print first 80 characters of BBCode text
            preview = message.text.replace("\n", " ")[:80]
            print(f"    Text: {preview}...")
            if message.signature:
                print(f"    Signature: {message.signature}")
            message_count += 1
            if message_count >= 5:
                break
        if message_count >= 5:
            break


if __name__ == "__main__":
    main()
