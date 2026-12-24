from django.contrib import admin

from core.admin import ReadOnlyAdmin

from .models import DailyCheck, MonthlyFigure


@admin.register(DailyCheck)
class DailyCheckAdmin(ReadOnlyAdmin):
    list_display = ["checked_on", "at", "actor", "result", "loans"]
    list_filter = ["result"]
    search_fields = ["actor"]


@admin.register(MonthlyFigure)
class MonthlyFigureAdmin(ReadOnlyAdmin):
    list_display = ["month", "as_of", "loans", "lent", "late_loans", "late_out", "lost"]
    search_fields = ["month"]
