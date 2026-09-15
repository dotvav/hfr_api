"""hfr_api: A Python library to interface with forum.hardware.fr"""

from . import bb
from .bb import ParsedQuote, UserResolver
from .category import Category
from .client import HFRClient, HFRPrivateMessage, SmileyResult, extract_user_id_from_html
from .message import Message
from .topic import Topic

__all__ = [
    "Category",
    "HFRClient",
    "HFRPrivateMessage",
    "Message",
    "ParsedQuote",
    "SmileyResult",
    "Topic",
    "UserResolver",
    "bb",
    "extract_user_id_from_html",
]
