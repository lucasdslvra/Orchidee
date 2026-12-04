"""Models and choices of the notifications module."""

from django.db import models


class AlertType(models.Model):
    code = models.CharField("code", max_length=50, primary_key=True)
    label = models.CharField("libellé", max_length=255)
    is_active = models.BooleanField("actif", default=True)
    recipient_roles = models.ManyToManyField(
        "accounts.Role", through="AlertRecipientRole", related_name="alert_types", blank=True
    )

    class Meta:
        verbose_name = "type d'alerte"
        verbose_name_plural = "types d'alerte"

    def __str__(self):
        return self.label


class AlertRecipientRole(models.Model):
    """Rôle destinataire par défaut d'un type d'alerte."""

    alert_type = models.ForeignKey(
        AlertType, verbose_name="type d'alerte", on_delete=models.CASCADE
    )
    role = models.ForeignKey("accounts.Role", verbose_name="rôle", on_delete=models.CASCADE)

    class Meta:
        verbose_name = "destination d'alerte"
        verbose_name_plural = "destinations d'alerte"
        constraints = [
            models.UniqueConstraint(
                fields=["alert_type", "role"], name="unique_alert_recipient_role"
            ),
        ]

    def __str__(self):
        return f"Destination {self.pk}"


class Alert(models.Model):
    recipient = models.ForeignKey(
        "people.Person",
        verbose_name="destinataire",
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    alert_type = models.ForeignKey(
        AlertType, verbose_name="type d'alerte", on_delete=models.PROTECT, related_name="alerts"
    )
    message = models.TextField("message")
    created_at = models.DateTimeField("date de création", auto_now_add=True)
    scheduled_at = models.DateTimeField("date programmée", null=True, blank=True)
    is_read = models.BooleanField("lue", default=False)
    read_at = models.DateTimeField("date de lecture", null=True, blank=True)
    # Objet concerné, quel que soit son module : type (« projects.project ») et identifiant.
    object_type = models.CharField("type d'objet", max_length=100, blank=True)
    object_id = models.CharField("identifiant de l'objet", max_length=64, blank=True)

    class Meta:
        verbose_name = "alerte"
        verbose_name_plural = "alertes"

    def __str__(self):
        return f"Alerte {self.pk}"


class AlertSubscription(models.Model):
    """Canaux choisis par une personne pour un type d'alerte."""

    person = models.ForeignKey(
        "people.Person",
        verbose_name="personne",
        on_delete=models.CASCADE,
        related_name="alert_subscriptions",
    )
    alert_type = models.ForeignKey(
        AlertType, verbose_name="type d'alerte", on_delete=models.CASCADE
    )
    is_in_app_enabled = models.BooleanField("dans la plateforme", default=True)
    is_email_enabled = models.BooleanField("par mail", default=False)
    is_sms_enabled = models.BooleanField("par SMS", default=False)

    class Meta:
        verbose_name = "abonnement à une alerte"
        verbose_name_plural = "abonnements aux alertes"
        constraints = [
            models.UniqueConstraint(
                fields=["person", "alert_type"], name="unique_alert_subscription"
            ),
        ]

    def __str__(self):
        return f"Abonnement {self.pk}"
