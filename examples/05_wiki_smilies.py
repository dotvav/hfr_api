#!/usr/bin/env python3
"""Example 5: Community Wiki Smiley Discovery & Keyword Lookup.

Demonstrates:
- Querying custom forum smilies by keyword.
- Looking up community tags and sentiment metadata for specific smilies.
"""

from hfr import HFRClient


def main() -> None:
    client = HFRClient(cookies_path="~/.cache/hfr/cookies.json")

    # 1. Search smilies by keyword
    search_term = "aloy"
    print(f"=== Step 1: Search Wiki Smilies for '{search_term}' ===")
    results = client.search_wiki_smilies(query=search_term, max_results=5)

    for idx, smi in enumerate(results, start=1):
        print(f"{idx}. Code: {smi.code:<15} | Title: {smi.name:<20} | URL: {smi.url}")

    # 2. Extract registered keywords / tags
    target_code = "[:itm]"
    print(f"\n=== Step 2: Fetch Keywords for '{target_code}' ===")
    keywords = client.get_smiley_keywords(target_code)
    print(f"Keywords for {target_code}: {keywords}")

    # 3. Deep search with detailed keywords
    deep_term = "matrix"
    print(f"\n=== Step 3: Detailed Search for '{deep_term}' ===")
    detailed_results = client.search_wiki_smilies_detailed(query=deep_term, max_results=3)
    for smi in detailed_results:
        print(f"Smiley: {smi.code} -> Keywords: {', '.join(smi.keywords)}")


if __name__ == "__main__":
    main()
