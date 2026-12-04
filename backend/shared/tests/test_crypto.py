import pytest
from cryptography.exceptions import InvalidTag

from shared.crypto import decrypt, encrypt, hmac_digest, normalize_email, normalize_identity


def test_decrypt_returns_the_encrypted_text():
    assert decrypt(encrypt("12 rue des Lilas")) == "12 rue des Lilas"


def test_same_text_gives_different_tokens():
    assert encrypt("valeur") != encrypt("valeur")


def test_tampered_token_is_rejected():
    token = encrypt("valeur")
    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")

    with pytest.raises(InvalidTag):
        decrypt(tampered)


def test_token_without_known_prefix_is_rejected():
    with pytest.raises(ValueError, match="format"):
        decrypt("valeur en clair")


def test_token_from_another_key_is_rejected(settings):
    token = encrypt("valeur")
    settings.FIELD_ENCRYPTION_KEY = "another-test-only-key"

    with pytest.raises(InvalidTag):
        decrypt(token)


def test_hmac_depends_on_its_own_key(settings):
    digest = hmac_digest("valeur")
    settings.FIELD_HMAC_KEY = "another-test-only-key"

    assert hmac_digest("valeur") != digest


def test_normalize_email_ignores_case_and_spaces():
    assert normalize_email("  Jean.Dupont@Example.ORG ") == "jean.dupont@example.org"


def test_normalize_identity_ignores_case_accents_spaces_and_hyphens():
    assert normalize_identity("Le Gall", "Jean-Éric", "2015-03-02") == normalize_identity(
        "legall", "jean eric", "2015-03-02"
    )


def test_normalize_identity_keeps_parts_apart():
    assert normalize_identity("ab", "c") != normalize_identity("a", "bc")
