{# Shared column definitions, referenced from the schema files with doc(). #}

{% docs order_id %}
Order identifier from Olist. One order can contain several items and sellers.
{% enddocs %}

{% docs customer_unique_id %}
The person who placed the order. Olist issues a new `customer_id` for every order, so this is the id that links repeat purchases.
{% enddocs %}

{% docs customer_id %}
Per-order customer id issued by Olist. Not stable across orders; use `customer_unique_id` for people.
{% enddocs %}

{% docs product_id %}
Product identifier.
{% enddocs %}

{% docs seller_id %}
Seller identifier.
{% enddocs %}

{% docs order_status %}
Olist order status, for example `delivered`, `shipped`, `canceled` or `unavailable`.
{% enddocs %}

{% docs is_valid %}
True unless the order was `canceled` or `unavailable`. Revenue metrics use valid orders only.
{% enddocs %}

{% docs purchased_at %}
Timestamp when the customer placed the order.
{% enddocs %}

{% docs purchase_month %}
First day of the month in which the order was placed.
{% enddocs %}

{% docs approved_at %}
Timestamp when the payment was approved.
{% enddocs %}

{% docs shipped_at %}
Timestamp when the order was handed to the carrier.
{% enddocs %}

{% docs delivered_at %}
Timestamp when the order was delivered to the customer; null if not delivered.
{% enddocs %}

{% docs estimated_delivery_at %}
Delivery date promised to the customer at purchase.
{% enddocs %}

{% docs items_value %}
Sum of item prices in BRL, excluding freight.
{% enddocs %}

{% docs freight_value %}
Sum of freight charged in BRL.
{% enddocs %}

{% docs review_score %}
Review score from 1 to 5 (the latest review when an order has several); null if not reviewed.
{% enddocs %}

{% docs delivery_days %}
Calendar days from purchase to delivery.
{% enddocs %}

{% docs delay_days %}
Delivery date minus the promised date, in calendar days. Negative means early, 0 means on the promised day.
{% enddocs %}

{% docs is_late %}
True when the order was delivered at least one calendar day after the promised date.
{% enddocs %}

{% docs category %}
Product category in English (Portuguese name when no translation exists, `unknown` when missing).
{% enddocs %}

{% docs state %}
Brazilian state code, for example `SP` or `RJ`.
{% enddocs %}

{% docs revenue %}
Sum of item prices of valid orders in BRL, excluding freight.
{% enddocs %}

{% docs revenue_share %}
Share of total revenue in the analysis window (0-1).
{% enddocs %}

{% docs orders %}
Number of orders.
{% enddocs %}

{% docs avg_order_value %}
Average items value per order in BRL, excluding freight.
{% enddocs %}

{% docs avg_review_score %}
Average review score (1-5) of reviewed orders.
{% enddocs %}

{% docs late_share %}
Share of delivered orders that arrived late (0-1).
{% enddocs %}

{% docs price %}
Item price in BRL.
{% enddocs %}

{% docs freight %}
Freight charged for the item in BRL.
{% enddocs %}

{% docs item_count %}
Number of items (units) in the order.
{% enddocs %}

{% docs distinct_sellers %}
Number of different sellers in the order.
{% enddocs %}

{% docs payment_total %}
Sum of all payments for the order in BRL (items + freight, net of vouchers).
{% enddocs %}

{% docs main_payment_type %}
Payment type of the largest payment, for example `credit_card` or `boleto`.
{% enddocs %}

{% docs max_installments %}
Largest number of instalments used to pay for the order.
{% enddocs %}

{% docs review_has_comment %}
True when the review includes a written comment.
{% enddocs %}

{% docs customer_state %}
State of the customer's delivery address for this order.
{% enddocs %}

{% docs photos_qty %}
Number of photos on the product listing.
{% enddocs %}

{% docs weight_g %}
Product weight in grams.
{% enddocs %}

{% docs volume_cm3 %}
Product volume in cubic centimetres (length x height x width).
{% enddocs %}

{% docs zip_code_prefix %}
First five digits of the postal code.
{% enddocs %}

{% docs city %}
City name.
{% enddocs %}
