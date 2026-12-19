from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Case, Count, ExpressionWrapper, F, FloatField, Sum, When
from django.db.models.functions import Coalesce
from django.db.models.functions import TruncDay, TruncMonth
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from core.models import Category, Item, Order, OrderItem, Payment, Refund

from .utils import export_xlsx, render_to_pdf_response, to_date


def _date_range_from_request(request):
    start_date = to_date(request.GET.get("start_date"))
    end_date = to_date(request.GET.get("end_date"))
    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date
    return start_date, end_date


def _paid_orders_qs():
    # Centralize what counts as "sales": only successfully paid orders.
    return Order.objects.filter(payment_status="PAID")


def _export_kind(request):
    kind = (request.GET.get("export") or "").lower().strip()
    return kind if kind in {"pdf", "xlsx"} else ""


@staff_member_required
def reports_home(request):
    return render(request, "reports/home.html", {"title": "Reports"})


@staff_member_required
def sales_report(request):
    """
    Sales Report:
    - total orders
    - total revenue
    - group by day/month
    """
    group_by = (request.GET.get("group_by") or "day").lower().strip()
    if group_by not in {"day", "month"}:
        group_by = "day"

    start_date, end_date = _date_range_from_request(request)

    qs = _paid_orders_qs()
    if start_date:
        qs = qs.filter(ordered_date__date__gte=start_date)
    if end_date:
        qs = qs.filter(ordered_date__date__lte=end_date)

    trunc = TruncDay("ordered_date") if group_by == "day" else TruncMonth("ordered_date")
    rows = (
        qs.annotate(period=trunc)
        .values("period")
        .annotate(total_orders=Count("id"), total_revenue=Sum("total_amount"))
        .order_by("period")
    )

    total_orders = qs.count()
    total_revenue = qs.aggregate(s=Sum("total_amount"))["s"] or Decimal("0.00")

    ctx = {
        "title": "Sales Report",
        "group_by": group_by,
        "start_date": start_date,
        "end_date": end_date,
        "rows": rows,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/sales_report_pdf.html", ctx, filename="sales-report.pdf")
    if export == "xlsx":
        headers = ["Period", "Total Orders", "Total Revenue"]
        data_rows = [
            [r["period"].strftime("%Y-%m-%d") if group_by == "day" else r["period"].strftime("%Y-%m"), r["total_orders"], float(r["total_revenue"] or 0)]
            for r in rows
        ]
        return export_xlsx("Sales Report", headers, data_rows, filename="sales-report.xlsx")

    return render(request, "reports/sales_report.html", ctx)


@staff_member_required
def date_wise_sales_report(request):
    start_date, end_date = _date_range_from_request(request)

    qs = _paid_orders_qs()
    if start_date:
        qs = qs.filter(ordered_date__date__gte=start_date)
    if end_date:
        qs = qs.filter(ordered_date__date__lte=end_date)

    total_orders = qs.count()
    total_revenue = qs.aggregate(s=Sum("total_amount"))["s"] or Decimal("0.00")

    rows = qs.order_by("-ordered_date").values("id", "ordered_date", "user__username", "total_amount")

    ctx = {
        "title": "Date-wise Sales Report",
        "start_date": start_date,
        "end_date": end_date,
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "rows": rows,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/date_wise_sales_pdf.html", ctx, filename="date-wise-sales.pdf")
    if export == "xlsx":
        headers = ["Order ID", "Ordered Date", "Customer", "Amount"]
        data_rows = [
            [r["id"], timezone.localtime(r["ordered_date"]).strftime("%Y-%m-%d %H:%M"), r["user__username"], float(r["total_amount"])]
            for r in rows
        ]
        return export_xlsx("Date-wise Sales", headers, data_rows, filename="date-wise-sales.xlsx")

    return render(request, "reports/date_wise_sales.html", ctx)


@staff_member_required
def customer_report(request):
    User = get_user_model()
    qs = User.objects.all().order_by("-date_joined").values("id", "username", "email", "date_joined")

    ctx = {
        "title": "Customer Report",
        "rows": qs,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/customer_report_pdf.html", ctx, filename="customers.pdf")
    if export == "xlsx":
        headers = ["User ID", "Username", "Email", "Date Joined"]
        data_rows = [[r["id"], r["username"], r["email"], timezone.localtime(r["date_joined"]).strftime("%Y-%m-%d %H:%M")] for r in qs]
        return export_xlsx("Customers", headers, data_rows, filename="customers.xlsx")

    return render(request, "reports/customer_report.html", ctx)


@staff_member_required
def customer_purchase_report(request):
    User = get_user_model()
    rows = (
        User.objects.all()
        .annotate(total_orders=Count("order", filter=None))
        .values("id", "username", "email", "total_orders")
    )
    # Use paid orders for spend aggregation.
    spend = (
        _paid_orders_qs()
        .values("user_id")
        .annotate(total_spent=Sum("total_amount"), paid_orders=Count("id"))
    )
    spend_map = {s["user_id"]: s for s in spend}
    enriched = []
    for r in rows.order_by("username"):
        s = spend_map.get(r["id"], {"total_spent": Decimal("0.00"), "paid_orders": 0})
        enriched.append(
            {
                "id": r["id"],
                "username": r["username"],
                "email": r["email"],
                "paid_orders": s["paid_orders"],
                "total_spent": s["total_spent"] or Decimal("0.00"),
            }
        )

    ctx = {
        "title": "Customer Purchase Report",
        "rows": enriched,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/customer_purchase_pdf.html", ctx, filename="customer-purchases.pdf")
    if export == "xlsx":
        headers = ["User ID", "Username", "Email", "Paid Orders", "Total Spent"]
        data_rows = [[r["id"], r["username"], r["email"], r["paid_orders"], float(r["total_spent"])] for r in enriched]
        return export_xlsx("Customer Purchases", headers, data_rows, filename="customer-purchases.xlsx")

    return render(request, "reports/customer_purchase.html", ctx)


@staff_member_required
def product_sales_report(request):
    start_date, end_date = _date_range_from_request(request)
    category_id = request.GET.get("category") or ""

    paid_orders = _paid_orders_qs()
    if start_date:
        paid_orders = paid_orders.filter(ordered_date__date__gte=start_date)
    if end_date:
        paid_orders = paid_orders.filter(ordered_date__date__lte=end_date)

    orderitems = OrderItem.objects.filter(order__in=paid_orders)
    if category_id.isdigit():
        orderitems = orderitems.filter(item__category_id=int(category_id))

    unit_price = Case(
        When(item__price_inr__isnull=False, then=F("item__price_inr")),
        default=Coalesce(F("item__discount_price"), F("item__price")),
        output_field=FloatField(),
    )
    line_total = ExpressionWrapper(F("quantity") * unit_price, output_field=FloatField())

    rows = (
        orderitems.values("item_id", "item__title")
        .annotate(quantity_sold=Sum("quantity"), total_revenue=Sum(line_total))
        .order_by("-quantity_sold")
    )

    categories = Category.objects.all().order_by("title")

    ctx = {
        "title": "Product Sales Report",
        "rows": rows,
        "categories": categories,
        "category_id": category_id,
        "start_date": start_date,
        "end_date": end_date,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/product_sales_pdf.html", ctx, filename="product-sales.pdf")
    if export == "xlsx":
        headers = ["Product", "Quantity Sold", "Total Revenue"]
        data_rows = [[r["item__title"], int(r["quantity_sold"] or 0), float(r["total_revenue"] or 0)] for r in rows]
        return export_xlsx("Product Sales", headers, data_rows, filename="product-sales.xlsx")

    return render(request, "reports/product_sales.html", ctx)


@staff_member_required
def top_selling_products_report(request):
    limit = request.GET.get("limit") or "5"
    try:
        limit_int = max(1, min(50, int(limit)))
    except ValueError:
        limit_int = 5

    orderitems = OrderItem.objects.filter(order__payment_status="PAID")
    rows = (
        orderitems.values("item__title")
        .annotate(quantity_sold=Sum("quantity"))
        .order_by("-quantity_sold")[:limit_int]
    )

    ctx = {
        "title": "Top Selling Products",
        "rows": rows,
        "limit": limit_int,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/top_selling_products_pdf.html", ctx, filename="top-selling-products.pdf")
    if export == "xlsx":
        headers = ["Product", "Quantity Sold"]
        data_rows = [[r["item__title"], int(r["quantity_sold"] or 0)] for r in rows]
        return export_xlsx("Top Selling Products", headers, data_rows, filename="top-selling-products.xlsx")

    return render(request, "reports/top_selling_products.html", ctx)


@staff_member_required
def category_wise_sales_report(request):
    start_date, end_date = _date_range_from_request(request)

    paid_orders = _paid_orders_qs()
    if start_date:
        paid_orders = paid_orders.filter(ordered_date__date__gte=start_date)
    if end_date:
        paid_orders = paid_orders.filter(ordered_date__date__lte=end_date)

    orderitems = OrderItem.objects.filter(order__in=paid_orders)
    unit_price = Case(
        When(item__price_inr__isnull=False, then=F("item__price_inr")),
        default=Coalesce(F("item__discount_price"), F("item__price")),
        output_field=FloatField(),
    )
    line_total = ExpressionWrapper(F("quantity") * unit_price, output_field=FloatField())

    rows = (
        orderitems.values("item__category__title")
        .annotate(total_products_sold=Sum("quantity"), total_revenue=Sum(line_total))
        .order_by("-total_revenue")
    )

    ctx = {
        "title": "Category-wise Sales Report",
        "rows": rows,
        "start_date": start_date,
        "end_date": end_date,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/category_sales_pdf.html", ctx, filename="category-sales.pdf")
    if export == "xlsx":
        headers = ["Category", "Total Products Sold", "Total Revenue"]
        data_rows = [[r["item__category__title"], int(r["total_products_sold"] or 0), float(r["total_revenue"] or 0)] for r in rows]
        return export_xlsx("Category Sales", headers, data_rows, filename="category-sales.xlsx")

    return render(request, "reports/category_sales.html", ctx)


@staff_member_required
def inventory_report(request):
    category_id = request.GET.get("category") or ""
    qs = Item.objects.all().order_by("title")
    if category_id.isdigit():
        qs = qs.filter(category_id=int(category_id))

    rows = qs.values("id", "title", "stock_no", "category__title")
    categories = Category.objects.all().order_by("title")
    ctx = {
        "title": "Inventory Report",
        "rows": rows,
        "categories": categories,
        "category_id": category_id,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/inventory_pdf.html", ctx, filename="inventory.pdf")
    if export == "xlsx":
        headers = ["Product ID", "Product", "Stock", "Category"]
        data_rows = [[r["id"], r["title"], r["stock_no"], r["category__title"]] for r in rows]
        return export_xlsx("Inventory", headers, data_rows, filename="inventory.xlsx")

    return render(request, "reports/inventory.html", ctx)


@staff_member_required
def payment_report(request):
    start_date, end_date = _date_range_from_request(request)

    qs = Payment.objects.select_related("user", "order").order_by("-timestamp")
    if start_date:
        qs = qs.filter(timestamp__date__gte=start_date)
    if end_date:
        qs = qs.filter(timestamp__date__lte=end_date)

    total_transactions = qs.count()
    total_amount = qs.aggregate(s=Sum("amount"))["s"] or 0

    method_breakdown = list(
        qs.values("method")
        .annotate(count=Count("id"), amount=Sum("amount"))
        .order_by("-amount")
    )

    top_customers = list(
        qs.values("user__username", "user__email")
        .annotate(count=Count("id"), amount=Sum("amount"))
        .order_by("-amount")[:10]
    )

    rows = list(
        qs.values(
            "id",
            "order_id",
            "user__username",
            "user__email",
            "method",
            "amount",
            "razorpay_payment_id",
            "razorpay_order_id",
            "timestamp",
        )
    )

    ctx = {
        "title": "Payment Report",
        "rows": rows,
        "total_transactions": total_transactions,
        "total_amount": total_amount,
        "method_breakdown": method_breakdown,
        "top_customers": top_customers,
        "start_date": start_date,
        "end_date": end_date,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/payment_report_pdf.html", ctx, filename="payments.pdf")
    if export == "xlsx":
        headers = ["Payment ID", "Order ID", "Customer", "Email", "Method", "Amount", "Razorpay Payment ID", "Timestamp"]
        data_rows = [
            [
                r["id"],
                r["order_id"],
                r["user__username"],
                r["user__email"],
                r["method"],
                float(r["amount"] or 0),
                r["razorpay_payment_id"],
                timezone.localtime(r["timestamp"]).strftime("%Y-%m-%d %H:%M") if r["timestamp"] else "",
            ]
            for r in rows
        ]
        return export_xlsx("Payments", headers, data_rows, filename="payments.xlsx")

    return render(request, "reports/payment_report.html", ctx)


@staff_member_required
def refund_report(request):
    start_date, end_date = _date_range_from_request(request)

    qs = Refund.objects.select_related("user", "order").order_by("-created_at")
    if start_date:
        qs = qs.filter(created_at__date__gte=start_date)
    if end_date:
        qs = qs.filter(created_at__date__lte=end_date)

    total_requests = qs.count()
    total_approved = qs.filter(accepted=True).count()
    total_refunded_count = qs.filter(refunded=True).count()
    total_refunded_amount = qs.filter(refunded=True).aggregate(s=Sum("amount"))["s"] or 0
    total_requested_amount = qs.aggregate(s=Sum("amount"))["s"] or 0

    top_refund_customers = list(
        qs.filter(refunded=True)
        .values("user__username", "user__email")
        .annotate(count=Count("id"), amount=Sum("amount"))
        .order_by("-amount")[:10]
    )

    rows = list(
        qs.values(
            "id",
            "order_id",
            "user__username",
            "user__email",
            "email",
            "amount",
            "accepted",
            "refunded",
            "reason",
            "created_at",
            "refunded_at",
        )
    )

    ctx = {
        "title": "Refund Report",
        "rows": rows,
        "total_requests": total_requests,
        "total_approved": total_approved,
        "total_refunded_count": total_refunded_count,
        "total_refunded_amount": total_refunded_amount,
        "total_requested_amount": total_requested_amount,
        "top_refund_customers": top_refund_customers,
        "start_date": start_date,
        "end_date": end_date,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/refund_report_pdf.html", ctx, filename="refunds.pdf")
    if export == "xlsx":
        headers = ["Refund ID", "Order ID", "Customer", "Email", "Amount", "Approved", "Refunded", "Reason", "Created", "Refunded At"]
        data_rows = [
            [
                r["id"],
                r["order_id"],
                r["user__username"] or "",
                r["user__email"] or r["email"] or "",
                float(r["amount"] or 0),
                "Yes" if r["accepted"] else "No",
                "Yes" if r["refunded"] else "No",
                r["reason"] or "",
                timezone.localtime(r["created_at"]).strftime("%Y-%m-%d %H:%M") if r["created_at"] else "",
                timezone.localtime(r["refunded_at"]).strftime("%Y-%m-%d %H:%M") if r["refunded_at"] else "",
            ]
            for r in rows
        ]
        return export_xlsx("Refunds", headers, data_rows, filename="refunds.xlsx")

    return render(request, "reports/refund_report.html", ctx)


@staff_member_required
def order_status_report(request):
    qs = Order.objects.filter(ordered=True)
    total = qs.count()
    placed = qs.filter(status="PLACED").count()
    confirmed = qs.filter(status="CONFIRMED").count()
    shipped = qs.filter(status="SHIPPED").count()
    delivered = qs.filter(status="DELIVERED").count()
    cancelled = qs.filter(status="CANCELLED").count()
    failed = qs.filter(payment_status="FAILED").count()

    rows = [
        {"status": "Order Placed", "count": placed},
        {"status": "Confirmed", "count": confirmed},
        {"status": "Being Delivered", "count": shipped},
        {"status": "Delivered", "count": delivered},
        {"status": "Cancelled", "count": cancelled},
        {"status": "Payment Failed", "count": failed},
        {"status": "Total Orders", "count": total},
    ]

    ctx = {
        "title": "Order Status Report",
        "rows": rows,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/order_status_pdf.html", ctx, filename="order-status.pdf")
    if export == "xlsx":
        headers = ["Status", "Count"]
        data_rows = [[r["status"], r["count"]] for r in rows]
        return export_xlsx("Order Status", headers, data_rows, filename="order-status.xlsx")

    return render(request, "reports/order_status.html", ctx)


@staff_member_required
def invoice_report(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if not request.user.is_staff:
        raise Http404()

    items = order.items.select_related("item", "user").all()
    line_items = []
    for oi in items:
        line_items.append(
            {
                "product": oi.item.title,
                "quantity": oi.quantity,
                "unit_price": float(oi.get_final_price() / oi.quantity) if oi.quantity else 0,
                "line_total": float(oi.get_final_price()),
            }
        )

    ctx = {
        "title": f"Invoice - Order #{order.id}",
        "order": order,
        "line_items": line_items,
        "generated_at": timezone.now(),
        "generated_by": request.user.get_username(),
    }

    export = _export_kind(request)
    if export == "pdf":
        return render_to_pdf_response("reports/invoice_pdf.html", ctx, filename=f"invoice-order-{order.id}.pdf")

    return render(request, "reports/invoice.html", ctx)

