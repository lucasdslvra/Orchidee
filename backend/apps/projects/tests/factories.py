"""Test data factories of the projects module: fictitious data only."""

import factory

from apps.people.tests.factories import PersonFactory
from apps.projects.models import (
    Participation,
    ParticipationStatus,
    Project,
    ProjectRole,
    ProjectType,
)


class ProjectTypeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProjectType
        django_get_or_create = ("label",)

    label = factory.Sequence(lambda n: f"Type de projet {n}")


class ProjectFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Project

    number = factory.Sequence(lambda n: f"P-2026-{n:04d}")
    title = factory.Faker("sentence", nb_words=4, locale="fr_FR")
    project_type = factory.SubFactory(ProjectTypeFactory)


class ProjectRoleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProjectRole
        django_get_or_create = ("code",)

    code = factory.Sequence(lambda n: f"role_{n}")
    label = factory.Sequence(lambda n: f"Rôle {n}")


class ParticipationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Participation

    project = factory.SubFactory(ProjectFactory)
    person = factory.SubFactory(PersonFactory)
    role = factory.SubFactory(ProjectRoleFactory)
    status = ParticipationStatus.REGISTERED
