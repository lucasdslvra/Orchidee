import datetime
import secrets

import pytest
from django.contrib.auth import authenticate
from django.core.exceptions import FieldError
from django.db import IntegrityError
from django.db.models import TextField
from django.db.models.functions import Cast

from apps.people.models import Person
from apps.people.tests.factories import PersonFactory
from shared.crypto import decrypt

pytestmark = pytest.mark.django_db


def stored_value(person, field_name):
    """Valeur telle qu'elle est en base, sans passer par le déchiffrement du champ."""
    return (
        Person.objects.filter(pk=person.pk)
        .annotate(raw=Cast(field_name, output_field=TextField()))
        .values_list("raw", flat=True)
        .get()
    )


def test_protected_fields_are_encrypted_in_the_database():
    person = PersonFactory(email="camille@example.org", birth_date=datetime.date(2015, 3, 2))

    assert "camille" not in stored_value(person, "email")
    assert decrypt(stored_value(person, "email")) == "camille@example.org"
    assert decrypt(stored_value(person, "birth_date")) == "2015-03-02"


def test_protected_fields_are_decrypted_on_read():
    person = PersonFactory(email="camille@example.org", birth_date=datetime.date(2015, 3, 2))

    reloaded = Person.objects.get(pk=person.pk)

    assert reloaded.email == "camille@example.org"
    assert reloaded.birth_date == datetime.date(2015, 3, 2)


def test_lookup_on_an_encrypted_field_is_refused():
    with pytest.raises(FieldError):
        Person.objects.filter(email="camille@example.org").exists()


def test_isnull_lookup_on_an_encrypted_field_works():
    PersonFactory(phone=None)

    assert Person.objects.filter(phone__isnull=True).count() == 1


def test_person_is_found_by_email_whatever_the_case():
    person = PersonFactory(email="Camille@Example.org")

    assert Person.objects.get_by_natural_key(" camille@example.ORG") == person


def test_person_signs_in_with_email_and_password():
    password = secrets.token_urlsafe()
    person = Person.objects.create_user(
        email="camille@example.org", password=password, last_name="Martin"
    )

    assert authenticate(username="CAMILLE@example.org", password=password) == person
    assert authenticate(username="camille@example.org", password=password + "x") is None


def test_same_identity_is_refused_despite_accents_and_hyphens():
    birth_date = datetime.date(2015, 3, 2)
    PersonFactory(last_name="Le Gall", first_name="Jean-Éric", birth_date=birth_date)

    with pytest.raises(IntegrityError):
        PersonFactory(last_name="LEGALL", first_name="jean eric", birth_date=birth_date)


def test_uniqueness_key_is_empty_without_birth_date():
    first = PersonFactory(last_name="Martin", first_name="Camille", birth_date=None)
    second = PersonFactory(last_name="Martin", first_name="Camille", birth_date=None)

    assert first.uniqueness_key is None
    assert second.uniqueness_key is None


def test_uniqueness_key_is_emptied_on_anonymization():
    person = PersonFactory()

    person.is_anonymized = True
    person.save()

    assert person.uniqueness_key is None


def test_history_never_keeps_protected_values():
    person = PersonFactory()
    person.city = "Lyon"
    person.save()

    history_fields = {field.name for field in person.history.model._meta.get_fields()}

    assert person.history.count() == 2
    assert history_fields.isdisjoint({"email", "birth_date", "email_hash", "password", "notes"})
