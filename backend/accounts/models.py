from django.db import models


class LoginGuard(models.Model):
    """Counts wrong passwords per login name, registered or not."""

    username = models.CharField(max_length=150, unique=True)
    failures = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.username
