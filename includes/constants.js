const CALENDAR_START = "2025-01-01";
const CALENDAR_END = "2027-12-31";
const LOOKBACK_DAYS = dataform.projectConfig.vars.lookback_days || "3";
const GCS_LANDING_PATH = dataform.projectConfig.vars.gcs_landing_path;

module.exports = {
  CALENDAR_START,
  CALENDAR_END,
  LOOKBACK_DAYS,
  GCS_LANDING_PATH,
};
