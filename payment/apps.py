# payment/apps.py
from django.apps import AppConfig

class PaymentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'payment'
    verbose_name = 'Payment Gateway'
    
    def ready(self):
        try:
            import payment.signals  # type: ignore # if you have signals
        except ImportError:
            pass