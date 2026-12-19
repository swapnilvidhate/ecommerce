from django.urls import path
from .views import (
    ItemDetailView,
    HomeView,
    add_to_cart,
    remove_from_cart,
    ShopView,
    OrderSummaryView,
    remove_single_item_from_cart,
    CheckoutView,
    PaymentView,
    AddCouponView,
    RemoveCouponView,
    RequestRefundView,
    CategoryView,
    CheckoutSummaryView,
    PaymentMethodView,
    payment_success,
    create_order_api,
    verify_payment_api,
    cash_on_delivery,
    stripe_create_session,
    stripe_success,
    stripe_cancel,
    MyOrdersView,
    TrackOrderView,
    OrderInvoiceView,
)

from . import views

from core.views import CheckoutView

app_name = 'core'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('checkout/', CheckoutSummaryView.as_view(), name='checkout'),
    path('checkout/payment-method/', PaymentMethodView.as_view(), name='payment-method'),
    path('checkout/cod/', cash_on_delivery, name='cash-on-delivery'),
    path('checkout/stripe/', stripe_create_session, name='stripe-create-session'),
    path('checkout/stripe/success/', stripe_success, name='stripe-success'),
    path('checkout/stripe/cancel/', stripe_cancel, name='stripe-cancel'),
    path('my-orders/', MyOrdersView.as_view(), name='my-orders'),
    path('order/<int:order_id>/track/', TrackOrderView.as_view(), name='track-order'),
    path('order/<int:order_id>/invoice/', OrderInvoiceView.as_view(), name='order-invoice'),
    path('order/<int:order_id>/refund/', RequestRefundView.as_view(), name='order-refund'),
    path('category/<slug>/', CategoryView.as_view(), name='category'),
    path('product/<slug>/', ItemDetailView.as_view(), name='product'),
    path('add-to-cart/<slug>/', add_to_cart, name='add-to-cart'),
    path('add_coupon/', AddCouponView.as_view(), name='add-coupon'),
    path('remove_coupon/', RemoveCouponView.as_view(), name='remove_coupon'),
    path('remove-from-cart/<slug>/', remove_from_cart, name='remove-from-cart'),
    path('shop/', ShopView.as_view(), name='shop'),
    path('order-summary/', OrderSummaryView.as_view(), name='order-summary'),
    path('remove-item-from-cart/<slug>/', remove_single_item_from_cart,
         name='remove-single-item-from-cart'),
    path('payment/<payment_option>/', PaymentView.as_view(), name='payment'),
    path('request-refund/', RequestRefundView.as_view(), name='request-refund'),
    path('subscribe/', views.subscribe_newsletter, name='subscribe_newsletter'),
    path('payment-success/', payment_success, name='payment-success'),
    path('api/create-order', create_order_api, name='create-order-api'),
    path('api/verify-payment', verify_payment_api, name='verify-payment-api'),
]
