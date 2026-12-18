const datasets = {
  rawInput: dataform.projectConfig.vars.raw_input_dataset,
  raw: dataform.projectConfig.vars.raw_dataset,
  staging: dataform.projectConfig.vars.staging_dataset,
  core: dataform.projectConfig.vars.core_dataset,
};

/**
 * Generates a deterministic BigQuery surrogate key without external packages.
 */
function surrogateKey(columns) {
  const expr = columns
    .map((col) => `COALESCE(CAST(${col} AS STRING), '__NULL__')`)
    .join(", '|', ");
  return `TO_HEX(MD5(CONCAT(${expr})))`;
}

/**
 * Extracts `project.dataset` from Dataform's backticked self() string
 * so operations blocks can auto-create suffixed datasets safely.
 */
function datasetFromSelf(selfRef) {
  return selfRef.replace(/`/g, "").split(".").slice(0, 2).join(".");
}

module.exports = {
  datasets,
  surrogateKey,
  datasetFromSelf,
};
