"""Encryption of protected fields (AES-256-GCM) and search fingerprints (HMAC-SHA256).

Les apps n'appellent pas ce module directement : elles utilisent les champs de
shared.fields. Seuls les modèles qui calculent une empreinte (identifiant, clé
d'unicité) appellent hmac_digest et les fonctions de normalisation.
"""

import base64
import hashlib
import hmac
import os
import unicodedata

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

# Préfixe de format : un futur changement de clé ou d'algorithme saura lire l'ancien.
FORMAT_PREFIX = "v1:"
NONCE_SIZE = 12


def _key(setting_name: str) -> bytes:
    secret = getattr(settings, setting_name, "")
    if not secret:
        raise ImproperlyConfigured(f"{setting_name} is not set.")
    # La variable d'environnement est une phrase secrète longue : SHA-256 la ramène
    # aux 32 octets qu'attend AES-256 (et donne une clé HMAC de taille fixe).
    return hashlib.sha256(secret.encode()).digest()


def encrypt(plaintext: str) -> str:
    """Chiffre un texte ; deux chiffrements du même texte donnent deux jetons différents."""
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(_key("FIELD_ENCRYPTION_KEY")).encrypt(nonce, plaintext.encode(), None)
    return FORMAT_PREFIX + base64.b64encode(nonce + ciphertext).decode("ascii")


def decrypt(token: str) -> str:
    """Déchiffre un jeton produit par encrypt ; lève une erreur s'il a été altéré."""
    if not token.startswith(FORMAT_PREFIX):
        raise ValueError("Unknown encrypted value format.")
    raw = base64.b64decode(token.removeprefix(FORMAT_PREFIX))
    nonce, ciphertext = raw[:NONCE_SIZE], raw[NONCE_SIZE:]
    return AESGCM(_key("FIELD_ENCRYPTION_KEY")).decrypt(nonce, ciphertext, None).decode()


def hmac_digest(value: str) -> str:
    """Empreinte HMAC-SHA256 (hexadécimal), avec une clé distincte de celle du chiffrement."""
    return hmac.new(_key("FIELD_HMAC_KEY"), value.encode(), hashlib.sha256).hexdigest()


def normalize_email(email: str) -> str:
    """Forme canonique d'une adresse e-mail, base de l'identifiant de connexion."""
    return email.strip().lower()


def normalize_identity(*parts: str) -> str:
    """Forme canonique de nom + prénom + date de naissance (RG-F1.3-01).

    Minuscules, sans accents, sans espaces ni tirets : « Jean-Éric » et « jean eric »
    donnent la même clé d'unicité.
    """
    normalized = []
    for part in parts:
        decomposed = unicodedata.normalize("NFKD", part)
        without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
        normalized.append(without_accents.lower().replace(" ", "").replace("-", ""))
    # Séparateur : « ab » + « c » ne doit pas donner la même clé que « a » + « bc ».
    return "|".join(normalized)
