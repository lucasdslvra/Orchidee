"""Models and choices of the gdpr module."""

from django.db import models


class AuditLog(models.Model):
    """Journal des actions, en ajout seul.

    Les valeurs avant et après ne contiennent jamais la valeur d'un champ chiffré, ni
    une empreinte, ni le mot de passe : le nom du champ est noté, sa valeur remplacée
    par « *** » (MLD v10). Ainsi une anonymisation ou un changement de clé n'a pas à
    réécrire le journal.
    """

    occurred_at = models.DateTimeField("date et heure", auto_now_add=True, db_index=True)
    action = models.CharField("action", max_length=30)
    object_type = models.CharField("type d'objet", max_length=100)
    object_id = models.CharField("identifiant de l'objet", max_length=64)
    values_before = models.JSONField("valeurs avant", null=True, blank=True)
    values_after = models.JSONField("valeurs après", null=True, blank=True)
    ip_address = models.GenericIPAddressField("adresse IP", null=True, blank=True)
    author = models.ForeignKey(
        "people.Person",
        verbose_name="auteur",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        verbose_name = "entrée du journal"
        verbose_name_plural = "journal"

    def __str__(self):
        return f"Journal {self.pk}"
