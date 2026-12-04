"""Test data factories of the memberships module: fictitious data only."""

from decimal import Decimal

import factory

from apps.memberships.models import Income
from apps.people.tests.factories import PersonFactory


class IncomeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Income

    person = factory.SubFactory(PersonFactory)
    nature = "membership"
    payment_method = "card"
    received_on = factory.Faker("date_this_year")
    amount = Decimal("20.00")
