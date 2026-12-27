import pytest

from maxo.serialization import get_retort
from maxo.types import ContactAttachmentPayload
from maxo.utils import parse_vcf_info


def test_contact_properties_keep_wire_data_unchanged() -> None:
    card = (
        "BEGIN:VCARD\r\nVERSION:3.0\r\nTEL;TYPE=cell:79990000000\r\n"
        "FN:Ivan Ivanov\r\nEND:VCARD\r\n"
    )
    retort = get_retort()
    payload = retort.load({"vcf_info": card}, ContactAttachmentPayload)

    assert (payload.phone, payload.full_name) == ("79990000000", "Ivan Ivanov")
    assert retort.dump(payload) == {"vcf_info": card}

    payload.vcf_info = "BEGIN:VCARD\nFN:Анна\nEND:VCARD"
    assert (payload.phone, payload.full_name) == (None, "Анна")


def test_vcf_preserves_phone_format_and_field_order() -> None:
    info = parse_vcf_info(
        "begin:vcard\n"
        "TEL:  \n"
        'item1.Tel;TYPE=cell;X-LABEL="Home: mobile":+1 (234) 567-890\n'
        "TEL;VALUE=uri:tel:+1-555-0101;ext=42\n"
        "EMAIL:one@example.org\n"
        "EMAIL:two@example.org\n"
        "URL:https://example.org\n"
        "end:vcard",
    )

    assert info.phone == "+1 (234) 567-890"
    assert info.phones == ["+1 (234) 567-890", "+1-555-0101;ext=42"]
    assert info.full_name is None
    assert info.fields["EMAIL"] == ["one@example.org", "two@example.org"]
    assert info.fields["URL"] == ["https://example.org"]


def test_vcf_unfolds_lines_before_decoding_escaped_name() -> None:
    info = parse_vcf_info(
        "BEGIN:VCARD\r\n"
        "fn;LANGUAGE=ru:Ива\r\n нов\\, Иван\\; А.\\nОтдел \\\\1\r\n"
        "TEL:+123\r\n\t45\r\n"
        "END:VCARD",
    )

    assert info.full_name == "Иванов, Иван; А.\nОтдел \\1"
    assert info.phone == "+12345"


@pytest.mark.parametrize(
    "payload",
    [
        ContactAttachmentPayload(),
        ContactAttachmentPayload(vcf_info=None),
        ContactAttachmentPayload(vcf_info=""),
        ContactAttachmentPayload(vcf_info="FN:Иван\nTEL:123"),
        ContactAttachmentPayload(vcf_info="BEGIN:VCARD\nFN:Иван\nTEL:123"),
        ContactAttachmentPayload(
            vcf_info="BEGIN:VCARD\nFN:\nTEL\nN:Иван\nEND:VCARD",
        ),
        ContactAttachmentPayload(
            vcf_info="BEGIN:VCARD\nFN:Иван\nBEGIN:VCARD\nTEL:123\nEND:VCARD",
        ),
    ],
)
def test_missing_or_malformed_contact(payload: ContactAttachmentPayload) -> None:
    assert payload.phone is None
    assert payload.full_name is None
    assert parse_vcf_info(payload.vcf_info).phones == []


def test_vcf_does_not_combine_contacts() -> None:
    info = parse_vcf_info(
        "BEGIN:VCARD\nFN:Анна\nEND:VCARD\nBEGIN:VCARD\nFN:Иван\nTEL:123\nEND:VCARD",
    )

    assert info.full_name == "Анна"
    assert info.phone is None


def test_vcf_skips_encoded_fields_and_keeps_plain_values() -> None:
    info = parse_vcf_info(
        "BEGIN:VCARD\n"
        "FN;encoding=quoted-printable:=4A=61=6E=65=\n"
        "TEL:999\n"
        "TEL; ENCODING = b:MTIz\n"
        "TEL:123\n"
        "END:VCARD",
    )

    assert info.full_name is None
    assert info.phones == ["123"]


def test_vcf_distinguishes_quoted_text_from_encoding_parameter() -> None:
    info = parse_vcf_info(
        "BEGIN:VCARD\n"
        'FN;X-LABEL="Home: phone;encoding=plain":Jane\n'
        'TEL;X-LABEL="Home;ENCODING=plain":555\n'
        'TEL;X-LABEL="Office;phone";ENCODING=B:MTIz\n'
        "END:VCARD",
    )

    assert info.full_name == "Jane"
    assert info.phones == ["555"]
