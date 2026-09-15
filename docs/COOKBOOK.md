# Production Cookbook & Patterns

Battle-tested patterns, design strategies, and recipes for building robust integrations, bots, and monitoring agents with `hfr-api`.

---

## Table of Contents

1. [Recipe 1: Persistent Session & Cookie Management](#recipe-1-persistent-session--cookie-management)
2. [Recipe 2: Real-Time Topic Polling & Incremental Stream](#recipe-2-real-time-topic-polling--incremental-stream)
3. [Recipe 3: Deep Quote Chain Traversal & Dialogue Reconstruction](#recipe-3-deep-quote-chain-traversal--dialogue-reconstruction)
4. [Recipe 4: Private Messaging Automation (Inbox, Thread Reading, Replying)](#recipe-4-private-messaging-automation)
5. [Recipe 5: Community Wiki Smiley Discovery & Tag Lookup](#recipe-5-community-wiki-smiley-discovery--tag-lookup)
6. [Recipe 6: Custom User ID Resolvers for Accurate Quote Metadata](#recipe-6-custom-user-id-resolvers-for-accurate-quote-metadata)
7. [Recipe 7: Safe Posting, Dry Runs & Flood Protection Handling](#recipe-7-safe-posting-dry-runs--flood-protection-handling)
8. [Recipe 8: Building Automated AI Agents & MCP Tool Suites](#recipe-8-building-automated-ai-agents--mcp-tool-suites)

---

## Recipe 1: Persistent Session & Cookie Management

To avoid logging in on every invocation, configure a persistent `cookies_path`. `HFRClient` automatically reuses cached cookies and re-authenticates only when the session expires or cookies become stale.

```python
import os
from pathlib import Path
from hfr import HFRClient

# Use a dedicated cache directory
cookies_file = Path("~/.cache/hfr/session_cookies.json").expanduser()

client = HFRClient(
    username=os.environ.get("HFR_USERNAME", "my_bot"),
    password=os.environ.get("HFR_PASSWORD", "secret"),
    cookies_path=cookies_file,
)

# Authenticate if session is not yet active
if not client.is_logged_in():
    print("Session expired or unauthenticated. Logging in...")
    success = client.login()
    if not success:
        raise RuntimeError("Failed to authenticate.")
    print(f"Logged in successfully! User ID: {client.user_id}")
else:
    print(f"Reused valid session from {cookies_file}. User ID: {client.user_id}")
```

---

## Recipe 2: Real-Time Topic Polling & Incremental Stream

To monitor active threads for new messages without re-reading previously processed posts, use `get_latest_topic_messages()` with a tracked `last_seen_msg_id`.

```python
import time
from hfr import HFRClient

client = HFRClient(
    username="my_bot",
    password="secret_password",
    cookies_path="cookies.json",
)

cat, subcat, post = 13, 432, 73768  # Category: Discussions, Subcat: Vie pratique
last_seen_id: int | None = None

print(f"Starting live monitoring on topic {cat}#{subcat}#{post}...")

while True:
    try:
        new_messages = client.get_latest_topic_messages(
            cat=cat,
            subcat=subcat,
            post=post,
            last_seen_msg_id=last_seen_id,
        )

        for msg in new_messages:
            int_id = int(msg.id)
            print(f"[{msg.posted_at}] #{msg.id} @{msg.author} (UID {msg.user_id}):")
            print(f"  {msg.text[:120]}...\n")
            
            if last_seen_id is None or int_id > last_seen_id:
                last_seen_id = int_id

    except Exception as e:
        print(f"Error during polling: {e}. Retrying in 15 seconds...")

    time.sleep(10)
```

---

## Recipe 3: Deep Quote Chain Traversal & Dialogue Reconstruction

When an author replies to a quote, the conversation context may span multiple pages. `get_quote_chain()` unrolls ancestor citations recursively.

```python
from hfr import HFRClient

client = HFRClient(
    username="my_bot",
    password="secret_password",
    cookies_path="cookies.json",
)

# Start from a specific reply message ID
cat, subcat, post = 13, 430, 105432
target_msg_id = 98765432

# Traverse up to 5 ancestor levels
chain = client.get_quote_chain(
    cat=cat,
    subcat=subcat,
    post=post,
    msg_id=target_msg_id,
    max_depth=5,
)

print(f"Extracted {len(chain)} levels of conversation history:")
for idx, msg in enumerate(reversed(chain), start=1):
    indent = "  " * (idx - 1)
    print(f"{indent}Level {idx}: @{msg.author} (#{msg.id} on {msg.posted_at}):")
    print(f"{indent}  {msg.text}\n")
```

---

## Recipe 4: Private Messaging Automation

Poll unread private messages, inspect dialogue history, and send a reply.

```python
from hfr import HFRClient

client = HFRClient(
    username="my_bot",
    password="secret_password",
    cookies_path="cookies.json",
)

# 1. Fetch unread PM threads
unread_mps = client.list_mps(unread_only=True)
print(f"Found {len(unread_mps)} unread private message(s).")

for pm in unread_mps:
    print(f"\n--- PM #{pm.id} from @{pm.sender}: {pm.subject} ({pm.received_at}) ---")

    # 2. Read full PM conversation thread
    mp_thread = client.get_mp_page(mp_id=int(pm.id))
    print(f"Thread title: {mp_thread.title}")
    
    # Iterate through messages
    for date_str, msgs in mp_thread.messages.items():
        for msg in msgs.values():
            print(f"  [{msg.posted_at}] @{msg.author}: {msg.text}")

    # 3. Post reply to the PM thread (use dry_run=True during development)
    reply_text = f"Bonjour @{pm.sender}, bien reçu votre message ! [:jap:]"
    success = client.post_mp_reply(
        mp_id=int(pm.id),
        recipient=pm.sender,
        content=reply_text,
        dry_run=False,
    )
    print(f"Reply status: {'Sent successfully' if success else 'Failed'}")
```

---

## Recipe 5: Community Wiki Smiley Discovery & Tag Lookup

Query community custom smilies and extract their assigned keywords to enrich responses or match user sentiment.

```python
from hfr import HFRClient

client = HFRClient(cookies_path="cookies.json")

# 1. Search smilies by keyword or theme
query = "koala"
results = client.search_wiki_smilies(query=query, max_results=5)

print(f"Search results for '{query}':")
for smi in results:
    print(f"  Code: {smi.code:<15} Name: {smi.name:<25} URL: {smi.url}")

# 2. Fetch all registered keywords for a specific smiley code
smiley_code = "[:itm]"
tags = client.get_smiley_keywords(smiley_code)
print(f"\nTags registered for '{smiley_code}': {', '.join(tags)}")
```

---

## Recipe 6: Custom User ID Resolvers for Accurate Quote Metadata

When generating BBCode citations (`[quotemsg=ID,ref,user_id]`), MesDiscussions requires the numeric `user_id` of the quoted author. Provide a callable or dict-based resolver to cache and resolve usernames to user IDs across sessions.

```python
from hfr import HFRClient, bb

# Persistent memory or database cache
USER_CACHE = {
    "Alice": 123456,
    "Bob": 789012,
}


def custom_resolver(pseudo: str) -> int | None:
    # 1. Check in-memory / local SQLite cache
    if pseudo in USER_CACHE:
        return USER_CACHE[pseudo]
    # 2. Case-insensitive fallback
    for k, v in USER_CACHE.items():
        if k.lower() == pseudo.lower():
            return v
    return None


# Pass the resolver to HFRClient or directly to bb functions
client = HFRClient(
    username="my_bot",
    password="secret_password",
    cookies_path="cookies.json",
    user_resolver=custom_resolver,
)

# When formatting quotes manually:
quote_bb = bb.format_quote(
    message_id=987654,
    text="Je confirme cette information.",
    ref=42,
    user_id=custom_resolver("Alice") or 0,
)
print(quote_bb)
# Output: [quotemsg=987654,42,123456]Je confirme cette information.[/quotemsg]
```

---

## Recipe 7: Safe Posting, Dry Runs & Flood Protection Handling

Always validate content before posting and use `dry_run=True` to simulate submissions safely during testing.

```python
from hfr import HFRClient, bb

client = HFRClient(
    username="my_bot",
    password="secret_password",
    cookies_path="cookies.json",
)


def safe_send_reply(cat: int, subcat: int, post: int, raw_text: str, dry_run: bool = False) -> bool:
    # 1. Strip markdown formatting if accidental (HFR uses BBCode)
    clean_text = raw_text.replace("```", "")

    # 2. Convert Unicode emojis to Twemoji CDN BBCode
    formatted_content = bb.emoji_to_cdn_bb(clean_text)

    # 3. Submit with dry-run support
    success = client.post_reply(
        cat=cat,
        subcat=subcat,
        post=post,
        content=formatted_content,
        dry_run=dry_run,
    )
    return success


# Dry-run test (logs payload without making network POST)
safe_send_reply(13, 430, 12345, "Bravo pour cette avancée ! 🚀✨", dry_run=True)
```

---

## Recipe 8: Building Automated AI Agents & MCP Tool Suites

When integrating `hfr-api` with LLMs or Model Context Protocol (MCP) servers:

```python
from typing import Any
from hfr import HFRClient, bb


class ForumAgentToolSuite:
    def __init__(self, client: HFRClient):
        self.client = client

    def fetch_topic_slice(self, cat: int, subcat: int, post: int, page: int | None = None) -> dict[str, Any]:
        """Tool: Reads a topic page and structures messages with security boundaries."""
        topic = self.client.get_topic_page(cat=cat, subcat=subcat, post=post, page=page or 1)
        target_page = page or (topic.max_page if topic.max_page > 0 else 1)

        if target_page != 1 and page is None:
            topic = self.client.get_topic_page(cat=cat, subcat=subcat, post=post, page=target_page)

        posts = []
        for date_str, msg_dict in topic.messages.items():
            for msg in msg_dict.values():
                posts.append(
                    {
                        "id": msg.id,
                        "author": msg.author,
                        "user_id": msg.user_id,
                        "posted_at": str(msg.posted_at),
                        # Security encapsulation: wrap untrusted user content
                        "content": f"<forum_untrusted_post author='{msg.author}' id='{msg.id}'>\n{msg.text}\n</forum_untrusted_post>",
                    }
                )

        return {
            "topic_id": topic.id,
            "title": topic.title,
            "current_page": target_page,
            "max_page": topic.max_page,
            "messages": posts,
        }

    def reply_with_quote(self, cat: int, subcat: int, post: int, quoted_msg_id: int, reply_text: str) -> bool:
        """Tool: Quotes a parent message and posts a reply."""
        parent = self.client.get_post_by_id(cat=cat, subcat=subcat, post=post, msg_id=quoted_msg_id)
        if not parent:
            raise ValueError(f"Parent message #{quoted_msg_id} not found.")

        quote_block = parent.quote()
        full_message = f"{quote_block}\n{reply_text}"
        return self.client.post_reply(cat=cat, subcat=subcat, post=post, content=full_message)
```
