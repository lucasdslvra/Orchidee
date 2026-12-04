"""Model field types for protected data: the only way an app stores them (CONVENTIONS.md §4)."""

import datetime

from django.db import models

from shared.crypto import decrypt, encrypt


class EncryptedFieldMixin:
    """Chiffre la valeur à l'écriture et la déchiffre à la lecture.

    La colonne est toujours de type text. Le chiffrement étant aléatoire, aucune
    recherche n'est possible sur la colonne : seul le test « isnull » est accepté.
    Pour retrouver une valeur, passer par une empreinte HMAC (HmacField).
    """

    def get_internal_type(self):
        return "TextField"

    def to_text(self, value) -> str:
        return str(value)

    def from_text(self, text: str):
        return text

    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        return self.from_text(decrypt(value))

    def get_db_prep_value(self, value, connection, prepared=False):
        if not prepared:
            value = self.get_prep_value(value)
        if value is None:
            return None
        return encrypt(self.to_text(value))

    def get_lookup(self, lookup_name):
        # Un filtre « exact » ou « icontains » ne trouverait jamais rien : on le refuse
        # plutôt que de renvoyer silencieusement une liste vide.
        if lookup_name == "isnull":
            return super().get_lookup(lookup_name)
        return None

    def get_transform(self, lookup_name):
        return None


class EncryptedCharField(EncryptedFieldMixin, models.CharField):
    """Texte court chiffré ; max_length limite le texte en clair, pas la colonne."""


class EncryptedTextField(EncryptedFieldMixin, models.TextField):
    """Texte long chiffré."""


class EncryptedDateField(EncryptedFieldMixin, models.DateField):
    """Date chiffrée, stockée au format ISO avant chiffrement."""

    def to_text(self, value) -> str:
        return value.isoformat()

    def from_text(self, text: str):
        return datetime.date.fromisoformat(text)


class HmacField(models.CharField):
    """Empreinte HMAC-SHA256 en hexadécimal, calculée par le modèle, jamais saisie."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 64)
        kwargs.setdefault("editable", False)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        if kwargs.get("max_length") == 64:
            del kwargs["max_length"]
        if kwargs.get("editable") is False:
            del kwargs["editable"]
        return name, path, args, kwargs
