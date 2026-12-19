from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.shortcuts import reverse
from django_countries.fields import CountryField

# Create your models here.
CATEGORY_CHOICES = (
    ('SB', 'Shirts And Blouses'),
    ('TS', 'T-Shirts'),
    ('SK', 'Skirts'),
    ('HS', 'Hoodies&Sweatshirts')
)

LABEL_CHOICES = (
    ('S', 'sale'),
    ('N', 'new'),
    ('P', 'promotion')
)

ADDRESS_CHOICES = (
    ('B', 'Billing'),
    ('S', 'Shipping'),
)


class Slide(models.Model):
    caption1 = models.CharField(max_length=100)
    caption2 = models.CharField(max_length=100)
    link = models.CharField(max_length=100)
    image = models.ImageField(help_text="Size: 1920x570")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return "{} - {}".format(self.caption1, self.caption2)

class Category(models.Model):
    title = models.CharField(max_length=100)
    slug = models.SlugField()
    description = models.TextField()
    image = models.ImageField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("core:category", kwargs={
            'slug': self.slug
        })


class Item(models.Model):
    CURRENCY_CHOICES = (
        ('USD', 'USD'),
        ('INR', 'INR'),
    )
    title = models.CharField(max_length=100)
    price = models.FloatField()  # USD price (fallback)
    price_inr = models.FloatField(blank=True, null=True)  # Explicit INR price per product
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    discount_price = models.FloatField(blank=True, null=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    label = models.CharField(choices=LABEL_CHOICES, max_length=1)
    slug = models.SlugField()
    stock_no = models.CharField(max_length=10)
    description_short = models.CharField(max_length=50)
    description_long = models.TextField()
    image = models.ImageField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("core:product", kwargs={
            'slug': self.slug
        })

    def get_add_to_cart_url(self):
        return reverse("core:add-to-cart", kwargs={
            'slug': self.slug
        })

    def get_remove_from_cart_url(self):
        return reverse("core:remove-from-cart", kwargs={
            'slug': self.slug
        })


class OrderItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE)
    ordered = models.BooleanField(default=False)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} of {self.item.title}"

    def get_total_item_price(self):
        return self.quantity * self.item.price

    def get_total_discount_item_price(self):
        return self.quantity * self.item.discount_price

    def get_amount_saved(self):
        return self.get_total_item_price() - self.get_total_discount_item_price()

    def get_final_price(self):
        # INR-only: prefer explicit INR price if set, otherwise use discount/price.
        if self.item.price_inr is not None:
            base_price = self.item.price_inr
        else:
            base_price = self.item.discount_price if self.item.discount_price else self.item.price
        
        return self.quantity * base_price


class Order(models.Model):
    PAYMENT_STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    )

    ORDER_STATUS_CHOICES = (
        ('PLACED', 'Order Placed'),
        ('CONFIRMED', 'Order Confirmed'),
        ('SHIPPED', 'Being Delivered'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
    )

    REFUND_STATUS_CHOICES = (
        ('NONE', 'No refund'),
        ('REQUESTED', 'Refund Requested'),
        ('APPROVED', 'Refund Approved'),
        ('REJECTED', 'Refund Rejected'),
        ('REFUNDED', 'Refund Delivered'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE)
    ref_code = models.CharField(max_length=20)
    items = models.ManyToManyField(OrderItem)
    start_date = models.DateTimeField(auto_now_add=True)
    ordered_date = models.DateTimeField()
    ordered = models.BooleanField(default=False)
    shipping_address = models.ForeignKey(
        'BillingAddress', related_name='shipping_address', on_delete=models.SET_NULL, blank=True, null=True)
    billing_address = models.ForeignKey(
        'BillingAddress', related_name='billing_address', on_delete=models.SET_NULL, blank=True, null=True)
    payment = models.ForeignKey(
        'Payment', on_delete=models.SET_NULL, blank=True, null=True,
        related_name='+')
    coupon = models.ForeignKey(
        'Coupon', on_delete=models.SET_NULL, blank=True, null=True)
    being_delivered = models.BooleanField(default=False)
    received = models.BooleanField(default=False)
    refund_requested = models.BooleanField(default=False)
    refund_granted = models.BooleanField(default=False)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    razorpay_order_id = models.CharField(max_length=255, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=255, blank=True, null=True)
    stripe_session_id = models.CharField(max_length=255, blank=True, default='')
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, default='')
    payment_status = models.CharField(
        max_length=10,
        choices=PAYMENT_STATUS_CHOICES,
        default='PENDING'
    )
    status = models.CharField(
        max_length=12,
        choices=ORDER_STATUS_CHOICES,
        default='PLACED'
    )
    refund_status = models.CharField(
        max_length=12,
        choices=REFUND_STATUS_CHOICES,
        default='NONE'
    )
    delivered_date = models.DateTimeField(blank=True, null=True)
    refund_reason = models.TextField(blank=True, default='')
    admin_note = models.TextField(blank=True, default='')

    '''
    1. Item added to cart
    2. Adding a BillingAddress
    (Failed Checkout)
    3. Payment
    4. Being delivered
    5. Received
    6. Refunds
    '''

    def __str__(self):
        return self.user.username

    def get_subtotal(self):
        """Sum of item prices before any coupon is applied."""
        return sum(order_item.get_final_price() for order_item in self.items.all())

    def get_total(self):
        total = self.get_subtotal()
        if self.coupon:
            total -= self.coupon.amount
        return total

    ORDER_STAGES = [
        ('PLACED', 'Order Placed'),
        ('CONFIRMED', 'Order Confirmed'),
        ('SHIPPED', 'Being Delivered'),
        ('DELIVERED', 'Delivered'),
    ]

    def get_tracking_stages(self):
        """
        Returns a list of {key, label, state} for the order tracking UI.
        state is 'done', 'current', or 'pending'. Cancelled orders return
        a special single-state list.
        """
        if self.status == 'CANCELLED':
            return [{'key': 'CANCELLED', 'label': 'Cancelled', 'state': 'cancelled'}]

        keys = [k for k, _ in self.ORDER_STAGES]
        try:
            current_index = keys.index(self.status)
        except ValueError:
            current_index = 0

        stages = []
        for i, (k, label) in enumerate(self.ORDER_STAGES):
            if i < current_index:
                state = 'done'
            elif i == current_index:
                state = 'current'
            else:
                state = 'pending'
            stages.append({'key': k, 'label': label, 'state': state})
        return stages

    REFUND_STAGES = [
        ('REQUESTED', 'Refund Requested'),
        ('DECISION', 'Approved / Rejected'),
        ('REFUNDED', 'Refund Delivered'),
    ]

    def get_refund_stages(self):
        """
        Returns refund tracking stages with state markers.
        Decision step shows whichever side (APPROVED/REJECTED) applies.
        """
        if self.refund_status == 'NONE':
            return []

        stages = []
        rs = self.refund_status

        stages.append({
            'key': 'REQUESTED',
            'label': 'Refund Requested',
            'state': 'done' if rs in ('REQUESTED', 'APPROVED', 'REJECTED', 'REFUNDED') else 'pending'
        })

        if rs == 'REJECTED':
            decision_label = 'Refund Rejected'
            decision_state = 'rejected'
        elif rs in ('APPROVED', 'REFUNDED'):
            decision_label = 'Refund Approved'
            decision_state = 'done'
        else:
            decision_label = 'Awaiting Decision'
            decision_state = 'current'
        stages.append({'key': 'DECISION', 'label': decision_label, 'state': decision_state})

        if rs == 'REJECTED':
            stages.append({'key': 'REFUNDED', 'label': 'Refund Closed', 'state': 'cancelled'})
        elif rs == 'REFUNDED':
            stages.append({'key': 'REFUNDED', 'label': 'Refund Delivered', 'state': 'done'})
        else:
            stages.append({'key': 'REFUNDED', 'label': 'Refund Delivered', 'state': 'pending'})

        return stages


class BillingAddress(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE)
    street_address = models.CharField(max_length=100)
    apartment_address = models.CharField(max_length=100)
    country = CountryField(multiple=False)
    zip = models.CharField(max_length=100)
    address_type = models.CharField(max_length=1, choices=ADDRESS_CHOICES)
    default = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username

    class Meta:
        verbose_name_plural = 'BillingAddresses'


class Payment(models.Model):
    METHOD_CHOICES = (
        ('COD', 'Cash on Delivery'),
        ('RAZORPAY', 'Razorpay'),
        ('STRIPE', 'Stripe'),
        ('OTHER', 'Other'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.SET_NULL, blank=True, null=True)
    order = models.ForeignKey('Order', on_delete=models.CASCADE,
                              related_name='payments', blank=True, null=True)
    amount = models.FloatField()
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default='OTHER')
    razorpay_payment_id = models.CharField(max_length=255, blank=True, default='')
    razorpay_order_id = models.CharField(max_length=255, blank=True, default='')
    stripe_charge_id = models.CharField(max_length=50, blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        who = self.user.username if self.user else 'unknown'
        return f"{who} — {self.get_method_display()} — ₹{self.amount}"


class Coupon(models.Model):
    code = models.CharField(max_length=15)
    amount = models.FloatField()

    def __str__(self):
        return self.code


class Refund(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='refunds')
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.SET_NULL, blank=True, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reason = models.TextField(blank=True, default='')
    email = models.EmailField()
    accepted = models.BooleanField(default=False)
    refunded = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    refunded_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        who = self.user.username if self.user else self.email
        return f"Refund #{self.pk} — {who} — ₹{self.amount}"


class Newsletter(models.Model):
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


# ---------- Signals: auto-populate Payment and Refund tables ----------
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone as _tz
from decimal import Decimal as _Decimal


@receiver(post_save, sender=Order)
def sync_payment_and_refund(sender, instance, created, **kwargs):
    """
    Keep Payment and Refund tables in sync with Order state.
    - When an order becomes PAID and ordered, a Payment row is created
      (idempotent — only if one doesn't already exist for this order).
    - When refund_status moves to APPROVED or REFUNDED, the corresponding
      Refund row is updated with amount, user and accepted/refunded flags.
    """
    if not instance.ordered:
        return

    if instance.payment_status == 'PAID':
        if not Payment.objects.filter(order=instance).exists():
            if instance.stripe_session_id or instance.stripe_payment_intent_id:
                method = 'STRIPE'
            elif instance.razorpay_payment_id:
                method = 'RAZORPAY'
            else:
                method = 'COD'
            Payment.objects.create(
                user=instance.user,
                order=instance,
                amount=float(instance.total_amount or 0),
                method=method,
                razorpay_payment_id=instance.razorpay_payment_id or '',
                razorpay_order_id=instance.razorpay_order_id or '',
                stripe_charge_id=instance.stripe_payment_intent_id or '',
            )

    if instance.refund_status in ('REQUESTED', 'APPROVED', 'REJECTED', 'REFUNDED'):
        refund = Refund.objects.filter(order=instance).order_by('-id').first()
        if refund is None:
            refund = Refund.objects.create(
                order=instance,
                user=instance.user,
                amount=_Decimal(str(instance.total_amount or 0)),
                reason=instance.refund_reason or '',
                email=getattr(instance.user, 'email', '') or '',
            )

        changed = False
        if refund.user is None:
            refund.user = instance.user
            changed = True
        if (refund.amount or 0) == 0 and instance.refund_status in ('APPROVED', 'REFUNDED'):
            refund.amount = _Decimal(str(instance.total_amount or 0))
            changed = True

        should_be_accepted = instance.refund_status in ('APPROVED', 'REFUNDED')
        if refund.accepted != should_be_accepted:
            refund.accepted = should_be_accepted
            changed = True

        should_be_refunded = instance.refund_status == 'REFUNDED'
        if refund.refunded != should_be_refunded:
            refund.refunded = should_be_refunded
            if should_be_refunded and not refund.refunded_at:
                refund.refunded_at = _tz.now()
            changed = True

        if changed:
            refund.save()