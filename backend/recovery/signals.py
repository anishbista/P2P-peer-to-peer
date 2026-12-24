from django.dispatch import receiver

from loans.models import Loan
from loans.signals import loan_moved

from . import services


@receiver(loan_moved, sender=Loan)
def tell_about_loan(sender, loan, old, **kwargs):
    services.tell_everyone(loan, old)
