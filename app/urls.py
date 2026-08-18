from django.urls import path

from app.webhooks.routes import inventory_webhook

urlpatterns = [
    path("webhooks/inventory/", inventory_webhook, name="inventory_webhook"),
]
