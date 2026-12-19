# Lenscraft Digital Eyewear Marketplace - Test Cases

## 1. Authentication Module

| Test Case ID | Module Name | Test Case Description | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC_AUTH_01** | Authentication | Verify user can register with valid details | User is on Signup page | 1. Enter valid email, username, password.<br>2. Click 'Sign Up' | Email: test@lenscraft.com<br>Pass: Valid@123 | User is successfully registered, logged in, and redirected to Home page | As expected, user successfully registered and redirected to Home. | Pass |
| **TC_AUTH_02** | Authentication | Verify registration fails if email already exists | User is on Signup page | 1. Enter an already registered email.<br>2. Click 'Sign Up' | Email: existing@lenscraft.com | Error message "Email already exists" is displayed | Error message is displayed successfully. | Pass |
| **TC_AUTH_03** | Authentication | Verify user can login with valid credentials | User is on Login page | 1. Enter valid credentials.<br>2. Click 'Login' | User: testuser<br>Pass: Valid@123 | User is logged in successfully and redirected to the Home page | As expected, user logged in and redirected. | Pass |
| **TC_AUTH_04** | Authentication | Verify login fails with wrong password or username | User is on Login page | 1. Enter valid username and wrong password.<br>2. Click 'Login' | User: testuser<br>Pass: WrongPass | Error message indicating invalid credentials is displayed | Error message is displayed successfully. | Pass |
| **TC_AUTH_05** | Authentication | Verify user can logout successfully | User is logged in | 1. Click on 'Logout' button from the navigation bar | N/A | User is logged out and redirected to Home/Login page | As expected, user logged out successfully. | Pass |
| **TC_AUTH_06** | Authentication | Verify password reset form is visible and functional | User is on Login page | 1. Click 'Forgot Password'.<br>2. Enter email.<br>3. Click 'Submit' | Email: test@lenscraft.com | Confirmation message for password reset email sent is displayed | Email confirmation message is displayed. | Pass |

---

## 2. User Module (Product & Shop)

| Test Case ID | Module Name | Test Case Description | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC_USER_01** | User Module | Verify promotional slider is visible and functional | User is on Homepage | 1. Load Homepage.<br>2. Check slider section and click arrows | N/A | Promotional slider loads correctly and navigates between slides | Slider functions correctly and images load. | Pass |
| **TC_USER_02** | User Module | Verify all eyewear products are listed on Shop page | User is on Homepage | 1. Click 'Shop' in the navigation menu | N/A | Shop page loads displaying product grid with images, titles, and prices | All products displayed properly on Shop page. | Pass |
| **TC_USER_03** | User Module | Verify products can be filtered by specific categories | User is on Shop page | 1. Click on a specific category link (e.g., 'Sunglasses', 'Computer Glasses') | Category: Sunglasses | Only eyewear products belonging to the selected category are displayed | Filter worked as expected. | Pass |
| **TC_USER_04** | User Module | Verify product detail page shows correct information | User is on Shop page | 1. Click on a product image or title | Product: "Blue Ray Cut Glasses" | Product detail page opens showing title, price, description, images, and 'Add to Cart' | Product details loaded successfully. | Pass |
| **TC_USER_05** | User Module | Verify newsletter form accepts valid email | User is on any page | 1. Scroll to Footer.<br>2. Enter email in Newsletter input.<br>3. Click 'Subscribe' | Email: sub@lenscraft.com | Success message is displayed confirming subscription | Success message displayed. | Pass |

---

## 3. Cart & Checkout Module

| Test Case ID | Module Name | Test Case Description | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC_CART_01** | Cart & Checkout | Verify user can add a product to their cart | User is logged in, on Product Detail page | 1. Click 'Add to Cart' button | N/A | Success message shown, Cart icon count in navbar increases by 1 | Item added and cart count updated. | Pass |
| **TC_CART_02** | Cart & Checkout | Verify user can view items present in their cart | User has items in cart | 1. Click on Cart icon in navbar | N/A | Order summary page loads displaying items, quantities, and totals | Order summary page displayed correctly. | Pass |
| **TC_CART_03** | Cart & Checkout | Verify user can increase/decrease item quantity | User is on Order Summary page | 1. Click '+' or '-' next to item quantity | N/A | Quantity updates, item total and order total are recalculated dynamically | Quantities and totals updated dynamically. | Pass |
| **TC_CART_04** | Cart & Checkout | Verify user can remove an item from the cart | User is on Order Summary page | 1. Click Remove icon next to an item | N/A | Item is removed, success message shown, order total updates | Item removed and totals updated. | Pass |
| **TC_CART_05** | Cart & Checkout | Verify order total decreases on apply and resets on remove | User is on Order Summary/Checkout page | 1. Enter valid coupon.<br>2. Click 'Apply'.<br>3. Click 'Remove Coupon' | Coupon: LENS20 | Total reduces on apply, and reverts to original total on remove | Coupon applied and removed successfully. | Pass |
| **TC_CART_06** | Cart & Checkout | Verify user can navigate to checkout form | User is on Order Summary with items | 1. Click 'Proceed to Checkout' button | N/A | Checkout page loads displaying Billing/Shipping Address form | Navigated to Checkout page successfully. | Pass |
| **TC_CART_07** | Cart & Checkout | Verify validation triggers on empty mandatory fields | User is on Checkout page | 1. Leave required fields blank.<br>2. Click 'Continue' | N/A | Validation error messages appear next to empty fields | Form validation worked as expected. | Pass |
| **TC_CART_08** | Cart & Checkout | Verify user can select COD and complete order | User has filled valid checkout details | 1. Select 'Cash on Delivery'.<br>2. Click 'Place Order' | N/A | Order is placed successfully, user redirected to success page | COD order placed and success page shown. | Pass |
| **TC_CART_09** | Cart & Checkout | Verify user is redirected to Razorpay checkout | User has filled valid checkout details | 1. Select 'Razorpay'.<br>2. Click 'Pay' | N/A | Razorpay payment modal opens; on success, redirected to success page | Redirected to Razorpay, payment handled. | Pass |

---

## 4. Dashboard (User Account)

| Test Case ID | Module Name | Test Case Description | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC_DASH_01** | Dashboard | Verify user can see their past and current orders | User is logged in | 1. Click 'My Orders' from user dropdown | N/A | Page loads displaying a list of orders with status, date, and amount | Order history displayed correctly. | Pass |
| **TC_DASH_02** | Dashboard | Verify user can request a refund for an order | User has a completed, paid order | 1. Navigate to 'Request Refund' page.<br>2. Fill Order Reference Code and Reason.<br>3. Submit | Ref Code: ORD-123 | Success message "Refund request received" is displayed | Refund request submitted successfully. | Pass |
| **TC_DASH_03** | Dashboard | Verify error is shown for invalid order code | User is on Request Refund page | 1. Enter invalid/non-existent Order Reference Code.<br>2. Submit | Ref Code: INVALID-99 | Error message indicating order not found is displayed | Error message for invalid order shown. | Pass |
| **TC_DASH_04** | Dashboard | Verify empty state when user has no previous orders | User is logged in, has never placed an order | 1. Click 'My Orders' from user dropdown | N/A | Page loads displaying "No orders found" and a button to continue shopping | Empty state displayed correctly. | Pass |
| **TC_DASH_05** | Dashboard | Verify navigation from Dashboard back to Shop | User is on 'My Orders' page | 1. Click on "Continue Shopping" or "Shop" in navbar | N/A | User is successfully redirected to the main Shop page | Navigation works as expected. | Pass |

---

## 5. Admin Module

| Test Case ID | Module Name | Test Case Description | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC_ADMIN_01** | Admin Module | Verify admin login page is accessible and functions | Admin navigates to `/admin` | 1. Enter admin credentials.<br>2. Click 'Log in' | User: admin<br>Pass: admin123 | Admin is authenticated and Dashboard is displayed | Admin authenticated successfully. | Pass |
| **TC_ADMIN_02** | Admin Module | Verify admin can add/edit a product | Admin is logged into dashboard | 1. Go to Products > Add.<br>2. Fill details (Title, Price, Category).<br>3. Click 'Save' | Title: Aviator Glasses | Product is saved and visible on the front-end Shop page | Product added and visible on front-end. | Pass |
| **TC_ADMIN_03** | Admin Module | Verify admin can access custom sales and customer reports | Admin is logged into dashboard | 1. Navigate to 'Reports' section.<br>2. Click 'Sales Report' | N/A | Sales report page loads with relevant data charts and tables | Reports loaded and displayed correctly. | Pass |
| **TC_ADMIN_04** | Admin Module | Verify admin can add, edit, or delete an eyewear category | Admin is logged into dashboard | 1. Go to Categories.<br>2. Click Add/Edit.<br>3. Enter details and click 'Save' | Category: Computer Glasses | Category is saved successfully and visible in the categories list | Category managed successfully. | Pass |
| **TC_ADMIN_05** | Admin Module | Verify admin can create a new discount coupon | Admin is logged into dashboard | 1. Go to Coupons > Add.<br>2. Enter Code and Amount.<br>3. Save | Code: FESTIVE50 | Coupon is saved and can be applied by users in Checkout | Coupon created and functions correctly. | Pass |
