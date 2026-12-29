from . import looks, services


def platform(request):
    """For the frame of every page. The demo label is lazy: pages without it pay nothing."""
    return {
        "scenario_notice": services.scenario_notice,
        "look": looks.look_of(request),
        "other_look": looks.other_look(request),
    }
