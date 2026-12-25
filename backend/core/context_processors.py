from . import services


def platform(request):
    """For the demo label. Lazy: pages that do not show it pay nothing."""
    return {
        "scenario_notice": services.scenario_notice,
    }
