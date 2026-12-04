"""Models and choices of the projects module."""

from django.db import models


class ProjectType(models.Model):
    label = models.CharField("libellé", max_length=100, unique=True)

    class Meta:
        verbose_name = "type de projet"
        verbose_name_plural = "types de projet"

    def __str__(self):
        return self.label


class Project(models.Model):
    """Projet de rêve, individuel ou collectif (sous-types CollectiveProject, IndividualProject)."""

    number = models.CharField("numéro", max_length=30, unique=True)
    title = models.CharField("intitulé", max_length=255)
    description = models.TextField("description", blank=True)
    referent_note = models.TextField("note du référent", blank=True)
    location = models.CharField("lieu", max_length=255, blank=True)
    planned_budget = models.DecimalField(
        "budget prévisionnel", max_digits=10, decimal_places=2, null=True, blank=True
    )
    internal_validation_on = models.DateField("validation interne", null=True, blank=True)
    medical_validation_on = models.DateField("validation médicale", null=True, blank=True)
    completed_on = models.DateField("date de réalisation", null=True, blank=True)
    abandoned_on = models.DateField("date d'abandon", null=True, blank=True)
    closed_on = models.DateField("date de clôture", null=True, blank=True)
    created_at = models.DateTimeField("date de création", auto_now_add=True)
    project_type = models.ForeignKey(
        ProjectType,
        verbose_name="type de projet",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    tags = models.ManyToManyField(
        "people.Tag", through="ProjectTag", related_name="projects", blank=True
    )

    class Meta:
        verbose_name = "projet"
        verbose_name_plural = "projets"
        constraints = [
            # Un projet ne peut être réalisé sans validation médicale (MLD v10).
            models.CheckConstraint(
                condition=models.Q(completed_on__isnull=True)
                | models.Q(medical_validation_on__isnull=False),
                name="completed_project_is_medically_validated",
            ),
        ]

    def __str__(self):
        return self.number


class CollectiveProject(models.Model):
    project = models.OneToOneField(
        Project,
        verbose_name="projet",
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="collective",
    )
    starts_on = models.DateField("date de début", null=True, blank=True)
    ends_on = models.DateField("date de fin", null=True, blank=True)
    max_children = models.PositiveSmallIntegerField(
        "nombre maximal d'enfants", null=True, blank=True
    )
    max_companions = models.PositiveSmallIntegerField(
        "nombre maximal d'accompagnants", null=True, blank=True
    )
    volunteers_needed = models.PositiveSmallIntegerField("bénévoles requis", null=True, blank=True)
    places_threshold = models.PositiveSmallIntegerField("seuil de places", null=True, blank=True)
    days_threshold = models.PositiveSmallIntegerField("seuil de jours", null=True, blank=True)
    # Une édition a au plus une suivante (MCD 0,1 des deux côtés).
    previous_edition = models.OneToOneField(
        "self",
        verbose_name="édition précédente",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="next_edition",
    )

    class Meta:
        verbose_name = "projet collectif"
        verbose_name_plural = "projets collectifs"

    def __str__(self):
        return f"Projet collectif {self.pk}"


class IndividualProject(models.Model):
    project = models.OneToOneField(
        Project,
        verbose_name="projet",
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="individual",
    )
    requested_on = models.DateField("date de la demande", null=True, blank=True)
    request_origin = models.CharField("origine de la demande", max_length=100, blank=True)
    planned_on = models.DateField("date prévisionnelle", null=True, blank=True)

    class Meta:
        verbose_name = "projet individuel"
        verbose_name_plural = "projets individuels"

    def __str__(self):
        return f"Projet individuel {self.pk}"


class Step(models.Model):
    project = models.ForeignKey(
        Project, verbose_name="projet", on_delete=models.CASCADE, related_name="steps"
    )
    label = models.CharField("libellé", max_length=255)
    starts_on = models.DateField("date de début", null=True, blank=True)
    ends_on = models.DateField("date de fin", null=True, blank=True)
    location = models.CharField("lieu", max_length=255, blank=True)
    description = models.TextField("description", blank=True)

    class Meta:
        verbose_name = "étape"
        verbose_name_plural = "étapes"

    def __str__(self):
        return self.label


class ProjectRole(models.Model):
    code = models.CharField("code", max_length=30, primary_key=True)
    label = models.CharField("libellé", max_length=100)

    class Meta:
        verbose_name = "rôle dans un projet"
        verbose_name_plural = "rôles dans un projet"

    def __str__(self):
        return self.label


class ParticipationStatus(models.TextChoices):
    REGISTERED = "registered", "Inscrit"
    WAITLISTED = "waitlisted", "En attente"
    WITHDRAWN = "withdrawn", "Retiré"


class Participation(models.Model):
    """Rattachement d'une personne à un projet avec un rôle ; porte la liste d'attente."""

    project = models.ForeignKey(
        Project, verbose_name="projet", on_delete=models.CASCADE, related_name="participations"
    )
    person = models.ForeignKey(
        "people.Person",
        verbose_name="personne",
        on_delete=models.CASCADE,
        related_name="participations",
    )
    role = models.ForeignKey(ProjectRole, verbose_name="rôle", on_delete=models.PROTECT)
    attached_at = models.DateTimeField("date de rattachement", auto_now_add=True)
    status = models.CharField("statut", max_length=20, choices=ParticipationStatus.choices)
    waitlist_rank = models.PositiveIntegerField("rang en liste d'attente", null=True, blank=True)
    withdrawn_at = models.DateTimeField("date de retrait", null=True, blank=True)

    class Meta:
        verbose_name = "participation"
        verbose_name_plural = "participations"
        constraints = [
            models.UniqueConstraint(
                fields=["project", "person", "role"], name="unique_participation"
            ),
        ]

    def __str__(self):
        return f"Participation {self.pk}"


class Invitation(models.Model):
    """Invitation d'un enfant à un projet collectif (pas l'invitation au compte)."""

    project = models.ForeignKey(
        CollectiveProject,
        verbose_name="projet collectif",
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    child = models.ForeignKey(
        "people.Person",
        verbose_name="enfant",
        on_delete=models.CASCADE,
        related_name="invitations",
    )
    invited_at = models.DateTimeField("date d'invitation")
    channel = models.CharField("canal", max_length=20)
    response = models.CharField("réponse", max_length=20, blank=True)
    responded_at = models.DateTimeField("date de réponse", null=True, blank=True)
    companion_count = models.PositiveSmallIntegerField(
        "nombre d'accompagnants", null=True, blank=True
    )

    class Meta:
        verbose_name = "invitation"
        verbose_name_plural = "invitations"
        constraints = [
            models.UniqueConstraint(fields=["project", "child"], name="unique_invitation"),
        ]

    def __str__(self):
        return f"Invitation {self.pk}"


class ProjectTag(models.Model):
    project = models.ForeignKey(Project, verbose_name="projet", on_delete=models.CASCADE)
    tag = models.ForeignKey("people.Tag", verbose_name="étiquette", on_delete=models.CASCADE)

    class Meta:
        verbose_name = "étiquetage de projet"
        verbose_name_plural = "étiquetages de projets"
        constraints = [
            models.UniqueConstraint(fields=["project", "tag"], name="unique_project_tag"),
        ]

    def __str__(self):
        return f"Étiquetage {self.pk}"
