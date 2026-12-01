"""Rollup demo emitter: emits hourly partition events for a day, or one event per named prison."""

import datetime

try:
    from airflow.sdk import DAG, Asset, PartitionedAtRuntime, task

    HOURLY = Asset(
        name="rollup_demo_hourly",
        uri="s3://mojdp-test-mwaa/asset-partition-demo/rollup-demo/hourly",
    )
    PRISON = Asset(
        name="rollup_demo_prison",
        uri="s3://mojdp-test-mwaa/asset-partition-demo/rollup-demo/prison",
    )
    ASSET_SCHEDULE = PartitionedAtRuntime()
    ASSET_OUTLETS = [HOURLY, PRISON]
except ImportError:
    from airflow.decorators import task
    from airflow.models import DAG

    ASSET_SCHEDULE = None
    ASSET_OUTLETS = []

PROJECT = "PLACEHOLDER_PROJECT"
WORKFLOW = "PLACEHOLDER_WORKFLOW"
OWNER = "PLACEHOLDER_OWNER"

with DAG(
    dag_id=f"{PROJECT}.{WORKFLOW}",
    default_args={"owner": OWNER},
    start_date=datetime.datetime(2025, 1, 1),
    schedule=ASSET_SCHEDULE,
    catchup=False,
    is_paused_upon_creation=False,
    params={"day": "2026-11-13", "hours": "0-23", "prisons": ""},
    tags=["example", "asset", "partition"],
) as dag:

    @task(outlets=ASSET_OUTLETS)
    def emit(*, params=None, outlet_events=None):
        if params["prisons"]:
            for prison in (p.strip() for p in params["prisons"].split(",") if p.strip()):
                outlet_events[PRISON].add_partitions(prison)
                print(f"emitted prison {prison}")
            return

        first, last = (int(x) for x in params["hours"].split("-"))
        for hour in range(first, last + 1):
            key = f"{params['day']}T{hour:02d}:00:00"
            outlet_events[HOURLY].add_partitions(key)
            print(f"emitted {key}")

    emit()
