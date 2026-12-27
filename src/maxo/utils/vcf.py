import re
from dataclasses import dataclass

from maxo.omit import Omittable, is_defined

_LINE = re.compile(r"^.*(?:\n[ \t].*)*+", re.MULTILINE)
_FIELD = re.compile(
    r'(?:[a-zA-Z0-9-]+\.)?([a-zA-Z0-9-]+)(;(?:[^":]++|"[^"]*")*+)?:(.*)',
)


@dataclass(slots=True)
class VcfInfo:
    fields: dict[str, list[str]]

    @property
    def full_name(self) -> str | None:
        names = self.fields.get("FN")
        return names[0] if names else None

    @property
    def phones(self) -> list[str]:
        return self.fields.get("TEL", [])

    @property
    def phone(self) -> str | None:
        phones = self.phones
        return phones[0] if phones else None


def parse_vcf_info(vcf_info: Omittable[str | None]) -> VcfInfo:
    if not is_defined(vcf_info):
        return VcfInfo({})

    fields: dict[str, list[str]] = {}
    in_card = False
    continued = False
    for folded in _LINE.finditer(vcf_info):
        line = re.sub(r"\r?\n[ \t]", "", folded[0].removesuffix("\r"))
        if continued:
            continued = line.endswith("=")
            continue
        marker = line.upper()
        if not in_card:
            in_card = marker == "BEGIN:VCARD"
            continue
        if marker == "END:VCARD":
            return VcfInfo(fields)
        if marker == "BEGIN:VCARD":
            break

        match = _FIELD.fullmatch(line)
        if not match:
            continue
        name, params, value = match.groups("")
        if params and (encoding := _encoding(params)) is not None:
            continued = encoding == "QUOTED-PRINTABLE" and value.endswith("=")
            continue
        name = name.upper()
        value = value.strip()
        if name == "FN":
            value = re.sub(
                r"\\([nN\\,;])",
                lambda m: "\n" if m[1] in "nN" else m[1],
                value,
            )
        elif name == "TEL" and value[:4].lower() == "tel:":
            value = value[4:].strip()
        if value:
            fields.setdefault(name, []).append(value)

    return VcfInfo({})


def _encoding(params: str) -> str | None:
    for param in re.finditer(r';((?:[^";]++|"[^"]*")*+)', params):
        name, _, value = param[1].partition("=")
        if name.strip().upper() == "ENCODING":
            return value.strip().strip('"').upper()
    return None
