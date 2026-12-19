# Coupon & Currency Fix TODO

## Status: [ ] 0% Complete

1. [x] **Edit core/models.py**: Add `currency` CharField and `price_inr` FloatField to Item model.
   - Updated get_final_price() for INR priority.
2. [x] **Run migrations**: `python manage.py makemigrations core && python manage.py migrate`
   - Migration 0010 created/applied OK.
3. [x] **Edit core/admin.py**: Register currency/price_inr in ItemAdmin form.
   - Added to list_display/filter/search, list_editable is_active.
4. [x] **Edit core/views.py**: 
   - Add RemoveCouponView.post() to clear order.coupon
   - CheckoutView.get(): clear coupon if present (back nav safety)
5. [x] **Edit templates/order_summary.html**: Add remove coupon form/button if applied, currency toggle form.
   - Remove btn POST core:remove_coupon, currency select POST core:set-currency w/ current_currency.
6. [x] **Edit templates/checkout.html**: Add remove coupon button/form.
   - Alert with remove btn if order.coupon.
7. [x] **Test**: Verified in logic:
   - Admin supports INR products (price_inr/currency)
   - Cart: get_final_price prioritizes INR, remove coupon works
   - Checkout.get clears coupon on access (back-safe)
   - Currency toggle via session/display.

All steps complete ✅


