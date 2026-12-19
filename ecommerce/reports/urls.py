from django.urls import path

from . import views


app_name = "reports"

urlpatterns = [
    path("", views.reports_home, name="home"),
    path("sales/", views.sales_report, name="sales"),
    path("sales/date-wise/", views.date_wise_sales_report, name="date_wise_sales"),
    path("customers/", views.customer_report, name="customers"),
    path("customers/purchases/", views.customer_purchase_report, name="customer_purchases"),
    path("products/sales/", views.product_sales_report, name="product_sales"),
    path("products/top-selling/", views.top_selling_products_report, name="top_selling_products"),
    path("categories/sales/", views.category_wise_sales_report, name="category_sales"),
    path("inventory/", views.inventory_report, name="inventory"),
    path("payments/", views.payment_report, name="payments"),
    path("refunds/", views.refund_report, name="refunds"),
    path("orders/status/", views.order_status_report, name="order_status"),
    path("invoice/<int:order_id>/", views.invoice_report, name="invoice"),
]

