"""Test data factories of the expenses module: fictitious data only."""

from decimal import Decimal

import factory

from apps.expenses.models import Expense, ExpenseCategory
from apps.people.tests.factories import PersonFactory
from apps.projects.tests.factories import ProjectFactory


class ExpenseCategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ExpenseCategory
        django_get_or_create = ("label",)

    label = factory.Sequence(lambda n: f"Catégorie {n}")


class ExpenseFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Expense

    project = factory.SubFactory(ProjectFactory)
    category = factory.SubFactory(ExpenseCategoryFactory)
    declarant = factory.SubFactory(PersonFactory)
    spent_on = factory.Faker("date_this_year")
    label = factory.Faker("sentence", nb_words=3, locale="fr_FR")
    amount = Decimal("42.50")
    payment_method = "card"
