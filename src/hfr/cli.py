"""Command-Line Interface (CLI) for forum.hardware.fr interaction."""

import json
import os
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeRemainingColumn
from rich.table import Table

from .category import CATEGORY_ID_INT_TO_STR, Category
from .client import HFRClient
from .topic import Topic

app = typer.Typer(help="HFR CLI: Interact with forum.hardware.fr from your terminal.", no_args_is_help=True)
auth_app = typer.Typer(help="Manage authentication and session cookies.", no_args_is_help=True)
mp_app = typer.Typer(help="List, read, and reply to Private Messages.", no_args_is_help=True)
smiley_app = typer.Typer(help="Search and inspect custom Wiki Smilies.", no_args_is_help=True)

app.add_typer(auth_app, name="auth")
app.add_typer(mp_app, name="mp")
app.add_typer(smiley_app, name="smiley")

# Use stderr for status/logging to keep stdout clean for JSON pipes
err_console = Console(stderr=True)
console = Console()


def _get_client(
    username: Optional[str] = None,
    password: Optional[str] = None,
    cookies_path: Optional[str] = None,
) -> HFRClient:
    u = username or os.environ.get("HFR_USERNAME", "")
    p = password or os.environ.get("HFR_PASSWORD", "")
    cp_str = cookies_path or os.environ.get("HFR_COOKIES_PATH", "~/.cache/hfr/cookies.json")
    cp = Path(cp_str).expanduser() if cp_str else None
    return HFRClient(username=u, password=p, cookies_path=cp)


# --- Category & Topic Commands ---


@app.command(name="categories")
def list_categories() -> None:
    """List all supported forum category names and numeric IDs."""
    table = Table(title="HFR Forum Categories")
    table.add_column("Category ID", justify="right", style="cyan")
    table.add_column("Category Name", style="magenta")

    for cat_id, cat_name in sorted(CATEGORY_ID_INT_TO_STR.items(), key=lambda x: x[0]):
        table.add_row(str(cat_id), cat_name)

    console.print(table)


@app.command(name="category")
def view_category(
    cat_id: int = typer.Argument(..., help="Numeric category ID (e.g. 13 for Discussions)."),
    page: int = typer.Option(1, "--page", "-p", help="Page number to load."),
    json_output: bool = typer.Option(False, "--json", help="Output raw JSON array of topics."),
) -> None:
    """Browse topic listings within a forum category."""
    if cat_id not in CATEGORY_ID_INT_TO_STR:
        err_console.print(
            f"[bold red]Error:[/bold red] Unknown category ID {cat_id}. Run 'hfr categories' to view all."
        )
        raise typer.Exit(code=1)

    cat = Category(cat_id)
    with err_console.status(f"[bold green]Loading Category {cat_id} page {page}..."):
        result = cat.load_page(page=page)

    if json_output:
        topics_data = [t.to_dict() for t in cat.topics]
        console.print_json(data={"category_id": cat_id, "page": page, "topics": topics_data, "meta": result})
        return

    table = Table(title=f"Category {cat_id} ({CATEGORY_ID_INT_TO_STR[cat_id]}) - Page {page}")
    table.add_column("Subcat", justify="right", style="cyan")
    table.add_column("Post ID", justify="right", style="green")
    table.add_column("Pages", justify="right", style="yellow")
    table.add_column("Latest Date", style="blue")
    table.add_column("Sticky", justify="center")

    for topic in cat.topics:
        sticky_str = "[bold red]PINNED[/bold red]" if topic.sticky else ""
        table.add_row(str(topic.subcat), str(topic.post), str(topic.max_page), topic.max_date, sticky_str)

    console.print(table)


@app.command(name="info")
def topic_info(
    cat: int = typer.Argument(..., help="Category ID."),
    subcat: int = typer.Argument(..., help="Subcategory ID."),
    post: int = typer.Argument(..., help="Topic/Post ID."),
) -> None:
    """Retrieve metadata about a topic as JSON."""
    topic = Topic(cat=cat, subcat=subcat, post=post)
    try:
        with err_console.status("[bold green]Fetching topic info..."):
            topic.load_page(1)
        console.print_json(data=topic.to_dict())
    except Exception as e:
        err_console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(code=1) from e


@app.command(name="dump")
def topic_dump(
    cat: int = typer.Argument(..., help="Category ID."),
    subcat: int = typer.Argument(..., help="Subcategory ID."),
    post: int = typer.Argument(..., help="Topic/Post ID."),
    output: str = typer.Argument(..., help="Output file path, or '-' for stdout."),
    page: Optional[int] = typer.Option(None, "--page", "-p", help="Specific page number to dump."),
) -> None:
    """Dump the content of a topic (all messages or a specific page) to JSON."""
    topic = Topic(cat=cat, subcat=subcat, post=post)
    try:
        with err_console.status("[bold green]Fetching metadata and page 1..."):
            topic.load_page(1)

        if page is not None:
            if page != 1:
                with err_console.status(f"[bold green]Fetching page {page}..."):
                    topic = Topic(cat=cat, subcat=subcat, post=post)
                    topic.load_page(page)
        elif topic.max_page > 1:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("{task.percentage:>3.0f}%"),
                TimeRemainingColumn(),
                console=err_console,
            ) as progress:
                task = progress.add_task(f"[cyan]Downloading {topic.max_page} pages...", total=topic.max_page)
                progress.update(task, completed=1)

                for p in range(2, topic.max_page + 1):
                    topic.load_page(p)
                    progress.update(task, advance=1)

        data = topic.to_dict()
        data["messages"] = []
        for _date_str, messages_by_id in topic.messages.items():
            for _msg_id, message in messages_by_id.items():
                data["messages"].append(message.to_dict())

        if output == "-":
            console.print_json(data=data)
        else:
            with open(output, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            err_console.print(
                f"[bold green]Successfully wrote {len(data['messages'])} messages to {output}[/bold green]"
            )

    except Exception as e:
        err_console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(code=1) from e


@app.command(name="quote-chain")
def quote_chain(
    cat: int = typer.Argument(..., help="Category ID."),
    subcat: int = typer.Argument(..., help="Subcategory ID."),
    post: int = typer.Argument(..., help="Topic ID."),
    msg_id: int = typer.Argument(..., help="Target message ID."),
    max_depth: int = typer.Option(10, "--max-depth", "-d", help="Max ancestor levels to traverse."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to session cookies file."),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON array."),
) -> None:
    """Traverse and unroll the parent citation chain for a message."""
    client = _get_client(cookies_path=cookies_path)
    try:
        with err_console.status(f"[bold green]Traversing quote chain for #{msg_id}..."):
            chain = client.get_quote_chain(cat=cat, subcat=subcat, post=post, msg_id=msg_id, max_depth=max_depth)

        if json_output:
            console.print_json(data=[m.to_dict() for m in chain])
            return

        if not chain:
            err_console.print(f"[yellow]No messages found in quote chain for #{msg_id}.[/yellow]")
            return

        console.print(f"\n[bold green]Found {len(chain)} levels of conversation history:[/bold green]\n")
        for idx, msg in enumerate(reversed(chain), start=1):
            console.print(f"[bold cyan]Level {idx}[/bold cyan] - @{msg.author} (#{msg.id} on {msg.posted_at}):")
            console.print(f"  {msg.text}\n")

    except Exception as e:
        err_console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(code=1) from e


@app.command(name="reply")
def post_reply(
    cat: int = typer.Argument(..., help="Category ID."),
    subcat: int = typer.Argument(..., help="Subcategory ID."),
    post: int = typer.Argument(..., help="Topic ID."),
    content: str = typer.Argument(..., help="Message content in BBCode / text."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Simulate submission without posting."),
    username: Optional[str] = typer.Option(None, "--username", "-u", help="HFR username."),
    password: Optional[str] = typer.Option(None, "--password", "-p", help="HFR password."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to session cookies file."),
) -> None:
    """Post a reply to a public thread."""
    client = _get_client(username=username, password=password, cookies_path=cookies_path)
    try:
        with err_console.status("[bold green]Submitting reply..."):
            success = client.post_reply(cat=cat, subcat=subcat, post=post, content=content, dry_run=dry_run)

        if success:
            mode_str = "[DRY-RUN] " if dry_run else ""
            err_console.print(
                f"[bold green]{mode_str}Reply submitted successfully to topic {cat}#{subcat}#{post}![/bold green]"
            )
        else:
            err_console.print("[bold red]Failed to submit reply.[/bold red]")
            raise typer.Exit(code=1)
    except Exception as e:
        err_console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(code=1) from e


# --- Auth Commands ---


@auth_app.command(name="login")
def auth_login(
    username: Optional[str] = typer.Option(None, "--username", "-u", help="HFR username."),
    password: Optional[str] = typer.Option(None, "--password", "-p", help="HFR password (prompted if omitted)."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Target cookie file path."),
) -> None:
    """Authenticate to forum.hardware.fr and save session cookies."""
    u = username or typer.prompt("Username")
    p = password or typer.prompt("Password", hide_input=True)
    client = _get_client(username=u, password=p, cookies_path=cookies_path)

    with err_console.status(f"[bold green]Authenticating as {u}..."):
        success = client.login(force=True)

    if success:
        err_console.print(f"[bold green]Successfully logged in as {u}! (User ID: {client.user_id})[/bold green]")
        if client.cookies_path:
            err_console.print(f"Session cookies saved to: {client.cookies_path}")
    else:
        err_console.print(f"[bold red]Failed to authenticate as {u}.[/bold red]")
        raise typer.Exit(code=1)


@auth_app.command(name="status")
def auth_status(
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to cookies file."),
) -> None:
    """Check current authentication status and user ID."""
    client = _get_client(cookies_path=cookies_path)
    with err_console.status("[bold green]Verifying session..."):
        logged_in = client.is_logged_in()

    if logged_in:
        uid = client.user_id
        console.print_json(data={"authenticated": True, "user_id": uid, "cookies_path": str(client.cookies_path)})
    else:
        console.print_json(data={"authenticated": False, "user_id": 0, "cookies_path": str(client.cookies_path)})
        raise typer.Exit(code=1)


# --- Private Messaging Commands ---


@mp_app.command(name="list")
def mp_list(
    page: int = typer.Option(1, "--page", "-p", help="Inbox page number."),
    unread_only: bool = typer.Option(False, "--unread-only", "-u", help="Show only unread messages."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to cookies file."),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON."),
) -> None:
    """List private messages from your inbox."""
    client = _get_client(cookies_path=cookies_path)
    with err_console.status("[bold green]Fetching private messages..."):
        mps = client.list_mps(page=page, unread_only=unread_only)

    if json_output:
        console.print_json(
            data=[
                {
                    "id": m.id,
                    "sender": m.sender,
                    "subject": m.subject,
                    "received_at": m.received_at,
                    "is_unread": m.is_unread,
                }
                for m in mps
            ]
        )
        return

    table = Table(title=f"Private Messages Inbox (Page {page})")
    table.add_column("ID", justify="right", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Sender", style="magenta")
    table.add_column("Subject", style="white")
    table.add_column("Date", style="blue")

    for pm in mps:
        status = "[bold green]UNREAD[/bold green]" if pm.is_unread else "[dim]READ[/dim]"
        table.add_row(pm.id, status, pm.sender, pm.subject, pm.received_at)

    console.print(table)


@mp_app.command(name="read")
def mp_read(
    mp_id: int = typer.Argument(..., help="Private message thread ID."),
    page: int = typer.Option(1, "--page", "-p", help="Page number of the MP thread."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to cookies file."),
    json_output: bool = typer.Option(False, "--json", help="Output thread as JSON."),
) -> None:
    """Read a private message conversation thread."""
    client = _get_client(cookies_path=cookies_path)
    with err_console.status(f"[bold green]Loading MP #{mp_id}..."):
        thread = client.get_mp_page(mp_id=mp_id, page=page)

    if json_output:
        data = thread.to_dict()
        data["messages"] = [m.to_dict() for msgs in thread.messages.values() for m in msgs.values()]
        console.print_json(data=data)
        return

    console.print(f"\n[bold cyan]PM Thread #{mp_id}:[/bold cyan] [bold white]{thread.title}[/bold white]\n")
    for date_str, msgs in thread.messages.items():
        console.print(f"[dim]--- Date: {date_str} ---[/dim]")
        for msg in msgs.values():
            console.print(f"[bold magenta]@{msg.author}[/bold magenta] [dim]({msg.posted_at}):[/dim]")
            console.print(f"{msg.text}\n")


@mp_app.command(name="reply")
def mp_reply(
    mp_id: int = typer.Argument(..., help="Private message thread ID."),
    recipient: str = typer.Argument(..., help="Recipient username."),
    content: str = typer.Argument(..., help="Reply content."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Simulate reply without submitting."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to cookies file."),
) -> None:
    """Send a reply to a private message thread."""
    client = _get_client(cookies_path=cookies_path)
    with err_console.status(f"[bold green]Replying to MP #{mp_id}..."):
        success = client.post_mp_reply(mp_id=mp_id, recipient=recipient, content=content, dry_run=dry_run)

    if success:
        mode_str = "[DRY-RUN] " if dry_run else ""
        err_console.print(f"[bold green]{mode_str}Successfully replied to MP #{mp_id} (to @{recipient})![/bold green]")
    else:
        err_console.print(f"[bold red]Failed to reply to MP #{mp_id}.[/bold red]")
        raise typer.Exit(code=1)


# --- Smiley Commands ---


@smiley_app.command(name="search")
def smiley_search(
    query: str = typer.Argument(..., help="Smiley keyword or name to search (e.g. 'koala', '[:itm]')."),
    max_results: int = typer.Option(15, "--limit", "-n", help="Maximum results to return."),
    detailed: bool = typer.Option(False, "--detailed", "-d", help="Perform deep search with keywords."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to cookies file."),
    json_output: bool = typer.Option(False, "--json", help="Output results as JSON."),
) -> None:
    """Search community Wiki Smilies by keyword."""
    client = _get_client(cookies_path=cookies_path)
    with err_console.status(f"[bold green]Searching smilies for '{query}'..."):
        if detailed:
            results = client.search_wiki_smilies_detailed(query=query, max_results=max_results)
        else:
            results = client.search_wiki_smilies(query=query, max_results=max_results)

    if json_output:
        console.print_json(
            data=[{"code": s.code, "name": s.name, "url": s.url, "keywords": s.keywords} for s in results]
        )
        return

    table = Table(title=f"Wiki Smilies Search Results for '{query}'")
    table.add_column("Code", style="cyan")
    table.add_column("Name", style="magenta")
    table.add_column("URL", style="dim")
    if detailed:
        table.add_column("Keywords", style="yellow")

    for smi in results:
        if detailed:
            table.add_row(smi.code, smi.name, smi.url, ", ".join(smi.keywords))
        else:
            table.add_row(smi.code, smi.name, smi.url)

    console.print(table)


@smiley_app.command(name="tags")
def smiley_tags(
    code: str = typer.Argument(..., help="Smiley code (e.g. '[:itm]', 'itm')."),
    cookies_path: Optional[str] = typer.Option(None, "--cookies-path", help="Path to cookies file."),
    json_output: bool = typer.Option(False, "--json", help="Output tags as JSON."),
) -> None:
    """Fetch registered keyword tags for a specific smiley."""
    client = _get_client(cookies_path=cookies_path)
    with err_console.status(f"[bold green]Fetching tags for '{code}'..."):
        tags = client.get_smiley_keywords(code)

    if json_output:
        console.print_json(data={"code": code, "tags": tags})
        return

    if tags:
        console.print(f"[bold cyan]Tags for {code}:[/bold cyan] {', '.join(tags)}")
    else:
        err_console.print(f"[yellow]No tags found for smiley '{code}'.[/yellow]")


if __name__ == "__main__":
    app()
