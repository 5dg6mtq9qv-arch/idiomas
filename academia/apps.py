from django.apps import AppConfig


class AcademiaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "academia"
    verbose_name = "Academia de Portugués"

    def ready(self):
        from . import roles  # noqa: F401
