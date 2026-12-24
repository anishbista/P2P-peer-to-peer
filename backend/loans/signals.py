from django.dispatch import Signal

# Sent by `services.move`, inside its transaction, with `loan` and the `old` status.
loan_moved = Signal()
