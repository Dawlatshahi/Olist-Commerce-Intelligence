# Olist Commerce Intelligence · Power BI

> End-to-end Power BI analytics for a Brazilian e-commerce marketplace: 99k orders, 3k sellers, 2016-2018.
> Star-schema model, 90 documented DAX measures, 6 stakeholder pages, RLS, PBIP source control.

![Executive Overview](Screenshots/01_Executive_Overview.png)

## Business problem
Olist connects small Brazilian sellers to large marketplaces. Leadership, commercial, CRM, operations
and seller-success teams each need answers from the same data: [1-2 sentences in your words].

## Key insights
<!-- Replace with your own numbers once the report is built -->
1. [Growth] GMV grew [x]% from 2017 to 2018 (Jan-Aug), driven by [categories].
2. [Delivery] [x]% of orders arrive late; late orders score [x] stars lower on average.
3. [Customers] Only [x]% of customers ever buy twice: retention, not acquisition, is the biggest lever.
4. [Sellers] The top 20% of sellers generate [x]% of GMV.
5. [Geography] [Region] customers wait [x] days longer than São Paulo customers.

## Report pages
| Page | Audience | Answers |
|---|---|---|
| Executive Overview | Leadership | Are we growing, are customers happy? |
| Sales Performance | Commercial | Which categories, states, payment methods drive revenue? |
| Customers & RFM | Marketing / CRM | Who are the best customers, do they come back? |
| Delivery & Logistics | Operations | Do we keep delivery promises, where are delays? |
| Seller Performance | Seller success | Which sellers drive GMV, which hurt experience? |
| Reviews & Satisfaction | CX | What drives bad reviews? |

Plus a seller drillthrough page, 3 report-page tooltips, bookmarks and synced slicers.

## Data model
![Model](Screenshots/Data_Model.png)

Star schema: `fact_orders`, `fact_order_items`, `fact_payments`, `fact_reviews` + `dim_date`, `dim_customer`,
`dim_seller`, `dim_product`, `dim_payment_type`, `dim_order_status`. All relationships one-to-many, single direction.
Details: [Documentation/03_Data_Model.md](Documentation/03_Data_Model.md).

## Data quality
Highlights from [Data_Quality/DQ_Report.md](Data_Quality/DQ_Report.md): [geolocation reduced from ~1M rows to ~19k zip
prefixes; customer_unique_id used as the true customer key; one review per order; analysis window Jan 2017 - Aug 2018].

## Tools and techniques
Power BI Desktop (PBIP/TMDL/PBIR) · Power Query (M) · DAX (time intelligence, RFM, cohorts, Pareto, USERELATIONSHIP)
· Row-level security · Performance Analyzer · Python (pandas) for data cleaning and profiling · Git + VS Code.

## Repository structure
```
Data/            Raw (git-ignored CSVs), Processed, Reference
Data_Quality/    dq_checks.py, dq_checks.sql, DQ_Report.md
Pipeline/        olist_pipeline.py + .ipynb: Python cleaning, raw CSVs -> typed Parquet for Power BI
DAX/             Measures.dax, dim_date.dax, RLS.dax
PowerBI/         Olist_Commerce_Intelligence.pbip + .SemanticModel/ + .Report/, PowerQuery/*.pq, Theme/
Documentation/   requirements, data dictionary, model, design spec, insights
Screenshots/     page images and demo GIF
```

## How to run
1. Download the dataset from [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `Data/Raw/`.
2. Run the cleaning pipeline: open `Pipeline/olist_pipeline.ipynb` and Run All, or `python Pipeline/olist_pipeline.py`.
   It writes typed tables to `Data/Processed/parquet/` (see [Pipeline/README.md](Pipeline/README.md)).
3. Open the Power BI file and press Refresh. It loads the Parquet files; all cleaning happens in Python.

## Related project
Big Data pipeline on the same dataset: [link]. Shared KPI definitions and data quality rules; numbers reconcile.

## Next steps
[e.g. delivery-delay prediction from the Big Data project, review sentiment, incremental refresh]

## Author
Farzana Asadi · [LinkedIn] · [Portfolio]

Data: Olist, CC BY-NC-SA 4.0.
