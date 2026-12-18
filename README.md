# omnistore-dataform

Single-project BigQuery Dataform v3 reference warehouse on GCP project `sidekick-1024` reading CSV landing files from `gs://sidekick-1024/landing/csv`.

## Quickstart

1. Generate and upload sample data:
   ```bash
   python3 generator/generate_data.py --format csv --orders 5000
   gcloud storage cp generator/output/*.csv gs://sidekick-1024/landing/csv/
   ```
