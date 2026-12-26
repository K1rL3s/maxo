import hashlib
import ssl

from maxo.bot.client import CA_CERT_PATH


def test_ca_bundle_contains_only_russian_trusted_root_ca() -> None:
    pem = CA_CERT_PATH.read_text(encoding="ascii")
    assert pem.count("-----BEGIN CERTIFICATE-----") == 1
    der = ssl.PEM_cert_to_DER_cert(pem)
    assert hashlib.sha256(der).hexdigest() == (
        "d26d2d0231b7c39f92cc738512ba54103519e4405d68b5bd703e9788ca8ecf31"
    )
