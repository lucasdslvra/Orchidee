"""Test data factories of the documents module: fictitious data only."""

import factory

from apps.documents.models import Document
from apps.people.tests.factories import PersonFactory
from apps.projects.tests.factories import ProjectFactory


class DocumentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Document

    document_type = "other"
    file_name = factory.Sequence(lambda n: f"document-{n}.pdf")
    storage_path = factory.Sequence(lambda n: f"documents/{n}.pdf")
    mime_type = "application/pdf"
    size_bytes = 1024
    uploader = factory.SubFactory(PersonFactory)
    # Un seul propriétaire autorisé : le projet par défaut.
    project = factory.SubFactory(ProjectFactory)
