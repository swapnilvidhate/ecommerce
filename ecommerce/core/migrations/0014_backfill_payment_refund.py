from decimal import Decimal

from django.db import migrations
from django.utils import timezone


def backfill_payments_and_refunds(apps, schema_editor):
    Order = apps.get_model('core', 'Order')
    Payment = apps.get_model('core', 'Payment')
    Refund = apps.get_model('core', 'Refund')

    # Backfill Payment for already-PAID orders that don't have a Payment row.
    paid_orders = Order.objects.filter(ordered=True, payment_status='PAID')
    for order in paid_orders:
        if Payment.objects.filter(order=order).exists():
            continue
        method = 'RAZORPAY' if order.razorpay_payment_id else 'COD'
        Payment.objects.create(
            user=order.user,
            order=order,
            amount=float(order.total_amount or 0),
            method=method,
            razorpay_payment_id=order.razorpay_payment_id or '',
            razorpay_order_id=order.razorpay_order_id or '',
        )

    # Backfill / update Refund rows for orders with an active refund_status.
    active_refund_statuses = ('REQUESTED', 'APPROVED', 'REJECTED', 'REFUNDED')
    refund_orders = Order.objects.filter(refund_status__in=active_refund_statuses)
    for order in refund_orders:
        refund = Refund.objects.filter(order=order).order_by('-id').first()
        if refund is None:
            refund = Refund.objects.create(
                order=order,
                user=order.user,
                amount=Decimal(str(order.total_amount or 0)),
                reason=order.refund_reason or '',
                email=getattr(order.user, 'email', '') or '',
            )

        accepted = order.refund_status in ('APPROVED', 'REFUNDED')
        refunded = order.refund_status == 'REFUNDED'

        if refund.user is None:
            refund.user = order.user
        if (refund.amount or 0) == 0 and accepted:
            refund.amount = Decimal(str(order.total_amount or 0))
        refund.accepted = accepted
        refund.refunded = refunded
        if refunded and not refund.refunded_at:
            refund.refunded_at = timezone.now()
        refund.save()


def noop_reverse(apps, schema_editor):
    # Reversing the backfill would delete user-visible records; treat as no-op.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0013_payment_method_payment_order_and_more'),
    ]

    operations = [
        migrations.RunPython(backfill_payments_and_refunds, noop_reverse),
    ]
