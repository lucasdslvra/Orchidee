"""Models and choices of the documents module."""

from django.db import models

OWNER_FIELDS = ("project", "person", "committee", "expense")


def _exactly_one_owner() -> models.Q:
    """Un des quatre propriétaires renseigné, les trois autres vides."""
    alternatives = []
    for owner in OWNER_FIELDS:
        others_empty = {f"{other}__isnull": True for other in OWNER_FIELDS if other != owner}
        alternatives.append(models.Q(**{f"{owner}__isnull": False}, **others_empty))
    condition = alternatives[0]
    for alternative in alternatives[1:]:
        condition |= alternative
    return condition


class Document(models.Model):
    """Fichier déposé, rattaché à un projet, une commission, une personne ou une dépense."""

    document_type = models.CharField("type de document", max_length=50)
    file_name = models.CharField("nom du fichier", max_length=255)
    storage_path = models.CharField("chemin de stockage", max_length=500)
    mime_type = models.CharField("type MIME", max_length=100)
    size_bytes = models.PositiveBigIntegerField("taille (octets)")
    uploaded_at = models.DateTimeField("date de dépôt", auto_now_add=True)
    is_protected = models.BooleanField("protégé", default=False)
    uploader = models.ForeignKey(
        "people.Person",
        verbose_name="déposant",
        on_delete=models.PROTECT,
        related_name="uploaded_documents",
    )
    project = models.ForeignKey(
        "projects.Project",
        verbose_name="projet",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    committee = models.ForeignKey(
        "committees.Committee",
        verbose_name="commission",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    person = models.ForeignKey(
        "people.Person",
        verbose_name="personne",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )
    expense = models.ForeignKey(
        "expenses.Expense",
        verbose_name="dépense",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documents",
    )

    class Meta:
        verbose_name = "document"
        verbose_name_plural = "documents"
        constraints = [
            # Exactement un propriétaire parmi JOINDRE, CONCERNER, PARTAGER, JUSTIFIER (MCD).
            models.CheckConstraint(
                condition=_exactly_one_owner(),
                name="document_has_exactly_one_owner",
            ),
        ]

    def __str__(self):
        return f"Document {self.pk}"
