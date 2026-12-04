"""Models and choices of the communication module."""

from django.db import models


class MessageTemplate(models.Model):
    name = models.CharField("nom", max_length=150)
    channel = models.CharField("canal", max_length=20)
    subject = models.CharField("objet", max_length=255, blank=True)
    body = models.TextField("corps")

    class Meta:
        verbose_name = "modèle"
        verbose_name_plural = "modèles"

    def __str__(self):
        return self.name


class Message(models.Model):
    """Envoi d'un mail ou d'un SMS à une liste de destinataires."""

    channel = models.CharField("canal", max_length=20)
    subject = models.CharField("objet", max_length=255, blank=True)
    content = models.TextField("contenu")
    targeting_criteria = models.JSONField("critères de ciblage", default=dict, blank=True)
    sent_at = models.DateTimeField("date d'envoi", null=True, blank=True)
    status = models.CharField("statut", max_length=20)
    sender = models.ForeignKey(
        "people.Person",
        verbose_name="émetteur",
        on_delete=models.PROTECT,
        related_name="sent_messages",
    )
    template = models.ForeignKey(
        MessageTemplate,
        verbose_name="modèle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages",
    )
    project = models.ForeignKey(
        "projects.Project",
        verbose_name="projet",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages",
    )
    initial_message = models.ForeignKey(
        "self",
        verbose_name="envoi initial",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="follow_ups",
    )
    recipients = models.ManyToManyField(
        "people.Person", through="Delivery", related_name="received_messages", blank=True
    )

    class Meta:
        verbose_name = "envoi"
        verbose_name_plural = "envois"

    def __str__(self):
        return f"Envoi {self.pk}"


class Delivery(models.Model):
    """Réception d'un envoi par une personne."""

    message = models.ForeignKey(Message, verbose_name="envoi", on_delete=models.CASCADE)
    person = models.ForeignKey("people.Person", verbose_name="personne", on_delete=models.CASCADE)
    delivery_status = models.CharField("statut de remise", max_length=20)
    opened_at = models.DateTimeField("date d'ouverture", null=True, blank=True)
    has_replied = models.BooleanField("a répondu", default=False)
    replied_at = models.DateTimeField("date de réponse", null=True, blank=True)
    provider_message_id = models.CharField(
        "identifiant chez le fournisseur", max_length=100, blank=True
    )

    class Meta:
        verbose_name = "réception"
        verbose_name_plural = "réceptions"
        constraints = [
            models.UniqueConstraint(fields=["message", "person"], name="unique_delivery"),
        ]

    def __str__(self):
        return f"Réception {self.pk}"


class Publication(models.Model):
    channel = models.CharField("canal", max_length=20)
    title = models.CharField("titre", max_length=255)
    content = models.TextField("contenu")
    status = models.CharField("statut", max_length=20)
    published_at = models.DateTimeField("date de publication", null=True, blank=True)
    template = models.ForeignKey(
        MessageTemplate,
        verbose_name="modèle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications",
    )
    images = models.ManyToManyField(
        "documents.Document", through="Illustration", related_name="publications", blank=True
    )

    class Meta:
        verbose_name = "publication"
        verbose_name_plural = "publications"

    def __str__(self):
        return self.title


class Illustration(models.Model):
    publication = models.ForeignKey(
        Publication, verbose_name="publication", on_delete=models.CASCADE
    )
    document = models.ForeignKey(
        "documents.Document", verbose_name="document", on_delete=models.CASCADE
    )

    class Meta:
        verbose_name = "illustration"
        verbose_name_plural = "illustrations"
        constraints = [
            models.UniqueConstraint(fields=["publication", "document"], name="unique_illustration"),
        ]

    def __str__(self):
        return f"Illustration {self.pk}"
