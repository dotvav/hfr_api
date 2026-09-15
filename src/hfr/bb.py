"""BB code handling"""

import re
from dataclasses import dataclass
from typing import Callable, Optional, Union

from lxml import html as lxml_html

UserResolver = Union[dict[str, int], Callable[[str], Optional[int]]]


def convert_inline_tags(element, context: dict | None = None) -> str:
    """Convert an lxml element's children to BB code recursively."""
    if context is None:
        context = {}

    result = []

    # Process the element's text (text before first child)
    if element.text:
        result.append(element.text)

    for child in element:
        tag = child.tag
        if tag == "strong" or tag == "b":
            inner = convert_inline_tags(child, context)
            result.append(f"[b]{inner}[/b]")
        elif tag == "span":
            classes = (child.get("class") or "").split()
            style = child.get("style") or ""
            if "u" in classes:
                inner = convert_inline_tags(child, context)
                result.append(f"[u]{inner}[/u]")
            elif style and len(style) > 7 and style[:7] == "color:#":
                color = style[-6:]
                inner = convert_inline_tags(child, context)
                result.append(f"[#{color}]{inner}[/#{color}]")
            else:
                inner = convert_inline_tags(child, context)
                result.append(inner)
        elif tag == "em" or tag == "i":
            inner = convert_inline_tags(child, context)
            result.append(f"[i]{inner}[/i]")
        elif tag == "strike":
            inner = convert_inline_tags(child, context)
            result.append(f"[strike]{inner}[/strike]")
        elif tag in ("ul", "ol"):
            old_not_first = context.get("not_first_line", False)
            context["not_first_line"] = False
            inner = convert_inline_tags(child, context)
            context["not_first_line"] = old_not_first
            result.append(inner)
        elif tag == "li":
            table_class = context.get("table_class", "")
            bullet_style = "" if table_class == "code" else "[*]"
            new_line = "\n" if context.get("not_first_line", False) else ""
            context["not_first_line"] = True
            inner = convert_inline_tags(child, context)
            result.append(f"{new_line}{bullet_style}{inner}")
        elif tag == "a":
            href = child.get("href") or ""
            if len(href) > 6 and href[:7] == "mailto:":
                result.append(f"[email]{href[7:]}[/email]")
            else:
                inner = convert_inline_tags(child, context)
                result.append(f"[url={href}]{inner}[/url]")
        elif tag == "img":
            src = child.get("src") or ""
            alt = child.get("alt") or ""
            if alt and alt[0] in ("[", ":"):
                # For smileys, just use the alt text
                result.append(alt)
            else:
                # For regular images, convert to BB code format
                result.append(f"[img]{src}[/img]")
        elif tag == "table":
            classes = (child.get("class") or "").split()
            table_class = classes[0] if classes else ""
            new_context = {
                "table_class": table_class,
                "user_resolver": context.get("user_resolver"),
            }
            if "citation" in table_class:
                a = child.find(".//a")
                href = (a.get("href") or "") if a is not None else ""
                href_tokens = href.split("#t")
                msg_id_str = href_tokens[1] if len(href_tokens) > 1 else ""

                # Extract author pseudo from <b class="s1">
                b_elem = child.find(".//b")
                author_name = ""
                if b_elem is not None:
                    b_text = b_elem.text_content().strip()
                    m = re.search(r"^(.*?)\s+a écrit\s*:", b_text)
                    if m:
                        author_name = m.group(1).strip()
                    elif b_text and not b_text.startswith("Citation"):
                        author_name = b_text

                # Resolve user_id if author_name is known
                user_id = 0
                resolver = context.get("user_resolver")
                if author_name and resolver:
                    try:
                        if callable(resolver):
                            res = resolver(author_name)
                        elif isinstance(resolver, dict):
                            res = resolver.get(author_name) or resolver.get(author_name.lower())
                        else:
                            res = None
                        if res and str(res).isdigit():
                            user_id = int(res)
                    except Exception:
                        user_id = 0

                if msg_id_str and msg_id_str.isdigit() and int(msg_id_str) > 0:
                    bb_tag = "quotemsg"
                    bb_details = f"={msg_id_str},1,{user_id}"
                elif author_name:
                    bb_tag = "quote"
                    bb_details = f"={author_name}"
                else:
                    bb_tag = "quotemsg"
                    bb_details = "=0,1,0"
            else:
                bb_tag = table_class
                bb_details = ""
            # Look for content in <p> or <ol>
            content = child.find(".//p")
            if content is None:
                content = child.find(".//ol")
            if content is not None:
                converted_content = convert_inline_tags(content, new_context)
                if converted_content and converted_content[-1] == "\n":
                    converted_content = converted_content[:-1]
                result.append(f"[{bb_tag}{bb_details}]{converted_content}[/{bb_tag}]")
        elif tag == "div":
            # Recurse into divs (e.g. spoiler content divs, clear divs)
            # Skip "clear" divs that just contain whitespace
            style = child.get("style") or ""
            if "clear" in style:
                pass  # skip clear divs
            else:
                inner = convert_inline_tags(child, context)
                result.append(inner)
        elif tag == "p":
            inner = convert_inline_tags(child, context)
            result.append(inner)
        else:
            # Generic element - recurse into children
            inner = convert_inline_tags(child, context)
            result.append(inner)

        # Process tail text (text after this child, before next sibling)
        if child.tail:
            result.append(child.tail)

    return "".join(result)


def html_to_bb(
    html_str: str,
    user_resolver: Optional[UserResolver] = None,
) -> str:
    """Convert HTML string to BB code with optional username -> user_id resolution for quotes."""
    cleaned = (
        html_str.replace("&nbsp;", "")
        .replace("\n", "")
        .replace("<br />", "\n")
        .replace("<br/>", "\n")
        .replace("<br>", "\n")
    )
    # Wrap in a root element for lxml parsing
    wrapped = f"<div>{cleaned}</div>"
    root = lxml_html.fragment_fromstring(wrapped, create_parent=False)
    context = {"user_resolver": user_resolver} if user_resolver else None
    return convert_inline_tags(root, context=context).strip()


def format_quote(
    message_id: int | str,
    text: str,
    ref: int = 1,
    user_id: int = 0,
) -> str:
    """Construct an HFR [quotemsg] tag with message ID, absolute ref, and user ID metadata."""
    clean_text = text.strip()
    return f"[quotemsg={message_id},{ref},{user_id}]{clean_text}[/quotemsg]"


def format_author_quote(author: str, text: str) -> str:
    """Construct a simple author quote tag [quote=Pseudo]...[/quote]."""
    clean_text = text.strip()
    return f"[quote={author}]{clean_text}[/quote]"


@dataclass
class ParsedQuote:
    message_id: Optional[int] = None
    ref: int = 1
    user_id: int = 0
    author: Optional[str] = None
    text: str = ""


def parse_quotes(bbcode_text: str) -> list[ParsedQuote]:
    """Parse quote tags ([quotemsg=...] and [quote=...]) from BBCode text."""
    results: list[ParsedQuote] = []
    # Match [quotemsg=ID,ref,user_id] or [quotemsg=ID]
    quotemsg_pattern = re.compile(
        r"\[quotemsg=(\d+)(?:,(\d+))?(?:,(\d+))?\](.*?)\[/quotemsg\]",
        re.DOTALL | re.IGNORECASE,
    )
    for match in quotemsg_pattern.finditer(bbcode_text):
        msg_id = int(match.group(1)) if match.group(1) else None
        ref = int(match.group(2)) if match.group(2) else 1
        user_id = int(match.group(3)) if match.group(3) else 0
        content = match.group(4).strip()
        results.append(
            ParsedQuote(
                message_id=msg_id,
                ref=ref,
                user_id=user_id,
                text=content,
            )
        )

    # Match simple author quotes: [quote=Pseudo]...[/quote]
    quote_pattern = re.compile(
        r"\[quote=([^\]]+)\](.*?)\[/quote\]",
        re.DOTALL | re.IGNORECASE,
    )
    for match in quote_pattern.finditer(bbcode_text):
        author = match.group(1).strip()
        content = match.group(2).strip()
        results.append(
            ParsedQuote(
                author=author,
                text=content,
            )
        )

    return results


def extract_parent_quote_ids(bbcode_text: str) -> list[int]:
    """Extract referenced message IDs from [quotemsg=ID,...] BBCode tags in text."""
    pattern = re.compile(r"\[quotemsg=(\d+)", re.IGNORECASE)
    matches = pattern.findall(bbcode_text)
    ids: list[int] = []
    for m in matches:
        try:
            val = int(m)
            if val > 0 and val not in ids:
                ids.append(val)
        except ValueError:
            pass
    return ids


EMOJI_PATTERN = re.compile(
    r"("
    r"[\U0001F1E6-\U0001F1FF]{2}|"  # flags
    r"[\U0001F600-\U0001F64F]|"  # emoticons
    r"[\U0001F300-\U0001F5FF]|"  # misc symbols & pictographs
    r"[\U0001F680-\U0001F6FF]|"  # transport & maps
    r"[\U0001F700-\U0001F77F]|"  # alchemical
    r"[\U0001F780-\U0001F7FF]|"  # geometric
    r"[\U0001F800-\U0001F8FF]|"  # supplemental arrows
    r"[\U0001F900-\U0001F9FF]|"  # supplemental symbols & pictographs
    r"[\U0001FA00-\U0001FA6F]|"  # chess
    r"[\U0001FA70-\U0001FAFF]|"  # symbols and pictographs extended-a
    r"[\U00002600-\U000026FF]|"  # misc symbols (e.g. ☕, ⚠️)
    r"[\U00002700-\U000027BF]"  # dingbats (e.g. ✨, ✈️)
    r")"
    r"("
    r"[\U0001F3FB-\U0001F3FF]|"  # skin tone modifiers
    r"\uFE0E|\uFE0F|"  # variation selectors
    r"\u200D("  # zero width joiner sequences
    r"[\U0001F1E6-\U0001F1FF]{2}|"
    r"[\U0001F600-\U0001F64F]|"
    r"[\U0001F300-\U0001F5FF]|"
    r"[\U0001F680-\U0001F6FF]|"
    r"[\U0001F900-\U0001F9FF]|"
    r"[\U0001FA70-\U0001FAFF]|"
    r"[\U00002600-\U000027BF]"
    r")"
    r")*"
)


def emoji_to_cdn_bb(text: str) -> str:
    """Convert raw Unicode emojis to public high-availability Twemoji CDN [img] tags."""

    def _replace(match: re.Match[str]) -> str:
        emoji_seq = match.group(0)
        # Drop variation selectors (U+FE0E, U+FE0F) for CDN matching
        cps = [f"{ord(c):x}" for c in emoji_seq if ord(c) not in (0xFE0E, 0xFE0F)]
        if not cps:
            return ""
        slug = "-".join(cps)
        url = f"https://cdnjs.cloudflare.com/ajax/libs/twemoji/14.0.2/72x72/{slug}.png"
        return f"[img]{url}[/img]"

    return EMOJI_PATTERN.sub(_replace, text)
