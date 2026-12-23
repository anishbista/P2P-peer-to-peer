from . import services


def platform(request):
    """For the demo strip and the menu. Lazy: pages that show neither pay nothing."""
    return {
        "scenario_notice": services.scenario_notice,
        "menu": lambda: services.staff_menu(request.user),
    }
