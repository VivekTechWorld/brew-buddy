"""The app's notion of "now". Business logic must use this, never datetime.now() directly,
so flags are reproducible on fixed sample data (AS_OF_DATE in .env)."""

from datetime import datetime, time

from django.conf import settings


def as_of() -> datetime:
    """End of AS_OF_DATE (23:59:59)."""
    return datetime.combine(settings.AS_OF_DATE, time(23, 59, 59))
