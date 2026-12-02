from django.apps import AppConfig


class OrdersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'orders'

    def ready(self):
        # Registra o receiver de notificação WhatsApp (post_save em Order).
        from . import signals  # noqa: F401
