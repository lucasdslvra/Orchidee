"""Authentication backend: sign-in with the e-mail address, rights handled by django-rules."""

from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    """Connexion par e-mail et mot de passe (le gestionnaire de Person cherche par empreinte).

    Les permissions Django (tables auth_permission, groupes) ne sont pas utilisées :
    les droits viennent des rôles, via les règles django-rules.
    """

    def get_user_permissions(self, user_obj, obj=None):
        return set()

    def get_group_permissions(self, user_obj, obj=None):
        return set()
