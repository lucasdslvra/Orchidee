"""Test data factories of the people module: fictitious data only."""

import factory

from apps.people.models import Categorization, LegalRepresentation, Person, PersonType, Tag


class PersonFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Person

    last_name = factory.Faker("last_name", locale="fr_FR")
    first_name = factory.Faker("first_name", locale="fr_FR")
    birth_date = factory.Faker("date_of_birth", minimum_age=4, maximum_age=17)
    # Domaine réservé (RFC 2606) : aucun mail ne peut partir vers une vraie adresse.
    email = factory.Sequence(lambda n: f"personne{n}@example.org")
    city = factory.Faker("city", locale="fr_FR")
    postal_code = factory.Faker("postcode", locale="fr_FR")


class PersonTypeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PersonType
        django_get_or_create = ("label",)

    label = factory.Sequence(lambda n: f"Type {n}")


class CategorizationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Categorization

    person = factory.SubFactory(PersonFactory)
    person_type = factory.SubFactory(PersonTypeFactory)


class TagFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Tag
        django_get_or_create = ("label",)

    label = factory.Sequence(lambda n: f"Étiquette {n}")


class LegalRepresentationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = LegalRepresentation

    child = factory.SubFactory(PersonFactory)
    representative = factory.SubFactory(PersonFactory, birth_date=None)
    relationship = "parent"
