import pytest
from django.db import IntegrityError

from apps.documents.tests.factories import DocumentFactory
from apps.people.tests.factories import PersonFactory

pytestmark = pytest.mark.django_db


def test_document_with_one_owner_is_accepted():
    assert DocumentFactory().pk is not None


def test_document_without_owner_is_refused():
    with pytest.raises(IntegrityError):
        DocumentFactory(project=None)


def test_document_with_two_owners_is_refused():
    with pytest.raises(IntegrityError):
        DocumentFactory(person=PersonFactory())
