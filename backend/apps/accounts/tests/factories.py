"""Test data factories of the accounts module: fictitious data only."""

import factory

from apps.accounts.models import Permission, Role, RoleAssignment
from apps.people.tests.factories import PersonFactory


class PermissionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Permission
        django_get_or_create = ("code",)

    code = factory.Sequence(lambda n: f"permission_{n}")
    label = factory.Sequence(lambda n: f"Permission {n}")


class RoleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Role
        django_get_or_create = ("label",)

    label = factory.Sequence(lambda n: f"Rôle {n}")


class RoleAssignmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = RoleAssignment

    person = factory.SubFactory(PersonFactory)
    role = factory.SubFactory(RoleFactory)
