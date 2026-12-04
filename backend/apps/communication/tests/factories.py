"""Test data factories of the communication module: fictitious data only."""

import factory

from apps.communication.models import Message
from apps.people.tests.factories import PersonFactory


class MessageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Message

    channel = "email"
    subject = factory.Faker("sentence", nb_words=4, locale="fr_FR")
    content = factory.Faker("paragraph", locale="fr_FR")
    status = "draft"
    sender = factory.SubFactory(PersonFactory)
