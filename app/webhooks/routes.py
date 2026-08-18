import json

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from app.queue.inventory_queue import InventoryEventQueue
from app.webhooks.verification import verify_webhook_request


QUEUE = InventoryEventQueue()


@csrf_exempt
@require_http_methods(["POST"])
def inventory_webhook(request):
    """Accept a signed inventory webhook from the upstream retailer."""
    if not request.body:
        return JsonResponse({"detail": "empty payload"}, status=400)

    secret = getattr(settings, "WEBHOOK_SECRET", None)
    if not secret:
        return JsonResponse({"detail": "webhook secret not configured"}, status=500)

    allowed_skew_seconds = int(getattr(settings, "WEBHOOK_MAX_SKEW_SECONDS", 300))
    verified, message = verify_webhook_request(
        raw_body=request.body,
        headers=request.headers,
        secret=secret,
        signature_header_name="X-Northstar-Signature",
        timestamp_header_name="X-Northstar-Timestamp",
        allowed_skew_seconds=allowed_skew_seconds,
    )

    if not verified:
        return JsonResponse({"detail": message}, status=401)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"detail": "request body is not valid JSON"}, status=400)

    event_type = payload.get("event") or payload.get("type") or payload.get("event_type")
    if not event_type:
        return JsonResponse({"detail": "missing event type"}, status=400)

    published = QUEUE.publish({"event": event_type, "event_id": payload.get("id") or payload.get("event_id"), "payload": payload})
    if not published["accepted"]:
        return JsonResponse({"status": "duplicate", "reason": published["reason"]}, status=200)

    return JsonResponse({"status": "accepted", "event": event_type, "message_id": published["source_event_id"]}, status=200)
