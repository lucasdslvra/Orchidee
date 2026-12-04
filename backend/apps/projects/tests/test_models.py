import datetime

import pytest
from django.db import IntegrityError

from apps.projects.tests.factories import ProjectFactory

pytestmark = pytest.mark.django_db


def test_project_cannot_be_completed_without_medical_validation():
    with pytest.raises(IntegrityError):
        ProjectFactory(completed_on=datetime.date(2026, 6, 1), medical_validation_on=None)


def test_project_completed_after_medical_validation_is_accepted():
    project = ProjectFactory(
        medical_validation_on=datetime.date(2026, 5, 1), completed_on=datetime.date(2026, 6, 1)
    )

    assert project.pk is not None
