import pytest

from maxo.enums import ChatType
from maxo.types import Message, MessageBody, Recipient
from maxo.utils import chatid_seq_to_mid, message_url, mid_to_chatid_seq
from tests.constants import NOW


@pytest.mark.parametrize(
    ("chat_id", "seq", "mid"),
    [
        (-71196681472709, 116341337478799028, "mid.ffffbf3f3b17753b019d53d47d1e1eb4"),
        (-(2**63), 0, "mid.80000000000000000000000000000000"),
        (2**63 - 1, 2**64 - 1, "mid.7fffffffffffffffffffffffffffffff"),
    ],
)
def test_mid_layout(chat_id: int, seq: int, mid: str) -> None:
    assert chatid_seq_to_mid(chat_id, seq) == mid
    assert mid_to_chatid_seq(mid) == (chat_id, seq)


def test_mid_accepts_uppercase_hex_digits() -> None:
    assert mid_to_chatid_seq("mid.FFFFFFFFFFFFFFFF000000000000000A") == (-1, 10)


@pytest.mark.parametrize(
    "mid",
    [
        "0" * 32,
        "MID." + "0" * 32,
        "mid:" + "0" * 32,
        "mid." + "0" * 31,
        "mid." + "0" * 33,
        "mid." + "0" * 32 + "\n",
        "mid." + "00 " * 10 + "00",
        "mid.+" + "0" * 31,
        "mid.g" + "0" * 31,
        "mid.١" + "0" * 31,
        pytest.param("mid." + "0" * 100_000, id="oversized"),
    ],
)
def test_mid_rejects_malformed_input(mid: str) -> None:
    with pytest.raises(ValueError, match=r"^Invalid message ID$"):
        mid_to_chatid_seq(mid)


@pytest.mark.parametrize(
    ("chat_id", "seq"),
    [(-(2**63) - 1, 0), (2**63, 0), (0, -1), (0, 2**64)],
)
def test_mid_rejects_overflow(chat_id: int, seq: int) -> None:
    with pytest.raises(OverflowError):
        chatid_seq_to_mid(chat_id, seq)


def test_message_url_uses_recipient_and_sequence_even_if_mid_disagrees() -> None:
    message = Message(
        body=MessageBody(
            mid="mid.00000000000000010000000000000002",
            seq=116341337478799028,
        ),
        recipient=Recipient(chat_type=ChatType.CHAT, chat_id=-71196681472709),
        timestamp=NOW,
    )
    assert message_url(message) == "https://max.ru/c/-71196681472709/AZ1T1H0eHrQ"

    message.recipient = Recipient(chat_type=ChatType.DIALOG)
    assert message_url(message) is None
