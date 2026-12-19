from django.contrib import admin
from django.utils import timezone

from .models import Item, OrderItem, Order, Payment, Coupon, Refund, BillingAddress, Category, Slide
from .models import Newsletter


admin.site.site_header = "LensCraft Admin"
admin.site.site_title = "LensCraft Admin"
admin.site.index_title = "Dashboard"


class NewsletterAdmin(admin.ModelAdmin):
    list_display = ['email', 'subscribed_at']
    search_fields = ['email']
    readonly_fields = ['subscribed_at']


admin.site.register(Newsletter, NewsletterAdmin)


class OrderItemInline(admin.TabularInline):
    model = Order.items.through
    extra = 0
    verbose_name = "Order Item"
    verbose_name_plural = "Order Items"


def mark_order_confirmed(modeladmin, request, queryset):
    queryset.update(status='CONFIRMED')
mark_order_confirmed.short_description = 'Mark selected orders as Confirmed'


def mark_order_shipped(modeladmin, request, queryset):
    queryset.update(status='SHIPPED', being_delivered=True)
mark_order_shipped.short_description = 'Mark selected orders as Being Delivered'


def mark_order_delivered(modeladmin, request, queryset):
    queryset.update(
        status='DELIVERED',
        being_delivered=False,
        received=True,
        delivered_date=timezone.now(),
    )
mark_order_delivered.short_description = 'Mark selected orders as Delivered'


def mark_payment_paid(modeladmin, request, queryset):
    queryset.update(payment_status='PAID')
mark_payment_paid.short_description = 'Mark payment as Paid'


def mark_payment_unpaid(modeladmin, request, queryset):
    queryset.update(payment_status='PENDING')
mark_payment_unpaid.short_description = 'Mark payment as Unpaid (Pending)'


def approve_refund(modeladmin, request, queryset):
    queryset.update(refund_status='APPROVED', refund_granted=True, refund_requested=False)
approve_refund.short_description = 'Approve refund'


def reject_refund(modeladmin, request, queryset):
    queryset.update(refund_status='REJECTED', refund_granted=False, refund_requested=False)
reject_refund.short_description = 'Reject refund'


def mark_refund_delivered(modeladmin, request, queryset):
    queryset.update(refund_status='REFUNDED', refund_granted=True)
mark_refund_delivered.short_description = 'Mark refund as Delivered (Refunded)'


class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'user',
        'ordered_date',
        'status',
        'payment_status',
        'refund_status',
        'total_amount',
        'ref_code',
    ]
    list_display_links = ['id', 'user']
    list_editable = ['status', 'payment_status', 'refund_status']
    list_filter = [
        'status',
        'payment_status',
        'refund_status',
        'ordered',
        'ordered_date',
    ]
    search_fields = [
        'user__username',
        'user__email',
        'ref_code',
        'razorpay_order_id',
        'razorpay_payment_id',
    ]
    readonly_fields = [
        'start_date',
        'ordered_date',
        'razorpay_order_id',
        'razorpay_payment_id',
        'razorpay_signature',
        'total_amount',
        'ref_code',
    ]
    fieldsets = (
        ('Order', {
            'fields': ('user', 'ref_code', 'ordered', 'ordered_date', 'start_date', 'total_amount', 'coupon')
        }),
        ('Tracking', {
            'fields': ('status', 'delivered_date', 'being_delivered', 'received'),
            'description': 'Update order progress here. The customer sees these on the Track Order page.'
        }),
        ('Payment', {
            'fields': ('payment_status', 'payment', 'razorpay_order_id', 'razorpay_payment_id', 'razorpay_signature'),
        }),
        ('Refund', {
            'fields': ('refund_status', 'refund_requested', 'refund_granted', 'refund_reason'),
            'description': 'Approve or reject the refund here. Set status to "Refund Delivered" after refund is processed.'
        }),
        ('Addresses', {
            'fields': ('billing_address', 'shipping_address'),
        }),
        ('Admin Notes', {
            'fields': ('admin_note',),
            'classes': ('collapse',),
        }),
    )
    actions = [
        mark_order_confirmed,
        mark_order_shipped,
        mark_order_delivered,
        mark_payment_paid,
        mark_payment_unpaid,
        approve_refund,
        reject_refund,
        mark_refund_delivered,
    ]
    inlines = [OrderItemInline]
    exclude = ('items',)

    def save_model(self, request, obj, form, change):
        # Auto-set delivered_date when admin marks DELIVERED.
        if obj.status == 'DELIVERED' and not obj.delivered_date:
            obj.delivered_date = timezone.now()
            obj.received = True
            obj.being_delivered = False
        if obj.status == 'SHIPPED':
            obj.being_delivered = True
        super().save_model(request, obj, form, change)


class AddressAdmin(admin.ModelAdmin):
    list_display = [
        'user',
        'street_address',
        'apartment_address',
        'country',
        'zip',
        'address_type',
        'default'
    ]
    list_filter = ['default', 'address_type', 'country']
    search_fields = ['user', 'street_address', 'apartment_address', 'zip']


def copy_items(modeladmin, request, queryset):
    for object in queryset:
        object.id = None
        object.save()
copy_items.short_description = 'Copy Items'


class ItemAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'price',
        'price_inr',
        'currency',
        'category',
        'is_active',
    ]
    list_filter = ['currency', 'title', 'category', 'is_active']
    search_fields = ['title', 'category__title', 'currency']
    list_editable = ['is_active']
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ['currency', 'price_inr']
    actions = [copy_items]


class CategoryAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active']
    list_filter = ['title', 'is_active']
    search_fields = ['title', 'is_active']
    prepopulated_fields = {"slug": ("title",)}


class RefundAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'order', 'user', 'amount', 'email',
        'accepted', 'refunded', 'created_at', 'refunded_at',
    ]
    list_filter = ['accepted', 'refunded']
    search_fields = [
        'order__ref_code', 'email',
        'user__username', 'order__user__username',
    ]
    readonly_fields = ['created_at']
    autocomplete_fields = ['order']


class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'order', 'method', 'amount',
        'razorpay_payment_id', 'timestamp',
    ]
    list_filter = ['method', 'timestamp']
    search_fields = [
        'user__username', 'user__email',
        'razorpay_payment_id', 'razorpay_order_id',
        'order__ref_code',
    ]
    readonly_fields = ['timestamp']
    autocomplete_fields = ['order']


admin.site.register(Item, ItemAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(Slide)
admin.site.register(OrderItem)
admin.site.register(Order, OrderAdmin)
admin.site.register(Payment, PaymentAdmin)
admin.site.register(Coupon)
admin.site.register(Refund, RefundAdmin)
admin.site.register(BillingAddress, AddressAdmin)
