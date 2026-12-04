"""Models and choices of the committees module."""

from django.db import models


class Committee(models.Model):
    name = models.CharField("nom", max_length=150)
    created_at = models.DateTimeField("date de création", auto_now_add=True)
    facilitator = models.ForeignKey(
        "people.Person",
        verbose_name="animateur",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="facilitated_committees",
    )
    members = models.ManyToManyField(
        "people.Person", through="CommitteeMembership", related_name="committees", blank=True
    )

    class Meta:
        verbose_name = "commission"
        verbose_name_plural = "commissions"

    def __str__(self):
        return self.name


class CommitteeMembership(models.Model):
    committee = models.ForeignKey(Committee, verbose_name="commission", on_delete=models.CASCADE)
    person = models.ForeignKey("people.Person", verbose_name="personne", on_delete=models.CASCADE)
    member_status = models.CharField("statut du membre", max_length=30)
    joined_on = models.DateField("date d'entrée", null=True, blank=True)

    class Meta:
        verbose_name = "appartenance à une commission"
        verbose_name_plural = "appartenances aux commissions"
        constraints = [
            models.UniqueConstraint(
                fields=["committee", "person"], name="unique_committee_membership"
            ),
        ]

    def __str__(self):
        return f"Appartenance {self.pk}"


class CommitteeNote(models.Model):
    committee = models.ForeignKey(
        Committee, verbose_name="commission", on_delete=models.CASCADE, related_name="notes"
    )
    author = models.ForeignKey(
        "people.Person",
        verbose_name="auteur",
        on_delete=models.PROTECT,
        related_name="committee_notes",
    )
    document = models.ForeignKey(
        "documents.Document",
        verbose_name="document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="committee_notes",
    )
    content = models.TextField("contenu")
    created_at = models.DateTimeField("date de création", auto_now_add=True)
    updated_at = models.DateTimeField("date de modification", auto_now=True)

    class Meta:
        verbose_name = "note de commission"
        verbose_name_plural = "notes de commission"

    def __str__(self):
        return f"Note {self.pk}"
