# API Reference

Exhaustive type annotations, method signatures, and contracts for all components of `hfr-api`.

---

## 1. Top-Level Exports

All primary classes, functions, and data models can be imported directly from the top-level `hfr` package:

```python
from hfr import (
    HFRClient,
    Topic,
    Message,
    Category,
    HFRPrivateMessage,
    SmileyResult,
    ParsedQuote,
    UserResolver,
    extract_user_id_from_html,
    bb,
)
```

---

## 2. [`hfr.HFRClient`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L88)

The main session-aware client for authenticated forum operations, posting, PMs, and smiley discovery.

```python
class HFRClient:
    def __init__(
        self,
        username: str = "",
        password: str = "",
        cookies_path: Optional[Path | str] = None,
        base_url: str = "https://forum.hardware.fr",
        user_agent: Optional[str] = None,
        user_resolver: Optional[bb.UserResolver] = None,
        max_retries: int = 3,
        initial_backoff: float = 0.5,
    ) -> None: ...
```

### Properties

- [`user_id -> int`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L177): Numeric forum user ID of the authenticated user. Extracted from cookies (`md_id`) or dynamically parsed from the forum homepage HTML. Returns `0` if unauthenticated.

### Session & Lifecycle Methods

#### [`reset_session() -> None`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L128)
Tears down the internal `curl_cffi` connection pool to clear dropped or stale keep-alive sockets while preserving existing cookies.

#### [`save_cookies() -> None`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L213)
Dumps the current session cookies (`md_user`, `md_passs`, `md_id`) as formatted JSON to `cookies_path`.

#### [`load_cookies() -> None`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L223)
Loads cookies from `cookies_path`. Automatically deletes the cookie file if it belongs to a different username.

#### [`is_logged_in(retry_on_error: bool = True) -> bool`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L249)
Checks if the current session is valid by verifying private message access.

#### [`login(force: bool = False) -> bool`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L267)
Authenticates against MesDiscussions endpoints with `username` and `password`. Automatically follows the two-step meta-refresh redirect and persists cookies to disk.

#### [`ensure_authenticated() -> None`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L333)
Guarantees an active authenticated session. If unauthenticated or expired, triggers `login(force=True)`. Raises `RuntimeError` on failure.

---

### Forum Reading Methods

#### [`get_topic_page(...) -> Topic`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L340)
```python
def get_topic_page(
    self,
    cat: int,
    subcat: int,
    post: int,
    page: int = 1,
    user_resolver: Optional[bb.UserResolver] = None,
) -> Topic
```
Fetches and parses a single topic page. Automatically retries on network drops with session reset.

#### [`get_latest_topic_messages(...) -> list[Message]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L363)
```python
def get_latest_topic_messages(
    self,
    cat: int,
    subcat: int,
    post: int,
    last_seen_msg_id: Optional[int] = None,
    user_resolver: Optional[bb.UserResolver] = None,
) -> list[Message]
```
Determines the latest active page of a topic, parses all messages on that page, and returns those with `id > last_seen_msg_id`.

#### [`get_post_by_id(...) -> Optional[Message]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L394)
```python
def get_post_by_id(
    self,
    cat: int | str,
    subcat: int | str,
    post: int,
    msg_id: int,
    user_resolver: Optional[bb.UserResolver] = None,
) -> Optional[Message]
```
Loads the specific message by querying `forum2.php?numreponse=msg_id` and parsing the surrounding page.

#### [`get_quote_chain(...) -> list[Message]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L434)
```python
def get_quote_chain(
    self,
    cat: int | str,
    subcat: int | str,
    post: int,
    msg_id: int,
    max_depth: int = 10,
    user_resolver: Optional[bb.UserResolver] = None,
) -> list[Message]
```
Recursively traverses parent citations starting from `msg_id` up to `max_depth`. Returns the chain of [`Message`](file:///home/roukine/workspaces/HFR/src/hfr/message.py#L16) objects in reverse-chronological order (target message first, oldest ancestor last).

---

### Forum Posting Methods

#### [`get_post_form_tokens(...) -> dict[str, str]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L469)
```python
def get_post_form_tokens(
    self,
    cat: int | str,
    subcat: int | str,
    post: int,
    page: int | str | None = None,
) -> dict[str, str]
```
Extracts `hash_check`, `verifform`, `numrep`, and form inputs from the thread reply form.

#### [`post_reply(...) -> bool`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L512)
```python
def post_reply(
    self,
    cat: int,
    subcat: int,
    post: int,
    content: str,
    dry_run: bool = False,
) -> bool
```
Submits a reply to a thread. Automatically converts Unicode emojis to Twemoji CDN BBCode, checks for flood limits, and handles intermediate confirmation screens.

---

### Private Messaging Methods

#### [`list_mps(...) -> list[HFRPrivateMessage]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L599)
```python
def list_mps(
    self,
    page: int = 1,
    unread_only: bool = False,
) -> list[HFRPrivateMessage]
```
Fetches the user's private message inbox.

#### [`get_mp_page(...) -> Topic`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L667)
```python
def get_mp_page(
    self,
    mp_id: int,
    page: int = 1,
    user_resolver: Optional[bb.UserResolver] = None,
) -> Topic
```
Fetches a private message thread as a [`Topic`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L29) instance.

#### [`post_mp_reply(...) -> bool`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L692)
```python
def post_mp_reply(
    self,
    mp_id: int,
    recipient: str,
    content: str,
    dry_run: bool = False,
) -> bool
```
Sends a response inside an existing MP conversation.

---

### Wiki Smiley Methods

#### [`search_wiki_smilies(...) -> list[SmileyResult]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L747)
```python
def search_wiki_smilies(
    self,
    query: str,
    max_results: int = 15,
) -> list[SmileyResult]
```
Searches the community wiki smiley database via AJAX (`message-smi-mp-aj.php`).

#### [`get_smiley_keywords(...) -> list[str]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L786)
```python
def get_smiley_keywords(
    self,
    smiley_code: str,
) -> list[str]
```
Extracts all keywords and tags associated with a smiley code (e.g. `[:itm]`).

#### [`search_wiki_smilies_detailed(...) -> list[SmileyResult]`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L820)
```python
def search_wiki_smilies_detailed(
    self,
    query: str,
    max_results: int = 15,
) -> list[SmileyResult]
```
Performs a deep keyword search on `wikismilies.php`, populating the `keywords` field on returned [`SmileyResult`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L80) objects.

---

## 3. [`hfr.Topic`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L29)

Represents a forum topic or private message conversation.

```python
class Topic:
    def __init__(
        self,
        cat: int,
        subcat: int,
        post: int,
        title: str = "",
        max_page: int = 0,
        max_date: str = "1970-01-01",
        sticky: bool = False,
    ) -> None: ...
```

### Attributes & Properties

| Attribute | Type | Description |
| :--- | :--- | :--- |
| `cat` | `int` | Category ID (e.g. `13` for Discussions) |
| `subcat` | `int` | Subcategory ID (e.g. `430` for Bistrot) |
| `post` | `int` | Topic / Thread ID |
| `title` | `str` | Topic title |
| `max_page` | `int` | Highest page number found |
| `max_date` | `str` | Latest post date (`YYYY-MM-DD`) |
| `sticky` | `bool` | `True` if pinned/post-it |
| `messages` | `dict[str, SortedDict[str, Message]]` | Messages indexed by `date_str` and `msg_id` |
| `id` *(property)* | `str` | Canonical ID: `"{cat}#{subcat}#{post}"` |

### Methods

- [`load_page(page: int, session: Optional[Any] = None, user_resolver: Optional[bb.UserResolver] = None) -> dict`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L166): Fetches and parses HTML for a given page.
- [`parse_page_html(html_text: str, page: int = 1, user_resolver: Optional[bb.UserResolver] = None) -> dict`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L53): Parses raw HTML into messages.
- [`add_message(message: Message) -> None`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L153): Inserts a message into the chronological map.
- [`has_date(msg_date: str | date | datetime) -> bool`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L192): Checks if any message exists on date.
- [`messages_on_date(msg_date: str) -> Iterable[Message]`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L195): Yields all messages on that date.
- [`to_dict() -> dict`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L202): Serializes metadata to dictionary.
- [`from_dict(data: dict) -> Topic`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L210): Deserializes topic instance.

---

## 4. [`hfr.Message`](file:///home/roukine/workspaces/HFR/src/hfr/message.py#L16)

Represents a single forum post.

```python
class Message:
    def __init__(
        self,
        topic: Optional[Topic],
        id: int | str,
        posted_at: datetime,
        author: str,
        text: str,
        user_id: int = 0,
        ref: int = 1,
        signature: str = "",
        author_title: str = "",
    ) -> None: ...
```

### Attributes

| Attribute | Type | Description |
| :--- | :--- | :--- |
| `topic` | `Optional[Topic]` | Parent topic reference |
| `id` | `str` | Message numeric identifier |
| `posted_at` | `datetime` | Timestamp when posted |
| `author` | `str` | Username of poster |
| `text` | `str` | Clean post body converted to BBCode |
| `user_id` | `int` | Numeric user ID of author (`0` if unresolved) |
| `ref` | `int` | Absolute index in topic (`1` to total messages) |
| `signature` | `str` | Author signature in BBCode (stripped from body) |
| `author_title` | `str` | Author custom forum title / sub-label |

### Methods

- [`quote(text: str | None = None, ref: int | None = None, user_id: int | None = None) -> str`](file:///home/roukine/workspaces/HFR/src/hfr/message.py#L180): Constructs an HFR `[quotemsg=ID,ref,user_id]...[/quotemsg]` tag.
- [`to_dict() -> dict`](file:///home/roukine/workspaces/HFR/src/hfr/message.py#L191): Serializes message to dictionary.
- [`from_dict(topic: Optional[Topic], data: dict) -> Message`](file:///home/roukine/workspaces/HFR/src/hfr/message.py#L203): Deserializes message.

---

## 5. [`hfr.Category`](file:///home/roukine/workspaces/HFR/src/hfr/category.py#L271)

Category browsing and topic discovery.

```python
class Category:
    def __init__(self, id: int) -> None: ...
```

### Methods & Constants

- [`load_page(page: int) -> dict`](file:///home/roukine/workspaces/HFR/src/hfr/category.py#L282): Fetches topic listings for the category.
- [`parse_page_html(html_text: str) -> dict`](file:///home/roukine/workspaces/HFR/src/hfr/category.py#L301): Parses topic listings, detects sticky topics, and resolves subcategory slugs.
- [`CATEGORY_ID_INT_TO_STR`](file:///home/roukine/workspaces/HFR/src/hfr/category.py#L13): Dictionary mapping numeric IDs to category names (e.g. `13: "Discussions"`).
- [`CATSUBCAT_ID_STR_TO_INT`](file:///home/roukine/workspaces/HFR/src/hfr/category.py#L36): Subcategory name-to-ID mappings.

---

## 6. [`hfr.bb`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py)

BBCode conversion, formatting, and quote parsing module.

### Types
- `UserResolver`: `Union[dict[str, int], Callable[[str], Optional[int]]]`

### Functions

- [`html_to_bb(html_str: str, user_resolver: Optional[UserResolver] = None) -> str`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L161): Converts raw HTML into clean HFR BBCode.
- [`format_quote(message_id: int | str, text: str, ref: int = 1, user_id: int = 0) -> str`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L180): Builds `[quotemsg=ID,ref,user_id]text[/quotemsg]`.
- [`format_author_quote(author: str, text: str) -> str`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L191): Builds `[quote=author]text[/quote]`.
- [`parse_quotes(bbcode_text: str) -> list[ParsedQuote]`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L209): Parses all `[quotemsg]` and `[quote]` blocks into [`ParsedQuote`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L200) objects.
- [`extract_parent_quote_ids(bbcode_text: str) -> list[int]`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L248): Fast regex extractor for referenced message IDs.
- [`emoji_to_cdn_bb(text: str) -> str`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L298): Converts Unicode emojis into Twemoji CDN `[img]` tags.

---

## 7. Data Models

```python
@dataclass
class HFRPrivateMessage:
    id: str
    sender: str
    subject: str
    received_at: str
    is_unread: bool


@dataclass
class SmileyResult:
    code: str
    url: str
    name: str
    keywords: list[str] = field(default_factory=list)


@dataclass
class ParsedQuote:
    message_id: Optional[int] = None
    ref: int = 1
    user_id: int = 0
    author: Optional[str] = None
    text: str = ""
```
