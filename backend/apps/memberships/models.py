"""Models and choices of the memberships module."""

from django.db import models


class HelloAssoImport(models.Model):
    imported_at = models.DateTimeField("date d'import", auto_now_add=True)
    mode = models.CharField("mode", max_length=20)
    row_count = models.PositiveIntegerField("nombre de lignes", default=0)
    status = models.CharField("statut", max_length=20)

    class Meta:
        verbose_name = "import HelloAsso"
        verbose_name_plural = "imports HelloAsso"

    def __str__(self):
        return f"Import {self.pk}"


class Income(models.Model):
    """Recette : adhésion, don ou autre entrée d'argent."""

    # Facultative (MCD 0,1) : la recette est gardée si la personne disparaît.
    person = models.ForeignKey(
        "people.Person",
        verbose_name="personne",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incomes",
    )
    helloasso_import = models.ForeignKey(
        HelloAssoImport,
        verbose_name="import",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incomes",
    )
    project = models.ForeignKey(
        "projects.Project",
        verbose_name="projet",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incomes",
    )
    nature = models.CharField("nature", max_length=30)
    payment_method = models.CharField("mode de règlement", max_length=30)
    received_on = models.DateField("date de la recette")
    amount = models.DecimalField("montant", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("quantité", default=1)
    membership_year = models.PositiveSmallIntegerField("année d'adhésion", null=True, blank=True)
    external_reference = models.CharField("référence externe", max_length=100, blank=True)
    campaign_label = models.CharField("libellé de la campagne", max_length=255, blank=True)
    is_confirmed = models.BooleanField("confirmée", default=False)
    # Numéro et date du reçu fiscal encore à valider avec le client (note du MLD v10).
    tax_receipt_number = models.CharField("numéro du reçu fiscal", max_length=50, blank=True)
    tax_receipt_date = models.DateField("date du reçu fiscal", null=True, blank=True)

    class Meta:
        verbose_name = "recette"
        verbose_name_plural = "recettes"

    def __str__(self):
        return f"Recette {self.pk}"
