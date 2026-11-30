"""Rollup demo consumer: runs once per day, only when all 24 hourly keys have arrived."""

import datetime

try:
    from airflow.sdk import (
        DAG,
        Asset,
        DayWindow,
        PartitionedAssetTimetable,
        RollupMapper,
        StartOfHourMapper,
        WaitForAll,
    )

    HOURLY = Asset(
        name="rollup_demo_hourly",
        uri="s3://mojdp-test-mwaa/asset-partition-demo/rollup-demo/hourly",
    )
    ASSET_SCHEDULE = PartitionedAssetTimetable(
        assets=HOURLY,
        default_partition_mapper=RollupMapper(
            upstream_mapper=StartOfHourMapper(),
            window=DayWindow(),
            wait_policy=WaitForAll(),
        ),
    )
except ImportError:
    from airflow.models import DAG

    ASSET_SCHEDULE = None

from data_platform.standard_operator import DataPlatformStandardOperator

REPOSITORY_NAME = "moj-analytical-services/airflow-3-feature-test-hitl"
REPOSITORY_TAG = "0.0.6"
PROJECT = "data-platform"
WORKFLOW = "example-partition-rollup-consumer"
ENVIRONMENT = "data-platform-test"
OWNER = "analytical-platform@justice.gov.uk"

IMAGE = f"509399598587.dkr.ecr.eu-west-2.amazonaws.com/{REPOSITORY_NAME}:{REPOSITORY_TAG}"

with DAG(
    dag_id=f"{PROJECT}.{WORKFLOW}",
    default_args={"owner": OWNER},
    start_date=datetime.datetime(2025, 1, 1),
    schedule=ASSET_SCHEDULE,
    catchup=False,
    is_paused_upon_creation=False,
    tags=["example", "asset", "partition"],
) as dag:
    DataPlatformStandardOperator(
        task_id="report_day",
        name=f"{PROJECT}.{WORKFLOW}-report-day",
        compute_profile="general-spot-1vcpu-4gb",
        image=IMAGE,
        environment=ENVIRONMENT,
        project=PROJECT,
        workflow=WORKFLOW,
        cmds=["/bin/bash", "-c"],
        arguments=["echo day_partition_key=$PARTITION_KEY"],
        env_vars={"PARTITION_KEY": "{{ dag_run.partition_key }}"},
    )
