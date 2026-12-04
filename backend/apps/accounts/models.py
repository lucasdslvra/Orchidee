"""Models and choices of the accounts module."""

from django.db import models


class Permission(models.Model):
    """Droit applicatif, vérifié par les règles django-rules (distinct des permissions Django)."""

    code = models.CharField("code", max_length=100, unique=True)
    label = models.CharField("libellé", max_length=255)

    class Meta:
        verbose_name = "permission"
        verbose_name_plural = "permissions"

    def __str__(self):
        return self.code


class Role(models.Model):
    label = models.CharField("libellé", max_length=100, unique=True)
    permissions = models.ManyToManyField(
        Permission, through="RolePermission", related_name="roles", blank=True
    )

    class Meta:
        verbose_name = "rôle"
        verbose_name_plural = "rôles"

    def __str__(self):
        return self.label


class RolePermission(models.Model):
    role = models.ForeignKey(Role, verbose_name="rôle", on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, verbose_name="permission", on_delete=models.CASCADE)

    class Meta:
        verbose_name = "permission d'un rôle"
        verbose_name_plural = "permissions des rôles"
        constraints = [
            models.UniqueConstraint(fields=["role", "permission"], name="unique_role_permission"),
        ]

    def __str__(self):
        return f"{self.role} : {self.permission}"


class RoleAssignment(models.Model):
    """Rôle détenu par une personne : un seul rôle par personne (MLD v10)."""

    person = models.OneToOneField(
        "people.Person",
        verbose_name="personne",
        on_delete=models.CASCADE,
        related_name="role_assignment",
    )
    role = models.ForeignKey(
        Role, verbose_name="rôle", on_delete=models.PROTECT, related_name="assignments"
    )

    class Meta:
        verbose_name = "détention de rôle"
        verbose_name_plural = "détentions de rôle"

    def __str__(self):
        return f"Détention {self.pk}"


class GrantedPermission(models.Model):
    """Permission accordée à une personne en plus de son rôle, pour une période."""

    person = models.ForeignKey(
        "people.Person",
        verbose_name="personne",
        on_delete=models.CASCADE,
        related_name="granted_permissions",
    )
    permission = models.ForeignKey(
        Permission, verbose_name="permission", on_delete=models.CASCADE, related_name="grants"
    )
    starts_on = models.DateField("date de début")
    ends_on = models.DateField("date de fin", null=True, blank=True)

    class Meta:
        verbose_name = "droit accordé"
        verbose_name_plural = "droits accordés"

    def __str__(self):
        return f"Droit accordé {self.pk}"
