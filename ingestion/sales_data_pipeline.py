# ingestion/sales_data_pipeline.py — DuckDB-local domain
# Loads 5 CSV files from sample_data/csv/ into the sandbox as the sales bronze layer.
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

import csv as csv_mod
import dlt
from vibedata.dlt.core import dataset
from vibedata.dlt.duckdb import setup_environment, finalize
from contracts import COLUMNS

CONNECTION_NAME = "sales_data_local"
PIPELINE_NAME   = "sales_data"

NO_LIMIT = -1
LOAD = dlt.config.get("load.mode") or ""
if LOAD not in ("", "safety", "sample", "full"):
    raise ValueError(f"LOAD__MODE {LOAD!r} must be safety, sample or full")
LIMIT = {"safety": 1, "sample": int(dlt.config.get("load.rows") or 1000), "full": NO_LIMIT}.get(
    LOAD, int(os.environ.get("DLT_INGEST_LIMIT", NO_LIMIT))
)
LOAD_OPTIONS = {"dev_mode": True} if LOAD == "safety" else {}
RUN_OPTIONS = {
    "safety": {"schema_contract": "evolve"},
    "sample": {"refresh": "drop_data"},
    "full":   {"refresh": "drop_data"},
}.get(LOAD, {})

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "sample_data", "csv")


def _make_resource(name: str, primary_key: str | None = None):
    """Read a CSV file and yield its rows as dicts."""
    path = os.path.join(DATA_DIR, f"{name}.csv")

    @dlt.resource(
        name=name,
        write_disposition="replace",
        primary_key=primary_key or dlt.mark.IfNotPrimaryKey,
        columns=COLUMNS.get(name, {}),
        schema_contract={"columns": "evolve", "tables": "evolve", "data_type": "evolve"},
    )
    def _resource():
        with open(path, newline="") as f:
            reader = csv_mod.DictReader(f)
            count = 0
            for row in reader:
                yield row
                count += 1
                if LIMIT != NO_LIMIT and count >= LIMIT:
                    break

    return _resource


def main():
    setup_environment()

    pipeline = dlt.pipeline(
        pipeline_name=PIPELINE_NAME,
        destination="duckdb",
        dataset_name=dataset("src_sales_data"),
        **LOAD_OPTIONS,
    )

    resources = [
        _make_resource("customers",  primary_key="id"),
        _make_resource("orders",     primary_key="order_id"),
        _make_resource("products",   primary_key="product_id"),
        _make_resource("payments",   primary_key="payment_id"),
        _make_resource("returns",    primary_key="return_id"),
    ]

    try:
        load_info = pipeline.run(resources, **RUN_OPTIONS)
    except Exception as exc:
        finalize(pipeline, error_message=str(exc))
        raise
    print(load_info)
    pipeline.set_local_state_val(
        "load_mode",
        {"mode": LOAD, "load_id": (load_info.loads_ids or [None])[0]},
    )
    print("audit:", finalize(pipeline))


if __name__ == "__main__":
    main()
