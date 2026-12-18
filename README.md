# Omnistore — BigQuery Dataform

A production-style **Dataform Core v3** reference warehouse running on a single Google Cloud project (`sidekick-1024`). It models an omnichannel retail business unifying direct web orders, third-party marketplace feeds, customer records, and a product catalog from Cloud Storage (`gs://sidekick-1024`) into a star schema in BigQuery.

---

## What This Repository Demonstrates

- **Strict 4-layer warehouse architecture:** Separates GCS ingestion (`raw_input`) from schema normalization (`raw`), business cleaning and unification (`staging`), and consumption-ready marts (`core`).
- **Single-project environment isolation:** Uses Dataform **schema suffixes** (`${workspaceName}`, `stg`, and unsuffixed prod) to run Dev, Staging, and Production safely inside `sidekick-1024` with zero code changes.
- **GCS external tables inside the DAG:** Source CSVs in `gs://sidekick-1024/landing/csv` are defined with explicit schemas in SQLX `operations` actions so ingestion is tracked alongside transformations.
- **Multi-source unification & deduplication:** Merges direct web orders and Marketplace A feeds (with distinct column names) into `stg_orders_unified` and `stg_customers_unified`, resolving late-arriving duplicates via `QUALIFY ROW_NUMBER()`.
- **Incremental facts & SCD Type 2 dimensions:** `fact_orders` uses a rolling lookback watermark, `uniqueKey` merging, `order_date` partitioning, and clustering; `dim_product_scd2` tracks historical price, category, and active-status changes.
- **Zero-dependency surrogate keys:** Deterministic `TO_HEX(MD5(...))` hashing implemented once in `includes/helpers.js` without external npm packages.
- **Automated quality gates:** Combines inline table assertions, standalone cross-table reconciliation assertions, and JavaScript unit tests (`dataform test`).
- **Keyless CI/CD via Workload Identity Federation:** GitHub Actions validates formatting, compiles the DAG, runs BigQuery unit tests on every Pull Request, and deploys Staging automatically on merge to `main` without storing JSON service account keys.

---

## Data Model

### Layers

| Layer                     | Base Dataset           | Materialization                | Purpose                                                              |
| :------------------------ | :--------------------- | :----------------------------- | :------------------------------------------------------------------- |
| **Sources (`raw_input`)** | `omnistore_raw_input`  | External tables (`operations`) | Explicit-schema BigQuery external tables over GCS CSV files          |
| **Raw (`raw`)**           | `omnistore_raw`        | Views + static seed table      | Column trimming, casing, renaming, and `seed_regions` lookup         |
| **Staging (`staging`)**   | `omnistore_staging`    | Tables                         | Multi-source unions, deduplication, attribute hashes, surrogate keys |
| **Core (`core`)**         | `omnistore_core`       | Tables, SCD2, Incremental      | Star schema dimensions, partitioned fact table, and daily BI mart    |
| **Assertions**            | `omnistore_assertions` | Assertions                     | Foreign-key integrity and revenue reconciliation checks              |

### Core Tables

- **Dimensions:** `dim_date`, `dim_channel`, `dim_customer`, `dim_product_scd2`
- **Facts:**
  - `fact_orders` — Incremental, partitioned by `order_date`, clustered by `channel_sk` and `customer_sk`
  - `fact_daily_revenue` — Partitioned daily revenue mart aggregated by date, channel, and currency

---

## Single-Project Environment Strategy (`sidekick-1024`)

All environments share the same codebase and read from `gs://sidekick-1024/landing/csv`, isolating outputs by BigQuery schema suffix:

| Environment    | Trigger / Object                                                 | Git Branch         | Schema Suffix      | Resulting Core Dataset       |
| :------------- | :--------------------------------------------------------------- | :----------------- | :----------------- | :--------------------------- |
| **Local Dev**  | `dataform run --schema-suffix=local_dev`                         | Any feature branch | `local_dev`        | `omnistore_core_local_dev`   |
| **Cloud Dev**  | Dataform Development Workspace                                   | `feat/*`           | `${workspaceName}` | `omnistore_core_<workspace>` |
| **Staging**    | GitHub Actions (`deploy-staging.yml`) / Release Config `staging` | `main`             | `stg`              | `omnistore_core_stg`         |
| **Production** | Dataform Release Config `production`                             | `prod`             | _(none)_           | `omnistore_core`             |

---

## Project Structure

```text
omnistore-dataform/
├── .github/
│   └── workflows/
│       ├── ci.yml                            # PR checks: format, compile, dataform test (WIF)
│       └── deploy-staging.yml                # Auto-deploy staging (*_stg) on merge to main (WIF)
├── definitions/
│   ├── sources/                              # Layer 1 (omnistore_raw_input): GCS external tables
│   │   ├── ext_web_orders.sqlx
│   │   ├── ext_marketplace_a_orders.sqlx
│   │   ├── ext_customers.sqlx
│   │   └── ext_products.sqlx
│   ├── seeds/                                # Static reference lookups versioned in Git
│   │   └── seed_regions.sqlx
│   ├── raw/                                  # Layer 2 (omnistore_raw): Normalizing views
│   │   ├── raw_web_orders.sqlx
│   │   ├── raw_marketplace_a_orders.sqlx
│   │   ├── raw_customers.sqlx
│   │   └── raw_products.sqlx
│   ├── staging/                              # Layer 3 (omnistore_staging): Unified, deduped tables
│   │   ├── stg_customers_unified.sqlx
│   │   ├── stg_products.sqlx
│   │   └── stg_orders_unified.sqlx
│   ├── core/                                 # Layer 4 (omnistore_core): Star schema
│   │   ├── dim/
│   │   │   ├── dim_date.sqlx
│   │   │   ├── dim_channel.sqlx
│   │   │   ├── dim_customer.sqlx
│   │   │   └── dim_product_scd2.sqlx
│   │   └── fact/
│   │       ├── fact_orders.sqlx
│   │       └── fact_daily_revenue.sqlx
│   ├── assertions/                           # Cross-table data quality assertions
│   │   ├── assert_fact_orders_fk_valid.sqlx
│   │   └── assert_revenue_reconciliation.sqlx
│   └── tests/                                # JavaScript unit tests with inline mock data
│       └── test_stg_orders_unified.js
├── generator/                                # Zero-dependency dummy data generator
│   ├── generate_data.py
│   └── output/                               # Gitignored local generated CSV/NDJSON files
├── includes/                                 # Shared JavaScript utilities
│   ├── constants.js
│   └── helpers.js
├── .gitignore
├── workflow_settings.yaml                    # Dataform Core v3 config (sidekick-1024, US)
└── README.md
```

---

## Prerequisites

- **Google Cloud SDK (`gcloud` & `bq`)** authenticated to project `sidekick-1024`
- **Node.js 20+** and **Dataform CLI** (`npm install -g @dataform/cli`)
- **Python 3.10+** (standard library only; no third-party packages required for the generator)
- Enabled GCP APIs on `sidekick-1024`: `bigquery`, `dataform`, `storage`, `secretmanager`, `iam`, `iamcredentials`, `sts`

---

## Getting Started

### 1. Authenticate Locally (macOS / Linux)

```bash
gcloud auth login
gcloud config set project sidekick-1024
gcloud auth application-default login
gcloud auth application-default set-quota-project sidekick-1024
```

### 2. Create `.df-credentials.json` (Gitignored)

Create `.df-credentials.json` in the repository root using Application Default Credentials (ADC). Keep `location` identical to `defaultLocation` in `workflow_settings.yaml` and your GCS bucket region:

```bash
cat <<'EOF' > .df-credentials.json
{
  "projectId": "sidekick-1024",
  "location": "US"
}
EOF
```

### 3. Generate Dummy Data and Upload to GCS

Create the landing bucket once (if not already present), generate deterministic CSV files, and upload them to `gs://sidekick-1024/landing/csv/`:

```bash
gcloud storage buckets create gs://sidekick-1024 \
  --project=sidekick-1024 \
  --location=US

python3 generator/generate_data.py --format csv --orders 5000
gcloud storage cp generator/output/*.csv gs://sidekick-1024/landing/csv/
```

#### Generator Options

| Flag          | Default            | Description                                                                     |
| :------------ | :----------------- | :------------------------------------------------------------------------------ |
| `--format`    | `csv`              | Output format: `csv` or `jsonl` (BigQuery newline-delimited JSON)               |
| `--customers` | `500`              | Number of direct customer records generated                                     |
| `--products`  | `100`              | Number of product SKUs generated                                                |
| `--orders`    | `5000`             | Total orders split ~60% web (~2% late-arriving duplicates) / ~40% Marketplace A |
| `--seed`      | `42`               | Random seed for reproducible output                                             |
| `--out-dir`   | `generator/output` | Local output directory (gitignored)                                             |

### 4. Grant Required IAM Permissions

For **BigQuery Dataform Cloud runs**, grant permissions to the Dataform service agent (`service-<PROJECT_NUMBER>@gcp-sa-dataform.iam.gserviceaccount.com`):

- `roles/bigquery.dataEditor` (project-level)
- `roles/bigquery.jobUser` (project-level)
- `roles/storage.objectViewer` (on `gs://sidekick-1024`)

For **GitHub Actions CI/CD** (`dataform-ci@sidekick-1024.iam.gserviceaccount.com`), grant:

- `roles/bigquery.jobUser` (required for `dataform test`)
- `roles/bigquery.dataEditor` + `roles/storage.objectViewer` on `gs://sidekick-1024` (required if deploying staging via `@dataform/cli`)
- `roles/dataform.editor` (required if triggering Release Configs via the Dataform REST API)

---

## Local Development & CLI Commands

```bash
# Format SQLX and JS files
dataform format
dataform format --check

# Validate SQLX syntax, JS includes, and ref() graph offline (no BigQuery connection)
dataform compile

# Run unit tests against BigQuery using inline mock data (touches no tables)
dataform test

# First-time full build into isolated *_local_dev datasets
dataform run \
  --schema-suffix=local_dev \
  --tags=schedule_daily \
  --include-deps \
  --full-refresh

# Run standalone cross-table assertions against local_dev
dataform run \
  --schema-suffix=local_dev \
  --tags=assertions

# Dry-run SQL validation against existing local_dev datasets
dataform run --schema-suffix=local_dev --dry-run
```

> **Note on unit tests:** JS unit tests (such as `test_stg_orders_unified.js`) must match the exact `ref(schema, table)` signature used in the target model (e.g. `.input({ schema: helpers.datasets.raw, name: "..." }, ...)`), and models should include a deterministic `ORDER BY` because `dataform test` compares rows by position.

---

## CI/CD with GitHub Actions (Workload Identity Federation)

All workflows authenticate to `sidekick-1024` via short-lived OIDC tokens using **GCP Workload Identity Federation** (pool: `github-actions-pool`, provider: `github-oidc`).

Configure these repository variables under **GitHub → Settings → Secrets and variables → Actions → Variables**:

| Variable                         | Value                                                                                                        |
| :------------------------------- | :----------------------------------------------------------------------------------------------------------- |
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | `projects/<PROJECT_NUMBER>/locations/global/workloadIdentityPools/github-actions-pool/providers/github-oidc` |
| `GCP_SERVICE_ACCOUNT`            | `dataform-ci@sidekick-1024.iam.gserviceaccount.com`                                                          |

### Workflows

1. **`.github/workflows/ci.yml` (`Dataform CI`)**
   - **Trigger:** Pull Requests targeting `main` or `prod`
   - **Checks:** `dataform format --check`, `dataform compile`, and live `dataform test` on BigQuery
2. **`.github/workflows/deploy-staging.yml` (`Deploy Staging`)**
   - **Trigger:** Push/merge to `main` (or manual `workflow_dispatch` with optional `full_refresh`)
   - **Action:** Runs the `schedule_daily` DAG into the `*_stg` datasets on `sidekick-1024`

---

## Scheduling in BigQuery Dataform Console

When configuring scheduled runs inside **BigQuery → Dataform → `omnistore-dataform` → Releases & Scheduling**:

- **Workspace Compilation Overrides:** Default project `sidekick-1024`, schema suffix `${workspaceName}`.
- **Release Configurations:**
  - `staging`: Git commitish `main`, schema suffix `stg`
  - `production`: Git commitish `prod`, schema suffix _(empty)_
- **Workflow Configurations:**
  - **Daily build:** Tag `schedule_daily`, **Include dependencies** = `true`, **Full refresh** = `false`
  - **Post-build validation:** Tag `assertions`, **Include dependencies** = `false`, **Full refresh** = `false`

> **SCD Type 2 note:** `dim_product_scd2` is implemented as an `operations` action, so running with `--full-refresh` does not drop or reset its historical versions. Drop the table explicitly if you need a clean SCD2 rebuild.
