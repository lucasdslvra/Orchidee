"""Test data factories of the gdpr module: fictitious data only."""

import factory

from apps.gdpr.models import AuditLog


class AuditLogFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AuditLog

    action = "update"
    object_type = "people.person"
    object_id = factory.Sequence(str)
