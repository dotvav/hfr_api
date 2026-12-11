# Architecture & Internals

This document details the internal design, network layer, protocol mechanics, and data processing pipelines of `hfr-api`.

---

## 1. System Overview

`hfr-api` interfaces with the proprietary **MesDiscussions** forum engine powering [forum.hardware.fr](https://forum.hardware.fr). Because the forum does not offer an official REST/GraphQL API, `hfr-api` reverse-engineers the forum's HTTP endpoints, HTML templates, cookie-based session management, and BBCode serialization into a typed Python library.

```mermaid
flowchart TD
    subgraph App ["Application Layer"]
        CLI["hfr CLI (Typer / Rich)"]
        ClientApp["Python Application / Agent"]
    end

    subgraph Core ["hfr-api Core"]
        HFRClient["HFRClient<br/>(Session, Auth, Retries, Actions)"]
        Topic["Topic<br/>(Paging, Message Map, Metadata)"]
        Message["Message<br/>(Parsing, BBCode, Signatures)"]
        Category["Category<br/>(Category ID Maps, Topic Discovery)"]
        BB["bb Module<br/>(HTML to BBCode, Quotes, Emojis)"]
    end

    subgraph Network ["Network & Engine"]
        CurlSession["curl_cffi Session<br/>(Chrome124 Impersonation, HTTP/2)"]
        DiskCookies["JSON Cookie Store<br/>(~/.cache/cookies.json)"]
    end

    subgraph Remote ["forum.hardware.fr (MesDiscussions Engine)"]
        LoginEndpoint["login_validation.php<br/>login_redirection.php"]
        TopicEndpoint["forum2.php<br/>(Public Threads & MPs)"]
        PostEndpoint["bddpost.php<br/>(Replies & MPs)"]
        WikiEndpoint["message-smi-mp-aj.php<br/>wikismilies.php"]
    end

    CLI --> Topic
    ClientApp --> HFRClient
    ClientApp --> Category
    ClientApp --> Topic

    HFRClient --> CurlSession
    HFRClient --> DiskCookies
    HFRClient --> Topic
    HFRClient --> Message
    HFRClient --> BB

    Topic --> Message
    Topic --> BB
    Message --> BB

    CurlSession --> LoginEndpoint
    CurlSession --> TopicEndpoint
    CurlSession --> PostEndpoint
    CurlSession --> WikiEndpoint
```

---

## 2. Network & Session Management

### 2.1 Browser Impersonation (`curl_cffi`)
Forum protections and modern Web Application Firewalls (WAFs) reject standard Python `requests` or `urllib` signatures due to missing TLS fingerprints (JA3/JA4) and HTTP/2 pseudo-headers. 

`hfr-api` utilizes [`curl_cffi.requests.Session(impersonate="chrome")`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L117-L130) for all authenticated actions:
- Authentic TLS ClientHello extension order and cipher suites.
- HTTP/2 stream multiplexing and header compression.
- Consistent browser-matched default headers from `curl_cffi` (without hardcoded `User-Agent` mismatch) plus `Accept-Language: fr-FR,fr;q=0.9...`.

### 2.2 Transparent Session Reset & Exponential Backoff
Long-running applications (such as monitoring daemons, webhooks, or automation agents) frequently encounter dropped keep-alive sockets or stale TCP connections from upstream load balancers. 

`HFRClient` wraps all remote operations inside [`_execute_with_retry()`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L136-L176):
1. Executes the target callable.
2. Upon network exception (`curl: (35)`, `curl: (28)`, `SSL_connect: Connection closed abruptly`), calls [`reset_session()`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L128-L135).
3. `reset_session()` tears down stale socket pools while preserving authenticated session cookies (`md_user`, `md_passs`, `md_id`).
4. Re-attempts the call with exponential backoff (`initial_backoff * 2^(attempt - 1)`).

### 2.3 Cookie Persistence & Stale Account Invalidation
When [`cookies_path`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L213-L248) is configured:
- On successful login or profile fetch, cookies are dumped as JSON to disk.
- On initialization, cookies are read from disk.
- **Safety check**: If the stored cookie `md_user` does not match the configured `username`, the stale cookie file is purged immediately to prevent accidental cross-account actions.

---

## 3. MesDiscussions Authentication Protocol

MesDiscussions implements a two-step authentication sequence requiring an intermediate HTML meta-refresh:

```mermaid
sequenceDiagram
    autonumber
    participant Client as HFRClient
    participant Val as /login_validation.php
    participant Redir as /login_redirection.php
    participant Priv as /forum1.php?cat=prive

    Client->>Val: POST pseudo, password, config=hfr.inc
    Note over Val: Validates credentials and generates session tokens
    Val-->>Client: 200 OK with HTML <meta http-equiv="Refresh" url="login_redirection.php...">
    Client->>Redir: GET /login_redirection.php (Referer: login_validation.php)
    Note over Redir: Sets md_user, md_passs, md_id cookies
    Redir-->>Client: 200 OK / 302 Redirect
    Client->>Priv: GET /forum1.php?config=hfr.inc&cat=prive
    Note over Priv: Validates inbox access (Confirms authentication)
    Priv-->>Client: 200 OK (Inbox HTML)
```

---

## 4. Posting Mechanics & Form Tokens

Submitting a reply to a public thread or private message requires harvesting CSRF and anti-tamper tokens embedded in the page HTML:

1. **Token Extraction**:
   [`get_post_form_tokens()`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L469-L510) parses the live form:
   - `hash_check`: CSRF security hash.
   - `verifform`: Anti-bot form state token.
   - `numrep`: Reply index tracker.

2. **Emoji Sanitization**:
   Raw Unicode emojis are converted to Cloudflare Twemoji CDN BBCode (`[img]https://cdnjs.cloudflare.com/...[/img]`) via [`bb.emoji_to_cdn_bb()`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L247-L260). This prevents MesDiscussions from corrupting messages due to legacy ISO-8859-1 / Windows-1252 database encoding limits.

3. **Flood Protection Handling**:
   If the post interval is too short, MesDiscussions returns an error page containing `"Afin de prevenir les tentatives de flood"`. `post_reply()` catches this explicitly and logs the error without crashing.

4. **Intermediate Confirmation Screen Handling**:
   When new messages are posted while drafting, MesDiscussions renders an interstitial warning: *"Un ou plusieurs messages ont été postés pendant que vous rédigiez votre message"*.
   `hfr-api` detects this interstitial form, extracts the updated tokens, and confirms the submission automatically.

---

## 5. Quote Resolution & User Identity Engine

Forum quotes in MesDiscussions use the format:
```
[quotemsg=MESSAGE_ID,REF,USER_ID]Quote text[/quotemsg]
```

To reconstruct authentic citations:
- [`Message.from_lxml()`](file:///home/roukine/workspaces/HFR/src/hfr/message.py#L40-L171) parses:
  - `id`: Unique post ID (from `<a rel="nofollow" href="#t<ID>">`).
  - `user_id`: Numeric author ID (from `<a href=".../profil-<ID>.htm">`).
  - `ref`: Absolute 1-based index in thread (from `addflag.php` or `citer-` pagination).
  - `author_title`: Custom member sub-title / role.
  - `signature`: Stripped from post body and parsed separately.
- [`Topic.parse_page_html()`](file:///home/roukine/workspaces/HFR/src/hfr/topic.py#L53-L151) pre-scans all author profile links on the page into a local `{username: user_id}` dictionary. When [`bb.html_to_bb()`](file:///home/roukine/workspaces/HFR/src/hfr/bb.py#L161-L178) converts quoted HTML citations back to BBCode, it injects the resolved `user_id`.

### 5.1 Quote Chain Unrolling Algorithm
[`get_quote_chain()`](file:///home/roukine/workspaces/HFR/src/hfr/client.py#L434-L468) traverses conversations backwards:
1. Loads target message `#M` via `numreponse=M`.
2. Inspects BBCode for parent `[quotemsg=PARENT_ID,...]`.
3. Loads `PARENT_ID` and continues recursively up to `max_depth` (default: 10), preventing loops via a `visited_ids` set.
