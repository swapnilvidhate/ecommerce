# Data Dictionary: LensCraft Digital Eyewear Marketplace

This data dictionary outlines the database tables, fields, data types, and constraints for the LensCraft Digital Eyewear Marketplace.

## 1. Users Table (`users`)
Stores customer and administrator profiles.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique user ID. |
| `email` | VARCHAR | UNIQUE, NOT NULL | User email for login. |
| `password_hash` | VARCHAR | NOT NULL | Encrypted password. |
| `first_name` | VARCHAR | NOT NULL | First name. |
| `last_name` | VARCHAR | NOT NULL | Last name. |
| `phone_number` | VARCHAR | NULL | Optional contact number. |
| `role` | ENUM | NOT NULL, DEFAULT 'customer' | User role ('admin' or 'customer'). |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account active status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Account creation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 2. Addresses Table (`addresses`)
Stores user shipping and billing addresses.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique address ID. |
| `user_id` | UUID/INT | Foreign Key | Owner user ID. |
| `address_line_1` | VARCHAR | NOT NULL | Primary street address. |
| `address_line_2` | VARCHAR | NULL | Optional apartment or suite number. |
| `city` | VARCHAR | NOT NULL | City name. |
| `state` | VARCHAR | NOT NULL | State or province. |
| `postal_code` | VARCHAR | NOT NULL | Postal or zip code. |
| `country` | VARCHAR | NOT NULL | Country name. |
| `is_default` | BOOLEAN | DEFAULT FALSE | Is primary address. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Creation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 3. Categories Table (`categories`)
Stores eyewear product categories (e.g., Sunglasses, Eyeglasses).

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique category ID. |
| `name` | VARCHAR | NOT NULL | Category display name. |
| `slug` | VARCHAR | UNIQUE, NOT NULL | URL-friendly category name. |
| `description` | TEXT | NULL | Optional category details. |
| `is_active` | BOOLEAN | DEFAULT TRUE | Category visibility status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Creation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 4. Products Table (`products`)
Stores details of individual eyewear products.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique product ID. |
| `category_id` | UUID/INT | Foreign Key | Associated category ID. |
| `name` | VARCHAR | NOT NULL | Product name. |
| `slug` | VARCHAR | UNIQUE, NOT NULL | URL-friendly product name. |
| `description` | TEXT | NULL | Optional product details. |
| `price` | DECIMAL | NOT NULL | Selling price. |
| `stock_quantity` | INT | NOT NULL, DEFAULT 0 | Available inventory count. |
| `is_active` | BOOLEAN | DEFAULT TRUE | Product availability status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Creation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 5. Product Images Table (`product_images`)
Stores multiple images for products.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique image ID. |
| `product_id` | UUID/INT | Foreign Key | Associated product ID. |
| `image_url` | VARCHAR | NOT NULL | Image file path or URL. |
| `is_primary` | BOOLEAN | DEFAULT FALSE | Is main thumbnail image. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Upload timestamp. |

## 6. Carts Table (`carts`)
Stores active user shopping carts.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique cart ID. |
| `user_id` | UUID/INT | Foreign Key, UNIQUE | Associated user ID. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Cart creation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 7. Cart Items Table (`cart_items`)
Stores individual products added to a cart.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique cart item ID. |
| `cart_id` | UUID/INT | Foreign Key | Associated cart ID. |
| `product_id` | UUID/INT | Foreign Key | Associated product ID. |
| `quantity` | INT | NOT NULL, DEFAULT 1 | Quantity selected. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Item addition timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 8. Coupons Table (`coupons`)
Stores promotional discount codes.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique coupon ID. |
| `code` | VARCHAR | UNIQUE, NOT NULL | Promotional code string. |
| `discount_type` | ENUM | NOT NULL | 'percentage' or 'fixed_amount'. |
| `discount_value`| DECIMAL | NOT NULL | Discount deduction amount. |
| `min_purchase` | DECIMAL | NULL | Minimum order amount required. |
| `valid_from` | TIMESTAMP | NOT NULL | Validity start timestamp. |
| `valid_to` | TIMESTAMP | NOT NULL | Expiration timestamp. |
| `is_active` | BOOLEAN | DEFAULT TRUE | Coupon usability status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Creation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 9. Orders Table (`orders`)
Stores final purchase details.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique order ID. |
| `user_id` | UUID/INT | Foreign Key | Buyer user ID. |
| `address_id` | UUID/INT | Foreign Key | Shipping address ID. |
| `coupon_id` | UUID/INT | Foreign Key, NULL | Applied coupon ID (optional). |
| `subtotal` | DECIMAL | NOT NULL | Total before discounts. |
| `discount_amount`| DECIMAL | DEFAULT 0.00 | Total discount applied. |
| `total_amount` | DECIMAL | NOT NULL | Final payable amount. |
| `order_status` | ENUM | DEFAULT 'pending' | Current fulfillment status. |
| `payment_status`| ENUM | DEFAULT 'pending' | Current payment status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Order placement timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 10. Order Items Table (`order_items`)
Stores a snapshot of products within an order.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique order item ID. |
| `order_id` | UUID/INT | Foreign Key | Associated order ID. |
| `product_id` | UUID/INT | Foreign Key | Associated product ID. |
| `quantity` | INT | NOT NULL | Quantity purchased. |
| `price_at_time` | DECIMAL | NOT NULL | Product price at time of purchase. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Item record creation timestamp. |

## 11. Payments Table (`payments`)
Stores transaction details from Razorpay.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique payment ID. |
| `order_id` | UUID/INT | Foreign Key | Associated order ID. |
| `razorpay_order_id`| VARCHAR| NOT NULL | Razorpay system order ID. |
| `razorpay_payment_id`| VARCHAR| NULL | Successful transaction ID. |
| `razorpay_signature`| VARCHAR| NULL | Payment verification signature. |
| `amount` | DECIMAL | NOT NULL | Processed payment amount. |
| `status` | ENUM | DEFAULT 'created' | Transaction status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Payment initiation timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Payment completion timestamp. |

## 12. Refund Requests Table (`refund_requests`)
Stores customer order refund requests.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique refund request ID. |
| `order_id` | UUID/INT | Foreign Key | Disputed order ID. |
| `user_id` | UUID/INT | Foreign Key | Requesting user ID. |
| `reason` | TEXT | NOT NULL | Customer explanation for refund. |
| `status` | ENUM | DEFAULT 'pending' | Request approval status. |
| `admin_remarks` | TEXT | NULL | Optional admin notes. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Request submission timestamp. |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp. |

## 13. Newsletter Subscribers Table (`newsletter_subscribers`)
Stores opt-in email addresses for marketing.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | Primary Key | Unique subscriber ID. |
| `email` | VARCHAR | UNIQUE, NOT NULL | Subscriber email address. |
| `is_active` | BOOLEAN | DEFAULT TRUE | Subscription status. |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Subscription timestamp. |
