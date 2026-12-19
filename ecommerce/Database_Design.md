# Database Design Document: LensCraft Digital Eyewear Marketplace

This document outlines the complete relational database structure for the Django-based E-commerce web application, "LensCraft Digital Eyewear Marketplace". The design is normalized up to the Third Normal Form (3NF) and is compatible with PostgreSQL.

## 1. Entity (Table) List

1.  **`users`**: Stores user authentication and profile details (both customers and admins).
2.  **`addresses`**: Stores multiple shipping/billing addresses for users.
3.  **`categories`**: Stores product categories (e.g., Sunglasses, Eyeglasses).
4.  **`products`**: Stores details of the eyewear products.
5.  **`product_images`**: Stores multiple images for each product.
6.  **`carts`**: Stores the active shopping cart for a user.
7.  **`cart_items`**: Stores the individual products added to a specific cart.
8.  **`coupons`**: Stores discount codes and their conditions.
9.  **`orders`**: Stores final order details, including totals and statuses.
10. **`order_items`**: Stores the snapshot of products purchased within an order.
11. **`payments`**: Stores Razorpay payment gateway transaction details.
12. **`refund_requests`**: Stores user requests for order refunds.
13. **`newsletter_subscribers`**: Stores emails of users subscribed to the newsletter.

---

## 2. Table Structures & Columns

### 2.1 User Authentication Module

**Table: `users`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier for the user |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | User's email (used for login) |
| `password_hash` | VARCHAR(255) | NOT NULL | Hashed password |
| `first_name` | VARCHAR(100) | NOT NULL | User's first name |
| `last_name` | VARCHAR(100) | NOT NULL | User's last name |
| `phone_number` | VARCHAR(20) | NULL | User's contact number |
| `role` | ENUM | NOT NULL, DEFAULT 'customer' | 'admin', 'customer' |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account status |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Record creation time |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Record last update time |

### 2.2 Checkout & Address Management

**Table: `addresses`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `user_id` | UUID/INT | **Foreign Key** (`users.id`) | Owner of the address |
| `address_line_1` | VARCHAR(255) | NOT NULL | Primary street address |
| `address_line_2` | VARCHAR(255) | NULL | Apartment, suite, etc. |
| `city` | VARCHAR(100) | NOT NULL | City name |
| `state` | VARCHAR(100) | NOT NULL | State/Province |
| `postal_code` | VARCHAR(20) | NOT NULL | ZIP/Postal code |
| `country` | VARCHAR(100) | NOT NULL | Country |
| `is_default` | BOOLEAN | DEFAULT FALSE | Is primary address? |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

### 2.3 Product Management

**Table: `categories`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `name` | VARCHAR(100) | NOT NULL | Category name |
| `slug` | VARCHAR(100) | UNIQUE, NOT NULL | URL-friendly name |
| `description` | TEXT | NULL | Category description |
| `is_active` | BOOLEAN | DEFAULT TRUE | - |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

**Table: `products`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `category_id` | UUID/INT | **Foreign Key** (`categories.id`) | Product category |
| `name` | VARCHAR(255) | NOT NULL | Product name |
| `slug` | VARCHAR(255) | UNIQUE, NOT NULL | URL-friendly name |
| `description` | TEXT | NULL | Detailed description |
| `price` | DECIMAL(10,2)| NOT NULL | Base price of product |
| `stock_quantity`| INT | NOT NULL, DEFAULT 0 | Available inventory |
| `is_active` | BOOLEAN | DEFAULT TRUE | Is available in store? |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

**Table: `product_images`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `product_id` | UUID/INT | **Foreign Key** (`products.id`) | Associated product |
| `image_url` | VARCHAR(255) | NOT NULL | Path/URL to image |
| `is_primary` | BOOLEAN | DEFAULT FALSE | Main thumbnail image |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |

### 2.4 Cart System

**Table: `carts`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `user_id` | UUID/INT | **Foreign Key** (`users.id`), UNIQUE | Associated user (1:1 relation) |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

**Table: `cart_items`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `cart_id` | UUID/INT | **Foreign Key** (`carts.id`) | Associated cart |
| `product_id` | UUID/INT | **Foreign Key** (`products.id`) | Product added to cart |
| `quantity` | INT | NOT NULL, DEFAULT 1 | Quantity selected |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

### 2.5 Coupon System

**Table: `coupons`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `code` | VARCHAR(50) | UNIQUE, NOT NULL | Promo code |
| `discount_type` | ENUM | NOT NULL | 'percentage', 'fixed_amount' |
| `discount_value`| DECIMAL(10,2)| NOT NULL | Value of discount |
| `min_purchase` | DECIMAL(10,2)| NULL | Minimum cart total required |
| `valid_from` | TIMESTAMP | NOT NULL | Start date |
| `valid_to` | TIMESTAMP | NOT NULL | Expiry date |
| `is_active` | BOOLEAN | DEFAULT TRUE | - |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |

### 2.6 Order Management

**Table: `orders`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `user_id` | UUID/INT | **Foreign Key** (`users.id`) | Buyer |
| `address_id` | UUID/INT | **Foreign Key** (`addresses.id`) | Shipping destination |
| `coupon_id` | UUID/INT | **Foreign Key** (`coupons.id`), NULL | Coupon applied (if any) |
| `subtotal` | DECIMAL(10,2)| NOT NULL | Total before discount |
| `discount_amount`| DECIMAL(10,2)| DEFAULT 0.00 | Discount from coupon |
| `total_amount` | DECIMAL(10,2)| NOT NULL | Final payable amount |
| `order_status` | ENUM | DEFAULT 'pending' | 'pending', 'processing', 'shipped', 'delivered', 'cancelled' |
| `payment_status`| ENUM | DEFAULT 'pending' | 'pending', 'paid', 'failed', 'refunded' |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Order placement time |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

**Table: `order_items`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `order_id` | UUID/INT | **Foreign Key** (`orders.id`) | Associated order |
| `product_id` | UUID/INT | **Foreign Key** (`products.id`) | Product bought |
| `quantity` | INT | NOT NULL | Quantity bought |
| `price_at_time` | DECIMAL(10,2)| NOT NULL | Locked price at checkout |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |

### 2.7 Payment Integration (Razorpay)

**Table: `payments`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `order_id` | UUID/INT | **Foreign Key** (`orders.id`) | Associated order |
| `razorpay_order_id`| VARCHAR(255)| NOT NULL | ID returned by Razorpay API |
| `razorpay_payment_id`| VARCHAR(255)| NULL | ID returned upon success |
| `razorpay_signature`| VARCHAR(255)| NULL | Signature for verification |
| `amount` | DECIMAL(10,2)| NOT NULL | Amount processed |
| `status` | ENUM | DEFAULT 'created' | 'created', 'captured', 'failed' |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

### 2.8 User Dashboard & Others

**Table: `refund_requests`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `order_id` | UUID/INT | **Foreign Key** (`orders.id`) | Order to refund |
| `user_id` | UUID/INT | **Foreign Key** (`users.id`) | Requesting user |
| `reason` | TEXT | NOT NULL | User's provided reason |
| `status` | ENUM | DEFAULT 'pending' | 'pending', 'approved', 'rejected', 'refunded' |
| `admin_remarks` | TEXT | NULL | Feedback from admin |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | - |

**Table: `newsletter_subscribers`**
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID/INT | **Primary Key** | Unique identifier |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL | Subscriber email |
| `is_active` | BOOLEAN | DEFAULT TRUE | Subscription status |
| `created_at` | TIMESTAMP | DEFAULT NOW() | - |

---

## 3. Relationship Explanations

### One-to-One (1:1) Relationships
*   **User ↔ Cart**: A user can have only one active cart, and a cart belongs exclusively to one user. (Implemented by making `user_id` in `carts` UNIQUE).

### One-to-Many (1:N) Relationships
*   **User ↔ Addresses**: One user can have multiple shipping addresses.
*   **User ↔ Orders**: One user can place multiple orders over time.
*   **Category ↔ Products**: A category contains multiple products, but a product belongs to one primary category.
*   **Product ↔ Product Images**: A product can have multiple showcase images.
*   **Cart ↔ Cart Items**: A single cart contains multiple individual items.
*   **Order ↔ Order Items**: A single order is composed of multiple individual items.
*   **Coupon ↔ Orders**: A single coupon code can be applied to many different orders by different users.
*   **Order ↔ Payments**: Although typically 1:1 for a successful order, it's 1:N because a user might attempt payment multiple times for a single order before it is successfully captured.

### Many-to-Many (M:N) Relationships (Resolved via Junction Tables)
*   **Cart ↔ Product**: A cart can hold many products, and a product can be in many different users' carts. *Resolved by the `cart_items` table.*
*   **Order ↔ Product**: An order can contain multiple products, and a specific product can be sold in many different orders. *Resolved by the `order_items` table.*

---

## 4. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o{ ADDRESSES : "has"
    USERS ||--|| CARTS : "owns"
    USERS ||--o{ ORDERS : "places"
    USERS ||--o{ REFUND_REQUESTS : "submits"
    
    CATEGORIES ||--o{ PRODUCTS : "contains"
    
    PRODUCTS ||--o{ PRODUCT_IMAGES : "has"
    PRODUCTS ||--o{ CART_ITEMS : "added_to"
    PRODUCTS ||--o{ ORDER_ITEMS : "part_of"
    
    CARTS ||--o{ CART_ITEMS : "contains"
    
    COUPONS ||--o{ ORDERS : "applied_to"
    
    ADDRESSES ||--o{ ORDERS : "shipped_to"
    
    ORDERS ||--o{ ORDER_ITEMS : "includes"
    ORDERS ||--o{ PAYMENTS : "has_transaction"
    ORDERS ||--o| REFUND_REQUESTS : "has"
    
    NEWSLETTER_SUBSCRIBERS
```
