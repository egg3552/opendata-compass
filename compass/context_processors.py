from django.conf import settings


def runtime_flags(_request):
    return {"demo_mode": settings.DEMO_MODE}
