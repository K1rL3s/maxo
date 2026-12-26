import re
from dataclasses import dataclass

from maxo.omit import Omittable, is_defined

_FIELD = re.compile(r'(?:[a-zA-Z0-9-]+\.)?([a-zA-Z0-9-]+)(;(?:[^":]|"[^"]*")*)?:(.*)')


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
    unfolded = re.sub(r"\n[ \t]", "", vcf_info.replace("\r\n", "\n"))
    for line in unfolded.split("\n"):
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
        if params and ";ENCODING=" in re.sub(r'"[^"]*"', '""', params).upper():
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
