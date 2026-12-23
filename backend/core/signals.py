from django.dispatch import Signal

# Sent inside the transaction that changes the settings, with `before` and `after`: the values in
# force. Other apps listen, so core does not need to know them.
settings_changed = Signal()
