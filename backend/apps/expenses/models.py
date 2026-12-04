"""Models and choices of the expenses module."""

from django.db import models


class ExpenseCategory(models.Model):
    label = models.CharField("libellé", max_length=100, unique=True)

    class Meta:
        verbose_name = "catégorie de dépense"
        verbose_name_plural = "catégories de dépense"

    def __str__(self):
        return self.label


class Expense(models.Model):
    project = models.ForeignKey(
        "projects.Project", verbose_name="projet", on_delete=models.PROTECT, related_name="expenses"
    )
    category = models.ForeignKey(
        ExpenseCategory, verbose_name="catégorie", on_delete=models.PROTECT
    )
    declarant = models.ForeignKey(
        "people.Person",
        verbose_name="déclarant",
        on_delete=models.PROTECT,
        related_name="declared_expenses",
    )
    spent_on = models.DateField("date de la dépense")
    label = models.CharField("libellé", max_length=255)
    amount = models.DecimalField("montant", max_digits=10, decimal_places=2)
    payment_method = models.CharField("mode de paiement", max_length=30)

    class Meta:
        verbose_name = "dépense"
        verbose_name_plural = "dépenses"

    def __str__(self):
        return f"Dépense {self.pk}"
