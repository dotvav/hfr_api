"""Unit tests for HFR CLI commands."""

from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from hfr.cli import app
from hfr.client import HFRPrivateMessage, SmileyResult
from hfr.topic import Topic

runner = CliRunner()


def test_cli_categories():
    result = runner.invoke(app, ["categories"])
    assert result.exit_code == 0
    assert "Discussions" in result.output
    assert "Hardware" in result.output


def test_cli_info():
    with patch.object(Topic, "load_page") as mock_load:
        mock_load.return_value = {}
        result = runner.invoke(app, ["info", "13", "430", "12345"])
        assert result.exit_code == 0
        assert "13#430#12345" in result.output


def test_cli_auth_status_authenticated():
    with patch("hfr.cli._get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_client.is_logged_in.return_value = True
        mock_client.user_id = 123456
        mock_client.cookies_path = "/tmp/cookies.json"
        mock_get_client.return_value = mock_client

        result = runner.invoke(app, ["auth", "status"])
        assert result.exit_code == 0
        assert '"authenticated": true' in result.output
        assert "123456" in result.output


def test_cli_reply_dry_run():
    with patch("hfr.cli._get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_client.post_reply.return_value = True
        mock_get_client.return_value = mock_client

        result = runner.invoke(app, ["reply", "13", "430", "12345", "Test message", "--dry-run"])
        assert result.exit_code == 0
        mock_client.post_reply.assert_called_once_with(
            cat=13, subcat=430, post=12345, content="Test message", dry_run=True
        )


def test_cli_mp_list():
    with patch("hfr.cli._get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_client.list_mps.return_value = [
            HFRPrivateMessage(
                id="999",
                sender="Alice",
                subject="Test subject",
                received_at="15-09-2026",
                is_unread=True,
            )
        ]
        mock_get_client.return_value = mock_client

        result = runner.invoke(app, ["mp", "list", "--json"])
        assert result.exit_code == 0
        assert "Alice" in result.output
        assert "Test subject" in result.output


def test_cli_smiley_search():
    with patch("hfr.cli._get_client") as mock_get_client:
        mock_client = MagicMock()
        mock_client.search_wiki_smilies.return_value = [
            SmileyResult(code="[:koala]", url="https://example.com/koala.gif", name="Koala")
        ]
        mock_get_client.return_value = mock_client

        result = runner.invoke(app, ["smiley", "search", "koala", "--json"])
        assert result.exit_code == 0
        assert "[:koala]" in result.output
