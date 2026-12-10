# 01 Business Requirements and KPI Dictionary

## Objective
Give Olist's leadership and functional teams one trusted report on growth, customers, delivery, sellers and satisfaction
for Jan 2017 - Aug 2018.

## Stakeholders and questions
| Stakeholder | Questions | Page |
|---|---|---|
| Leadership | Are we growing (MoM, YoY)? Where does GMV come from? Are customers satisfied? | Executive Overview |
| Commercial | Top categories and states? Seasonality? Payment method and installment behaviour? | Sales Performance |
| Marketing / CRM | Best customers? Repeat rate? Cohort retention? Which RFM segments to target? | Customers & RFM |
| Operations | On-time %? Where and why are deliveries late? Effect of delays on reviews? | Delivery & Logistics |
| Seller success | GMV concentration? Which sellers are late or poorly reviewed? | Seller Performance |
| Customer experience | Score distribution? Categories with complaints? | Reviews & Satisfaction |

## KPI dictionary (shared with the Big Data project)
| KPI | Definition | Grain / source | DAX measure |
|---|---|---|---|
| GMV | Sum of price + freight_value, delivered orders | order_items | [GMV] |
| Product Revenue | Sum of price, delivered | order_items | [Product Revenue] |
| Delivered Orders | Orders with status delivered and a delivery date | orders | [Delivered Orders] |
| Total Orders | All orders, any status | orders | [Total Orders] |
| AOV | GMV / delivered orders (item-based count) | order_items | [AOV] |
| Items per Order | Items sold / delivered orders | order_items | [Items per Order] |
| Cancellation Rate | Canceled + unavailable / all orders | orders | [Cancellation Rate] |
| Customers | Distinct customer_unique_id with an order | orders | [Customers] |
| New Customers | Customers whose first order is in the period | dim_customer | [New Customers] |
| Repeat Customer Rate | Customers with 2+ orders in the period / customers | orders | [Repeat Customer Rate] |
| On-Time Delivery % | Delivered on or before estimated date / delivered with valid dates | orders | [On-Time Delivery %] |
| Avg Delivery Days | Purchase to customer delivery, days | orders | [Avg Delivery Days] |
| Days vs Estimate | Delivered date - estimated date (negative = early) | orders | [Avg Days vs Estimate] |
| Avg Review Score | Mean score 1-5, latest review per order | reviews | [Avg Review Score] |
| NPS Proxy | % 5-star - % 1-3 star, x100 (proxy, not a survey NPS) | reviews | [NPS Proxy] |
| Top 20% Seller Share | GMV of top 20% sellers / total GMV | order_items | [Top 20% Sellers GMV Share] |

## Out of scope
Review text analysis (NLP) and predictive models: handled in the Big Data project.

## Assumptions
- Currency is BRL; values are not inflation-adjusted.
- Analysis window Jan 2017 - Aug 2018 because other months have very few orders.
