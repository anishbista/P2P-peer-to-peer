from django.conf import settings
from django.db import models


class Notification(models.Model):
    """One message to an app user. The app says it in the user's language, by `code`."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    code = models.CharField(max_length=40)
    # The amounts in the text, as text. Never personal details.
    data = models.JSONField(default=dict)
    # What it opens in the app, for example "borrow" and the id of the request.
    about = models.CharField(max_length=20, blank=True)
    about_id = models.UUIDField(null=True, blank=True)
    # On the platform's date, which the demo clock can move.
    sent_on = models.DateField()
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-pk"]

    def __str__(self):
        return f"{self.code} to user {self.user_id}"
