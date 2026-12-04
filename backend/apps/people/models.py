"""Models and choices of the people module."""

from django.contrib import auth
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.postgres.indexes import GinIndex
from django.core.validators import EmailValidator
from django.db import models
from simple_history.models import HistoricalRecords

from shared.crypto import hmac_digest, normalize_email, normalize_identity
from shared.fields import EncryptedCharField, EncryptedDateField, EncryptedTextField, HmacField

# Colonnes jamais copiées dans l'historique : valeurs chiffrées, empreintes et mot de passe
# (MLD v10, note du journal).
HISTORY_EXCLUDED_FIELDS = [
    "birth_date",
    "uniqueness_key",
    "mobility",
    "address",
    "phone",
    "email",
    "notes",
    "email_hash",
    "password",
]


class Mobility(models.TextChoices):
    ABLE = "able", "Valide"
    WHEELCHAIR = "wheelchair", "Fauteuil"


class PersonManager(BaseUserManager):
    def get_by_natural_key(self, email):
        # L'e-mail est chiffré : la connexion le retrouve par son empreinte.
        return self.get(email_hash=hmac_digest(normalize_email(email)))

    def create_user(self, email, password=None, **extra_fields):
        """Crée une personne qui peut se connecter (sans mot de passe : connexion fermée)."""
        person = self.model(email=email, **extra_fields)
        person.set_password(password)
        person.save(using=self._db)
        return person


class Person(AbstractBaseUser):
    """Toute personne connue de l'association ; le compte de connexion y est fusionné (MLD v10)."""

    # En clair : la recherche de doublons s'appuie sur un index trigramme (MLD v10).
    last_name = models.CharField("nom", max_length=150)
    first_name = models.CharField("prénom", max_length=150)
    birth_date = EncryptedDateField("date de naissance", null=True, blank=True)
    uniqueness_key = HmacField("clé d'unicité", unique=True, null=True)
    # Seule donnée de santé autorisée ; vide hors enfant.
    mobility = EncryptedCharField(
        "mobilité", max_length=20, choices=Mobility.choices, null=True, blank=True
    )
    address = EncryptedTextField("adresse", null=True, blank=True)
    postal_code = models.CharField("code postal", max_length=10, blank=True)
    city = models.CharField("ville", max_length=150, blank=True)
    phone = EncryptedCharField("téléphone", max_length=30, null=True, blank=True)
    email = EncryptedCharField(
        "adresse e-mail", max_length=254, null=True, blank=True, validators=[EmailValidator()]
    )
    company = models.CharField("entreprise", max_length=255, blank=True)
    notes = EncryptedTextField("notes", null=True, blank=True)
    data_consent_at = models.DateTimeField("consentement aux données", null=True, blank=True)
    image_consent_signed_on = models.DateField(
        "signature du droit à l'image", null=True, blank=True
    )
    image_consent_withdrawn_on = models.DateField(
        "retrait du droit à l'image", null=True, blank=True
    )
    has_website_image_consent = models.BooleanField("image autorisée sur le site", default=False)
    has_social_media_image_consent = models.BooleanField(
        "image autorisée sur les réseaux", default=False
    )
    is_anonymized = models.BooleanField("anonymisée", default=False)
    anonymized_at = models.DateTimeField("date d'anonymisation", null=True, blank=True)
    created_at = models.DateTimeField("date de création", auto_now_add=True)
    email_hash = HmacField("identifiant", unique=True, null=True)
    has_two_factor = models.BooleanField("double authentification active", default=False)
    is_active = models.BooleanField("active", default=True)
    # Dernier envoi réussi de l'invitation au compte, à ne pas confondre avec Invitation.
    invited_at = models.DateTimeField("invitation au compte", null=True, blank=True)
    deletion_requested_at = models.DateTimeField("demande de suppression", null=True, blank=True)
    death_date = models.DateField("date de décès", null=True, blank=True)
    death_reported_at = models.DateTimeField("signalement du décès", null=True, blank=True)
    is_email_unsubscribed = models.BooleanField("désinscrite des mails", default=False)
    is_sms_unsubscribed = models.BooleanField("désinscrite des SMS", default=False)
    unsubscribed_at = models.DateTimeField("date de désinscription", null=True, blank=True)
    referring_doctor = models.ForeignKey(
        "self",
        verbose_name="médecin référent",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="referred_people",
    )
    agent = models.ForeignKey(
        "self",
        verbose_name="agent",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agent_of",
    )
    tags = models.ManyToManyField("Tag", through="PersonTag", related_name="people", blank=True)

    history = HistoricalRecords(excluded_fields=HISTORY_EXCLUDED_FIELDS)

    objects = PersonManager()

    USERNAME_FIELD = "email_hash"
    REQUIRED_FIELDS = []

    # Les droits passent par les rôles (django-rules) ; l'accès à l'admin Django reste
    # fermé tant qu'il n'est pas rattaché à un rôle.
    is_staff = False
    is_superuser = False

    class Meta:
        verbose_name = "personne"
        verbose_name_plural = "personnes"
        indexes = [
            GinIndex(
                fields=["last_name"], name="person_last_name_trgm", opclasses=["gin_trgm_ops"]
            ),
        ]

    def __str__(self):
        return f"Personne {self.pk}"

    def save(self, *args, **kwargs):
        self.refresh_hashes()
        super().save(*args, **kwargs)

    def refresh_hashes(self) -> None:
        """Recalcule les empreintes à partir des champs en clair, avant chaque enregistrement."""
        self.email_hash = hmac_digest(normalize_email(self.email)) if self.email else None
        # Vide sans date de naissance ou après anonymisation (RG-F1.3-01).
        if self.birth_date and not self.is_anonymized:
            self.uniqueness_key = hmac_digest(
                normalize_identity(self.last_name, self.first_name, self.birth_date.isoformat())
            )
        else:
            self.uniqueness_key = None

    def has_perm(self, perm, obj=None):
        return self.is_active and any(
            backend.has_perm(self, perm, obj)
            for backend in auth.get_backends()
            if hasattr(backend, "has_perm")
        )

    def has_module_perms(self, app_label):
        return self.is_active and any(
            backend.has_module_perms(self, app_label)
            for backend in auth.get_backends()
            if hasattr(backend, "has_module_perms")
        )


class PersonType(models.Model):
    label = models.CharField("libellé", max_length=100, unique=True)

    class Meta:
        verbose_name = "type de personne"
        verbose_name_plural = "types de personne"

    def __str__(self):
        return self.label


class Categorization(models.Model):
    """Type attribué à une personne (enfant, bénévole…), soumis à validation."""

    person = models.ForeignKey(
        Person, verbose_name="personne", on_delete=models.CASCADE, related_name="categorizations"
    )
    person_type = models.ForeignKey(
        PersonType, verbose_name="type de personne", on_delete=models.PROTECT
    )
    is_validated = models.BooleanField("validée", default=False)
    validated_at = models.DateTimeField("date de validation", null=True, blank=True)
    rejection_reason = models.TextField("motif de refus", blank=True)

    class Meta:
        verbose_name = "catégorisation"
        verbose_name_plural = "catégorisations"
        constraints = [
            models.UniqueConstraint(fields=["person", "person_type"], name="unique_categorization"),
        ]

    def __str__(self):
        return f"Catégorisation {self.pk}"


class Tag(models.Model):
    """Étiquette partagée par les personnes et les projets."""

    label = models.CharField("libellé", max_length=100, unique=True)

    class Meta:
        verbose_name = "étiquette"
        verbose_name_plural = "étiquettes"

    def __str__(self):
        return self.label


class PersonTag(models.Model):
    person = models.ForeignKey(Person, verbose_name="personne", on_delete=models.CASCADE)
    tag = models.ForeignKey(Tag, verbose_name="étiquette", on_delete=models.CASCADE)

    class Meta:
        verbose_name = "étiquetage de personne"
        verbose_name_plural = "étiquetages de personnes"
        constraints = [
            models.UniqueConstraint(fields=["person", "tag"], name="unique_person_tag"),
        ]

    def __str__(self):
        return f"Étiquetage {self.pk}"


class LegalRepresentation(models.Model):
    child = models.ForeignKey(
        Person,
        verbose_name="enfant",
        on_delete=models.CASCADE,
        related_name="legal_representations",
    )
    representative = models.ForeignKey(
        Person,
        verbose_name="représentant légal",
        on_delete=models.CASCADE,
        related_name="represented_children",
    )
    relationship = models.CharField("lien", max_length=50)

    class Meta:
        verbose_name = "représentation légale"
        verbose_name_plural = "représentations légales"
        constraints = [
            models.UniqueConstraint(
                fields=["child", "representative"], name="unique_legal_representation"
            ),
        ]

    def __str__(self):
        return f"Représentation {self.pk}"
