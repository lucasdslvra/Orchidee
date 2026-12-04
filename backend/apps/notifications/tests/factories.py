"""Test data factories of the notifications module: fictitious data only."""

import factory

from apps.notifications.models import Alert, AlertType
from apps.people.tests.factories import PersonFactory


class AlertTypeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AlertType
        django_get_or_create = ("code",)

    code = factory.Sequence(lambda n: f"alert_{n}")
    label = factory.Sequence(lambda n: f"Alerte {n}")


class AlertFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Alert

    recipient = factory.SubFactory(PersonFactory)
    alert_type = factory.SubFactory(AlertTypeFactory)
    message = factory.Faker("sentence", locale="fr_FR")
