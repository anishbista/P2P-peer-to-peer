from django.shortcuts import render

from . import services


def home(request):
    return render(request, "core/home.html", {"health": services.get_health()})
