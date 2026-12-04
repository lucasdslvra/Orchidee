"""Test data factories of the committees module: fictitious data only."""

import factory

from apps.committees.models import Committee


class CommitteeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Committee

    name = factory.Sequence(lambda n: f"Commission {n}")
