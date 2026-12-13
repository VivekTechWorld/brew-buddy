"""API errors always come back as JSON.

DRF only turns its own exceptions (validation, 404...) into JSON. Anything else (a database error,
a bug) became Django's HTML error page, and the browser's res.json() then failed with
"Unexpected token '<'", hiding the real error. Here the cause goes to the server log and the
page gets a JSON message it can show.
"""

from __future__ import annotations

import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

log = logging.getLogger(__name__)


def json_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is not None:
        return response
    view = context.get("view")
    log.error("Unhandled API error in %s: %s", type(view).__name__, exc, exc_info=exc)
    return Response({"detail": f"Server error ({type(exc).__name__}). "
                               "The details are in the server log."}, status=500)
