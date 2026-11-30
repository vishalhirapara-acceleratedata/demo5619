# Orders Report

| Source | Connector | Details |
|---|---|---|
| shopify_orders | shopify | shop_url: demo.myshopify.com |
| stripe_payments | stripe | — |
| warehouse_postgres | postgresql | schema: public |

This report consolidates orders data from three configured ingestion sources: Shopify (storefront orders from demo.myshopify.com), Stripe (payment transactions), and a PostgreSQL warehouse (the public schema). Each source is defined in `ingestion/.dlt/config.toml` and loaded via dlt pipelines into the sandbox for downstream modelling and analysis.
