import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .engine import get_engine

MAX_LEN = 500


def _json(data, status=200):
    # ensure_ascii=False keeps Bengali text readable in the response
    return JsonResponse(data, status=status, json_dumps_params={"ensure_ascii": False})


@csrf_exempt
@require_POST
def chat(request):
    """POST {"message": "..."} -> {"found": bool, "answer": "...", ...}"""
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return _json({"error": "Invalid JSON body."}, status=400)

    message = str(body.get("message", "")).strip()[:MAX_LEN]
    if not message:
        return _json({"error": "message is required."}, status=400)

    return _json(get_engine().ask(message))


@require_GET
def suggestions(request):
    """A few example questions for the welcome screen."""
    return _json({"questions": get_engine().sample_questions(6)})


@require_GET
def health(request):
    engine = get_engine()
    return _json({"status": "ok", "entries": len(engine.entries), "retriever": engine.mode})
