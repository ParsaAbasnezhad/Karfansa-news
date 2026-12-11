from django.apps import AppConfig


class CatalogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"
    verbose_name = "مدیریت کاتالوگ کارفنسا"

    def ready(self) -> None:
        from . import signals

        _ = signals
