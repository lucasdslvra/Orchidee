"""Fixtures shared by every app's tests."""

import pytest
from rest_framework.test import APIClient

from apps.people.tests.factories import PersonFactory


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def person(db):
    return PersonFactory()


@pytest.fixture
def authenticated_client(api_client, person):
    api_client.force_authenticate(user=person)
    return api_client
