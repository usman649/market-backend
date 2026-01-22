from celery import shared_task
from apps.store.models import Order, Product
from datetime import datetime, timedelta
from django.db import transaction
import os


@shared_task(name="auto_cancel_order")
def auto_cancel_order():
    HOURS = int(os.getenv("HOURS"))
    now = datetime.now()
    certain_hour_ago = now - timedelta(hours=HOURS)

    old_orders = Order.objects.filter(
        created_at__lte=certain_hour_ago,
        status=0
    )

    for order in old_orders:
        with transaction.atomic():
            for item in order.items.all():
                product = item.product

                product.available += item.quantity
                product.save(update_fields=["available"])

            order.status = 8
            order.save(update_fields=["status"])
    
    return "All old orders were cancelled"