const helpers = require("../../includes/helpers");

test("test_stg_orders_unified")
  .dataset({
    schema: helpers.datasets.staging,
    name: "stg_orders_unified",
  })
  .input({
      schema: helpers.datasets.raw,
      name: "raw_web_orders"
    },
    `
      SELECT
        "WEB-000001" AS order_id,
        1 AS line_number,
        "CUST-00001" AS customer_id,
        "SKU-0001" AS sku,
        2 AS quantity,
        NUMERIC '25.00' AS unit_price,
        "USD" AS currency_code,
        TIMESTAMP("2026-12-01 10:00:00 UTC") AS order_timestamp,
        TIMESTAMP("2026-12-01 10:15:00 UTC") AS loaded_at
      UNION ALL
      -- Late-arriving duplicate with updated quantity (should win deduplication)
      SELECT
        "WEB-000001" AS order_id,
        1 AS line_number,
        "CUST-00001" AS customer_id,
        "SKU-0001" AS sku,
        3 AS quantity,
        NUMERIC '25.00' AS unit_price,
        "USD" AS currency_code,
        TIMESTAMP("2026-12-01 10:00:00 UTC") AS order_timestamp,
        TIMESTAMP("2026-12-01 16:15:00 UTC") AS loaded_at
    `
  )
  .input({
      schema: helpers.datasets.raw,
      name: "raw_marketplace_a_orders"
    },
    `
      SELECT
        "MPA-000002" AS order_id,
        "buyer@example.com" AS buyer_email,
        "SKU-0002" AS sku,
        1 AS quantity,
        NUMERIC '40.00' AS gross_amount,
        "EUR" AS currency_code,
        TIMESTAMP("2026-12-02 12:00:00 UTC") AS order_timestamp,
        TIMESTAMP("2026-12-02 12:30:00 UTC") AS loaded_at
    `
  )
  .input({
      schema: helpers.datasets.raw,
      name: "raw_customers"
    },
    `
      SELECT
        "CUST-00001" AS customer_id,
        "Aarav Sharma" AS full_name,
        "aarav.sharma.1@example.com" AS email,
        "US" AS country_code,
        TIMESTAMP("2026-01-01 00:00:00 UTC") AS created_at
    `
  )
  .expect(`
    SELECT
      TO_HEX(MD5("WEB|WEB-000001|1")) AS order_line_sk,
      "WEB" AS source_system,
      "DIRECT_WEB" AS channel_code,
      "WEB-000001" AS order_id,
      1 AS line_number,
      "aarav.sharma.1@example.com" AS customer_natural_key,
      "SKU-0001" AS sku,
      3 AS quantity,
      NUMERIC '75.00' AS net_amount,
      "USD" AS currency_code,
      TIMESTAMP("2026-12-01 10:00:00 UTC") AS order_timestamp,
      DATE("2026-12-01") AS order_date,
      TIMESTAMP("2026-12-01 16:15:00 UTC") AS loaded_at
    UNION ALL
    SELECT
      TO_HEX(MD5("MARKETPLACE_A|MPA-000002|1")) AS order_line_sk,
      "MARKETPLACE_A" AS source_system,
      "MARKETPLACE_A" AS channel_code,
      "MPA-000002" AS order_id,
      1 AS line_number,
      "buyer@example.com" AS customer_natural_key,
      "SKU-0002" AS sku,
      1 AS quantity,
      NUMERIC '40.00' AS net_amount,
      "EUR" AS currency_code,
      TIMESTAMP("2026-12-02 12:00:00 UTC") AS order_timestamp,
      DATE("2026-12-02") AS order_date,
      TIMESTAMP("2026-12-02 12:30:00 UTC") AS loaded_at
    ORDER BY order_line_sk
  `);
