from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist, ValidationError as DjangoValidationError
from django.core.validators import validate_email as django_validate_email
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, View
from django.shortcuts import redirect
from django.utils import timezone
from django.core.paginator import Paginator
from django.urls import reverse
from .forms import CheckoutForm, CheckoutSummaryForm, CouponForm, RefundForm, REFUND_REASON_CHOICES
from .models import Item, OrderItem, Order, BillingAddress, Payment, Coupon, Refund, Category
from django.http import HttpResponseRedirect
from django.http import JsonResponse
from django.shortcuts import render
from django.shortcuts import redirect
from django.contrib import messages
from .models import Newsletter
from .forms import NewsletterForm
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from decimal import Decimal
import hashlib
import hmac
import razorpay


# Create your views here.
import random
import string
import stripe
stripe.api_key = settings.STRIPE_SECRET_KEY

PRICE_RANGE_MAP = {
    '0-50': (0, 50),
    '50-100': (50, 100),
    '100-150': (100, 150),
    '150-200': (150, 200),
    '200+': (200, None),
}


def apply_price_and_sorting(queryset, request):
    price_range = request.GET.get('price_range', '')
    sort = request.GET.get('sort', '')

    if price_range in PRICE_RANGE_MAP:
        min_price, max_price = PRICE_RANGE_MAP[price_range]
        queryset = queryset.filter(price__gte=min_price)
        if max_price is not None:
            queryset = queryset.filter(price__lt=max_price)

    if sort == 'price_low_high':
        queryset = queryset.order_by('price')
    elif sort == 'price_high_low':
        queryset = queryset.order_by('-price')
    elif sort == 'title_az':
        queryset = queryset.order_by('title')
    elif sort == 'title_za':
        queryset = queryset.order_by('-title')
    else:
        queryset = queryset.order_by('-id')

    return queryset


def create_ref_code():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=20))


def get_razorpay_client():
    return razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )


class CheckoutSummaryView(LoginRequiredMixin, View):
    """
    Step 1 of checkout: show order summary and collect billing + delivery
    addresses. On success, attach addresses to the active order and redirect
    to the payment method selection page.
    """
    template_name = "checkout.html"

    def get(self, request, *args, **kwargs):
        try:
            order = Order.objects.get(user=request.user, ordered=False)
        except ObjectDoesNotExist:
            messages.error(request, "You do not have an active order")
            return redirect("core:order-summary")

        if order.items.count() == 0:
            messages.error(request, "Your cart is empty.")
            return redirect("core:order-summary")

        form = CheckoutSummaryForm()
        context = {
            "order": order,
            "form": form,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        try:
            order = Order.objects.get(user=request.user, ordered=False)
        except ObjectDoesNotExist:
            messages.error(request, "You do not have an active order")
            return redirect("core:order-summary")

        form = CheckoutSummaryForm(request.POST)
        if not form.is_valid():
            context = {"order": order, "form": form}
            return render(request, self.template_name, context)

        cd = form.cleaned_data

        billing = BillingAddress.objects.create(
            user=request.user,
            street_address=cd['billing_street_address'],
            apartment_address=cd.get('billing_apartment_address') or '',
            country=cd['billing_country'],
            zip=cd['billing_zip'],
            address_type='B',
        )

        if cd.get('same_as_billing'):
            shipping = BillingAddress.objects.create(
                user=request.user,
                street_address=cd['billing_street_address'],
                apartment_address=cd.get('billing_apartment_address') or '',
                country=cd['billing_country'],
                zip=cd['billing_zip'],
                address_type='S',
            )
        else:
            shipping = BillingAddress.objects.create(
                user=request.user,
                street_address=cd['delivery_street_address'],
                apartment_address=cd.get('delivery_apartment_address') or '',
                country=cd['delivery_country'],
                zip=cd['delivery_zip'],
                address_type='S',
            )

        order.billing_address = billing
        order.shipping_address = shipping
        order.save(update_fields=["billing_address", "shipping_address"])

        return redirect("core:payment-method")


class PaymentMethodView(LoginRequiredMixin, View):
    """
    Step 2 of checkout: show payment options (Cash on Delivery and
    Razorpay dummy) once addresses are attached to the order.
    """
    template_name = "payment_method.html"

    def get(self, request, *args, **kwargs):
        try:
            order = Order.objects.get(user=request.user, ordered=False)
        except ObjectDoesNotExist:
            messages.error(request, "You do not have an active order")
            return redirect("core:order-summary")

        if not order.billing_address or not order.shipping_address:
            messages.warning(request, "Please provide billing and delivery addresses to continue.")
            return redirect("core:checkout")

        context = {
            "order": order,
            "razorpay_key_id": settings.RAZORPAY_KEY_ID,
            "stripe_public_key": settings.STRIPE_PUBLIC_KEY,
        }
        return render(request, self.template_name, context)


# Kept as alias for backwards compatibility with existing imports.
RazorpayCheckoutView = CheckoutSummaryView


@login_required
def cash_on_delivery(request):
    """
    Place the current cart order using Cash on Delivery.
    This creates a successful "placed" order so users can see it in My Orders
    and admins can see it in reports.
    """
    if request.method != "POST":
        return redirect("core:checkout")

    try:
        order = Order.objects.get(user=request.user, ordered=False)
    except Order.DoesNotExist:
        messages.error(request, "You do not have an active order.")
        return redirect("core:order-summary")

    if order.items.count() == 0:
        messages.error(request, "Your cart is empty.")
        return redirect("core:order-summary")

    # COD: payment is collected at delivery, so status remains PENDING.
    order.total_amount = Decimal(str(order.get_total()))
    order.payment_status = "PENDING"
    order.ordered = True
    order.ordered_date = timezone.now()
    order.ref_code = create_ref_code()
    order.razorpay_order_id = None
    order.razorpay_payment_id = None
    order.razorpay_signature = None
    order.save(
        update_fields=[
            "total_amount",
            "payment_status",
            "ordered",
            "ordered_date",
            "ref_code",
            "razorpay_order_id",
            "razorpay_payment_id",
            "razorpay_signature",
        ]
    )

    order.items.update(ordered=True)

    messages.success(request, "Order placed successfully. Payment pending (Cash on Delivery).")
    return redirect("core:my-orders")


class MyOrdersView(LoginRequiredMixin, View):
    template_name = "my_orders.html"

    def get(self, request, *args, **kwargs):
        orders = (
            Order.objects.filter(user=request.user, ordered=True)
            .order_by("-ordered_date")
            .prefetch_related("items__item")
        )
        return render(request, self.template_name, {"orders": orders})


@login_required
def create_order_api(request):
    if request.method != "POST":
        return JsonResponse({"status": "failed", "message": "Method not allowed"}, status=405)

    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        return JsonResponse({"status": "failed", "message": "Razorpay is not configured"}, status=500)

    try:
        order = Order.objects.get(user=request.user, ordered=False)
    except Order.DoesNotExist:
        return JsonResponse({"status": "failed", "message": "Active cart/order not found"}, status=404)

    if not order.billing_address or not order.shipping_address:
        return JsonResponse({"status": "failed", "message": "Please add billing and delivery addresses first."}, status=400)

    total_inr = Decimal(str(order.get_total()))
    amount_paise = int(total_inr * 100)
    if amount_paise < 100:
        return JsonResponse({"status": "failed", "message": "Minimum amount is 100 paise"}, status=400)

    receipt = f"order_{order.id}_{int(timezone.now().timestamp())}"

    try:
        razorpay_order = get_razorpay_client().order.create({
            "amount": amount_paise,
            "currency": "INR",
            "receipt": receipt
        })
    except Exception as exc:
        error_text = str(exc).lower()
        if "authentication" in error_text or "key" in error_text:
            return JsonResponse({"status": "failed", "message": "Razorpay authentication failed"}, status=401)
        return JsonResponse({"status": "failed", "message": "Unable to create Razorpay order"}, status=500)

    order.total_amount = total_inr
    order.razorpay_order_id = razorpay_order["id"]
    order.payment_status = "PENDING"
    order.save(update_fields=["total_amount", "razorpay_order_id", "payment_status"])

    return JsonResponse({
        "status": "success",
        "order_id": razorpay_order["id"],
        "amount": razorpay_order["amount"],
        "currency": razorpay_order["currency"]
    })


@login_required
def verify_payment_api(request):
    if request.method != "POST":
        return JsonResponse({"status": "failed", "message": "Method not allowed"}, status=405)

    razorpay_order_id = request.POST.get("razorpay_order_id")
    razorpay_payment_id = request.POST.get("razorpay_payment_id")
    razorpay_signature = request.POST.get("razorpay_signature")

    if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
        return JsonResponse({"status": "failed", "message": "Missing payment details"}, status=400)

    try:
        order = Order.objects.get(
            user=request.user,
            razorpay_order_id=razorpay_order_id
        )
    except Order.DoesNotExist:
        return JsonResponse({"status": "failed", "message": "Order not found"}, status=404)

    try:
        payload = f"{razorpay_order_id}|{razorpay_payment_id}".encode("utf-8")
        generated_signature = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
            payload,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(generated_signature, razorpay_signature):
            order.payment_status = "FAILED"
            order.save(update_fields=["payment_status"])
            return JsonResponse({"status": "failed", "message": "Signature mismatch"}, status=400)

        order.razorpay_payment_id = razorpay_payment_id
        order.razorpay_signature = razorpay_signature
        order.payment_status = "PAID"
        order.ordered = True
        order.ordered_date = timezone.now()
        order.ref_code = create_ref_code()
        order.save(update_fields=[
            "razorpay_payment_id",
            "razorpay_signature",
            "payment_status",
            "ordered",
            "ordered_date",
            "ref_code",
        ])
        order.items.update(ordered=True)
        return JsonResponse({
            "status": "success",
            "redirect_url": reverse("core:my-orders")
        })
    except Exception:
        order.payment_status = "FAILED"
        order.save(update_fields=["payment_status"])
        return JsonResponse({"status": "failed", "message": "Payment verification failed"}, status=400)


@login_required
def payment_success(request):
    order_id = request.GET.get("order_id")
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "payment_success.html", {"order": order})


# ===================== Stripe Checkout =====================

def _stripe_unit_amount(item):
    """Return Stripe unit amount in the smallest currency unit (paise/cents)."""
    if item.price_inr is not None:
        base = item.price_inr
    elif item.discount_price:
        base = item.discount_price
    else:
        base = item.price
    return int(round(float(base) * 100))


@login_required
def stripe_create_session(request):
    """
    Create a Stripe Checkout Session and redirect the user to the
    Stripe-hosted payment page.
    """
    if request.method != "POST":
        return redirect("core:payment-method")

    if not settings.STRIPE_SECRET_KEY:
        messages.error(request, "Stripe is not configured.")
        return redirect("core:payment-method")

    try:
        order = Order.objects.get(user=request.user, ordered=False)
    except Order.DoesNotExist:
        messages.error(request, "You do not have an active order.")
        return redirect("core:order-summary")

    if order.items.count() == 0:
        messages.error(request, "Your cart is empty.")
        return redirect("core:order-summary")

    if not order.billing_address or not order.shipping_address:
        messages.warning(request, "Please add billing and delivery addresses first.")
        return redirect("core:checkout")

    stripe.api_key = settings.STRIPE_SECRET_KEY
    currency = getattr(settings, "STRIPE_CURRENCY", "inr") or "inr"

    line_items = []
    for oi in order.items.all():
        line_items.append({
            "price_data": {
                "currency": currency,
                "product_data": {"name": oi.item.title},
                "unit_amount": _stripe_unit_amount(oi.item),
            },
            "quantity": oi.quantity,
        })

    if order.coupon and order.coupon.amount:
        # Represent the coupon as a negative-priced line by reducing first item,
        # but Stripe doesn't allow negative line items in mode=payment. Instead,
        # we adjust the unit amount of the first item to absorb the discount.
        coupon_paise = int(round(float(order.coupon.amount) * 100))
        if line_items and coupon_paise > 0:
            first = line_items[0]
            new_unit = max(first["price_data"]["unit_amount"] - coupon_paise, 0)
            first["price_data"]["unit_amount"] = new_unit
            first["price_data"]["product_data"]["name"] += f" (coupon {order.coupon.code} applied)"

    success_url = request.build_absolute_uri(reverse("core:stripe-success")) + "?session_id={CHECKOUT_SESSION_ID}"
    cancel_url = request.build_absolute_uri(reverse("core:stripe-cancel"))

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=line_items,
            mode="payment",
            success_url=success_url,
            cancel_url=cancel_url,
            customer_email=(request.user.email or None),
            metadata={
                "order_id": str(order.id),
                "user_id": str(request.user.id),
            },
        )
    except stripe.error.StripeError as exc:
        messages.error(request, f"Stripe error: {getattr(exc, 'user_message', None) or str(exc)}")
        return redirect("core:payment-method")
    except Exception as exc:
        messages.error(request, f"Unable to create Stripe session: {exc}")
        return redirect("core:payment-method")

    order.stripe_session_id = session.id
    order.total_amount = Decimal(str(order.get_total()))
    order.payment_status = "PENDING"
    order.save(update_fields=["stripe_session_id", "total_amount", "payment_status"])

    return redirect(session.url, permanent=False)


@login_required
def stripe_success(request):
    """
    Stripe redirects here after a successful Checkout Session payment.
    We re-fetch the session, confirm payment_status='paid', then mark
    the order as PAID and ordered.
    """
    session_id = request.GET.get("session_id")
    if not session_id:
        messages.error(request, "Missing Stripe session.")
        return redirect("core:payment-method")

    try:
        order = Order.objects.get(user=request.user, stripe_session_id=session_id)
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect("core:order-summary")

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        session = stripe.checkout.Session.retrieve(session_id)
    except stripe.error.StripeError as exc:
        messages.error(request, f"Could not verify Stripe payment: {exc}")
        return redirect("core:payment-method")

    if getattr(session, "payment_status", None) != "paid":
        messages.warning(
            request,
            f"Stripe payment is not completed (status: {getattr(session, 'payment_status', 'unknown')})."
        )
        return redirect("core:payment-method")

    order.payment_status = "PAID"
    order.stripe_payment_intent_id = getattr(session, "payment_intent", "") or ""
    order.ordered = True
    order.ordered_date = timezone.now()
    if not order.ref_code:
        order.ref_code = create_ref_code()
    order.save(update_fields=[
        "payment_status",
        "stripe_payment_intent_id",
        "ordered",
        "ordered_date",
        "ref_code",
    ])
    order.items.update(ordered=True)

    messages.success(request, "Payment successful via Stripe.")
    return redirect("core:my-orders")


@login_required
def stripe_cancel(request):
    messages.info(request, "Stripe payment was cancelled. You can try again or choose another method.")
    return redirect("core:payment-method")



class PaymentView(View):

    def get(self, *args, **kwargs):
        try:
            order = Order.objects.get(user=self.request.user, ordered=False)
        except ObjectDoesNotExist:
            messages.error(self.request, "No active order")
            return redirect("core:checkout")

        if order.billing_address:
            context = {
                'order': order,
                'DISPLAY_COUPON_FORM': False
            }
            return render(self.request, "payment.html", context)
        else:
            messages.warning(self.request, "You have not added a billing address")
            return redirect("core:checkout")

    def post(self, *args, **kwargs):
        try:
            order = Order.objects.get(user=self.request.user, ordered=False)
        except ObjectDoesNotExist:
            messages.error(self.request, "No active order")
            return redirect("core:checkout")

        token = self.request.POST.get('stripeToken')
        amount = int(order.get_total() * 100)

        if not token:
            messages.error(self.request, "Invalid payment token")
            return redirect("core:payment", payment_option='stripe')

        try:
            charge = stripe.Charge.create(
                amount=amount,
                currency="usd",
                source=token
            )

            payment = Payment()
            payment.stripe_charge_id = charge['id']
            payment.user = self.request.user
            payment.amount = order.get_total()
            payment.save()

            order.ordered = True
            order.payment = payment
            order.ref_code = create_ref_code()
            order.save()

            messages.success(self.request, "Order was successful")
            return redirect("/")

        except stripe.error.CardError as e:
            err = e.json_body.get('error', {})
            messages.error(self.request, err.get('message'))
            return redirect("/")

        except stripe.error.StripeError:
            messages.error(self.request, "Something went wrong with Stripe")
            return redirect("/")

        except Exception:
            messages.error(self.request, "Serious error occurred")
            return redirect("/")

class HomeView(ListView):
    template_name = "index.html"
    queryset = Item.objects.filter(is_active=True)
    context_object_name = 'items'


class OrderSummaryView(LoginRequiredMixin, View):
    def get(self, *args, **kwargs):
        try:
            order = Order.objects.get(user=self.request.user, ordered=False)
            context = {
                'object': order,
                'couponform': CouponForm(),
            }
            return render(self.request, 'order_summary.html', context)
        except ObjectDoesNotExist:
            messages.error(self.request, "You do not have an active order")
            return redirect("/")


class ShopView(ListView):
    model = Item
    paginate_by = 6
    template_name = "shop.html"

    def get_queryset(self):
        queryset = Item.objects.filter(is_active=True)
        return apply_price_and_sorting(queryset, self.request)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_sort'] = self.request.GET.get('sort', '')
        context['selected_price_range'] = self.request.GET.get('price_range', '')
        context['results_count'] = self.get_queryset().count()
        return context


class ItemDetailView(DetailView):
    model = Item
    template_name = "product-detail.html"


# class CategoryView(DetailView):
#     model = Category
#     template_name = "category.html"

class CategoryView(View):
    def get(self, *args, **kwargs):
        category = Category.objects.get(slug=self.kwargs['slug'])
        item = Item.objects.filter(category=category, is_active=True)
        filtered_items = apply_price_and_sorting(item, self.request)

        paginator = Paginator(filtered_items, 6)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        context = {
            'object_list': page_obj.object_list,
            'category_title': category,
            'category_description': category.description,
            'category_image': category.image,
            'selected_sort': self.request.GET.get('sort', ''),
            'selected_price_range': self.request.GET.get('price_range', ''),
            'results_count': filtered_items.count(),
            'is_paginated': page_obj.has_other_pages(),
            'page_obj': page_obj,
        }
        return render(self.request, "category.html", context)




class CheckoutView(View):

    def get(self, *args, **kwargs):
        try:
            order = Order.objects.get(user=self.request.user, ordered=False)
            # Clear coupon on checkout access (handles back nav from payment)
            if order.coupon:
                order.coupon = None
                order.save()
                messages.info(self.request, "Coupon cleared for checkout")
            
            form = CheckoutForm()

            context = {
                'form': form,
                'couponform': CouponForm(),
                'order': order,
                'DISPLAY_COUPON_FORM': True
            }
            return render(self.request, "checkout.html", context)

        except ObjectDoesNotExist:
            messages.info(self.request, "You do not have an active order")
            return redirect("core:order-summary")  # FIXED (no loop)

    def post(self, *args, **kwargs):
        form = CheckoutForm(self.request.POST or None)

        try:
            order = Order.objects.get(user=self.request.user, ordered=False)

            if form.is_valid():
                street_address = form.cleaned_data.get('street_address')
                apartment_address = form.cleaned_data.get('apartment_address')
                country = form.cleaned_data.get('country')
                zip_code = form.cleaned_data.get('zip')
                payment_option = form.cleaned_data.get('payment_option')

                billing_address = BillingAddress(
                    user=self.request.user,
                    street_address=street_address,
                    apartment_address=apartment_address,
                    country=country,
                    zip=zip_code,
                    address_type='B'
                )
                billing_address.save()

                order.billing_address = billing_address
                order.save()

                if payment_option == 'S':
                    return redirect('core:payment', payment_option='stripe')

                elif payment_option == 'P':
                    return redirect('core:payment', payment_option='paypal')

                else:
                    messages.warning(self.request, "Invalid payment option")
                    return redirect('core:checkout')

            # 🔥 FIX: handle invalid form
            messages.warning(self.request, "Form is not valid")
            return redirect('core:checkout')

        except ObjectDoesNotExist:
            messages.error(self.request, "You do not have an active order")
            return redirect("core:order-summary")

# def home(request):
#     context = {
#         'items': Item.objects.all()
#     }
#     return render(request, "index.html", context)
#
#
# def products(request):
#     context = {
#         'items': Item.objects.all()
#     }
#     return render(request, "product-detail.html", context)
#
#
# def shop(request):
#     context = {
#         'items': Item.objects.all()
#     }
#     return render(request, "shop.html", context)


@login_required
def add_to_cart(request, slug):
    item = get_object_or_404(Item, slug=slug)
    order_item, created = OrderItem.objects.get_or_create(
        item=item,
        user=request.user,
        ordered=False
    )
    order_qs = Order.objects.filter(user=request.user, ordered=False)
    if order_qs.exists():
        order = order_qs[0]
        if order.items.filter(item__slug=item.slug).exists():
            order_item.quantity += 1
            order_item.save()
            messages.info(request, "Item qty was updated.")
            return redirect("core:order-summary")
        else:
            order.items.add(order_item)
            messages.info(request, "Item was added to your cart.")
            return redirect("core:order-summary")
    else:
        ordered_date = timezone.now()
        order = Order.objects.create(
            user=request.user, ordered_date=ordered_date)
        order.items.add(order_item)
        messages.info(request, "Item was added to your cart.")
    return redirect("core:order-summary")


@login_required
def remove_from_cart(request, slug):
    item = get_object_or_404(Item, slug=slug)
    order_qs = Order.objects.filter(
        user=request.user,
        ordered=False)
    if order_qs.exists():
        order = order_qs[0]
        # check if the order item is in the order
        if order.items.filter(item__slug=item.slug).exists():
            order_item = OrderItem.objects.filter(
                item=item,
                user=request.user,
                ordered=False
            )[0]
            order.items.remove(order_item)
            messages.info(request, "Item was removed from your cart.")
            return redirect("core:order-summary")
        else:
            # add a message saying the user dosent have an order
            messages.info(request, "Item was not in your cart.")
            return redirect("core:product", slug=slug)
    else:
        # add a message saying the user dosent have an order
        messages.info(request, "u don't have an active order.")
        return redirect("core:product", slug=slug)
    return redirect("core:product", slug=slug)


@login_required
def remove_single_item_from_cart(request, slug):
    item = get_object_or_404(Item, slug=slug)
    order_qs = Order.objects.filter(
        user=request.user,
        ordered=False)
    if order_qs.exists():
        order = order_qs[0]
        # check if the order item is in the order
        if order.items.filter(item__slug=item.slug).exists():
            order_item = OrderItem.objects.filter(
                item=item,
                user=request.user,
                ordered=False
            )[0]
            if order_item.quantity > 1:
                order_item.quantity -= 1
                order_item.save()
            else:
                order.items.remove(order_item)
            messages.info(request, "This item qty was updated.")
            return redirect("core:order-summary")
        else:
            # add a message saying the user dosent have an order
            messages.info(request, "Item was not in your cart.")
            return redirect("core:product", slug=slug)
    else:
        # add a message saying the user dosent have an order
        messages.info(request, "u don't have an active order.")
        return redirect("core:product", slug=slug)
    return redirect("core:product", slug=slug)


def get_coupon(code):
    """Return Coupon by exact code (case-insensitive), or None if missing."""
    if not code:
        return None
    try:
        return Coupon.objects.get(code__iexact=code.strip())
    except Coupon.DoesNotExist:
        return None


class AddCouponView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        redirect_back = request.META.get('HTTP_REFERER') or reverse('core:order-summary')

        form = CouponForm(request.POST or None)
        if not form.is_valid():
            messages.error(request, "Please enter a valid coupon code.")
            return redirect(redirect_back)

        try:
            order = Order.objects.get(user=request.user, ordered=False)
        except Order.DoesNotExist:
            messages.error(request, "You do not have an active order.")
            return redirect("core:order-summary")

        code = form.cleaned_data.get('code')
        coupon = get_coupon(code)
        if coupon is None:
            messages.error(request, f"Coupon \"{code}\" does not exist.")
            return redirect(redirect_back)

        order.coupon = coupon
        order.save(update_fields=['coupon'])
        messages.success(request, f"Coupon \"{coupon.code}\" applied. You saved {coupon.amount}.")
        return redirect(redirect_back)


class RemoveCouponView(LoginRequiredMixin, View):
    def post(self, *args, **kwargs):
        try:
            order = Order.objects.get(user=self.request.user, ordered=False)
            if order.coupon:
                order.coupon = None
                order.save()
                messages.success(self.request, "Coupon removed successfully")
            else:
                messages.info(self.request, "No coupon applied")
        except Order.DoesNotExist:
            messages.error(self.request, "No active order")
        return redirect("core:order-summary")


class RequestRefundView(LoginRequiredMixin, View):
    """
    Refund request flow tied to a specific order. A user can only request a
    refund when:
      - the order is theirs (ordered=True)
      - it has been DELIVERED
      - payment is PAID
      - no refund is already in progress
    """

    def _eligibility_error(self, order):
        if order.status != 'DELIVERED':
            return "Refunds can only be requested after the order is delivered."
        if order.payment_status != 'PAID':
            return "Refunds are only available for paid orders."
        if order.refund_status in ('REQUESTED', 'APPROVED', 'REFUNDED'):
            return "A refund has already been processed or requested for this order."
        return None

    def get(self, request, *args, **kwargs):
        order_id = kwargs.get('order_id')
        order = get_object_or_404(Order, id=order_id, user=request.user, ordered=True)

        error = self._eligibility_error(order)
        if error:
            messages.info(request, error)
            return redirect("core:track-order", order_id=order.id)

        form = RefundForm(initial={'ref_code': order.ref_code, 'email': request.user.email})
        return render(request, "request_refund.html", {'form': form, 'order': order})

    def post(self, request, *args, **kwargs):
        order_id = kwargs.get('order_id')
        order = get_object_or_404(Order, id=order_id, user=request.user, ordered=True)

        error = self._eligibility_error(order)
        if error:
            messages.error(request, error)
            return redirect("core:track-order", order_id=order.id)

        form = RefundForm(request.POST)
        if not form.is_valid():
            return render(request, "request_refund.html", {'form': form, 'order': order})

        category = form.cleaned_data.get('reason_category')
        category_label = dict(REFUND_REASON_CHOICES).get(category, category)
        feedback = form.cleaned_data.get('message')
        email = form.cleaned_data.get('email')

        combined_reason = f"[{category_label}] {feedback}"

        order.refund_status = 'REQUESTED'
        order.refund_requested = True
        order.refund_reason = combined_reason
        order.save(update_fields=['refund_status', 'refund_requested', 'refund_reason'])

        Refund.objects.create(
            order=order,
            user=request.user,
            amount=Decimal(str(order.total_amount or 0)),
            reason=combined_reason,
            email=email,
        )

        messages.success(request, "Refund request submitted. An admin will review it shortly.")
        return redirect("core:track-order", order_id=order.id)


class TrackOrderView(LoginRequiredMixin, View):
    """Customer-facing order tracking page with status stepper."""
    def get(self, request, *args, **kwargs):
        order_id = kwargs.get('order_id')
        order = get_object_or_404(Order, id=order_id, user=request.user, ordered=True)
        context = {
            'order': order,
            'stages': order.get_tracking_stages(),
            'refund_stages': order.get_refund_stages(),
        }
        return render(request, "track_order.html", context)


class OrderInvoiceView(LoginRequiredMixin, View):
    """Printable order invoice. Customers see their own orders only."""
    def get(self, request, *args, **kwargs):
        order_id = kwargs.get('order_id')
        if request.user.is_staff:
            order = get_object_or_404(Order, id=order_id, ordered=True)
        else:
            order = get_object_or_404(Order, id=order_id, user=request.user, ordered=True)
        return render(request, "order_invoice.html", {'order': order})

def subscribe_newsletter(request):
    if request.method != "POST":
        return redirect('/')

    email = (request.POST.get('email') or '').strip().lower()

    try:
        django_validate_email(email)
    except DjangoValidationError:
        messages.error(request, "Please enter a valid email address.")
        return redirect(request.META.get('HTTP_REFERER') or '/')

    if Newsletter.objects.filter(email__iexact=email).exists():
        messages.info(request, "This email is already subscribed.")
        return redirect(request.META.get('HTTP_REFERER') or '/')

    Newsletter.objects.create(email=email)

    smtp_configured = bool(settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD)
    is_console_backend = 'console' in (getattr(settings, 'EMAIL_BACKEND', '') or '').lower()

    if not smtp_configured or is_console_backend:
        messages.warning(
            request,
            "Subscribed successfully, but no email was sent because SMTP is not configured. "
            "Add EMAIL_HOST_USER and EMAIL_HOST_PASSWORD to your .env file (Gmail App Password) "
            "and restart the server to enable real emails."
        )
        return redirect(request.META.get('HTTP_REFERER') or '/')

    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', None) or settings.EMAIL_HOST_USER
    subject = "Welcome to LensCraft — your subscription is confirmed"

    site_url = request.build_absolute_uri('/')
    ctx = {'site_url': site_url, 'email': email}
    text_body = render_to_string('emails/newsletter_welcome.txt', ctx)
    html_body = render_to_string('emails/newsletter_welcome.html', ctx)

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=from_email,
            to=[email],
            reply_to=[settings.EMAIL_HOST_USER],
        )
        msg.attach_alternative(html_body, "text/html")
        sent_count = msg.send(fail_silently=False)
    except Exception as exc:
        messages.error(
            request,
            f"Subscribed, but the confirmation email could not be sent: {exc}. "
            "Check your Gmail App Password and that 2-Step Verification is enabled."
        )
        return redirect(request.META.get('HTTP_REFERER') or '/')

    if sent_count:
        messages.success(request, "Subscribed successfully. Please check your inbox for a confirmation email.")
    else:
        messages.warning(request, "Subscribed, but the email server reported it sent 0 messages. Please verify your SMTP credentials.")
    return redirect(request.META.get('HTTP_REFERER') or '/')


def set_currency(request):
    # Currency switching removed: INR-only project.
    return redirect(request.META.get('HTTP_REFERER') or '/')