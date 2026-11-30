"""Segment rollup demo: runs once, only when alpha, bravo and charlie have all arrived."""

import datetime

try:
    from airflow.sdk import (
        DAG,
        Asset,
        FixedKeyMapper,
        PartitionedAssetTimetable,
        RollupMapper,
        SegmentWindow,
        WaitForAll,
    )

    PRISON = Asset(
        name="rollup_demo_prison",
        uri="s3://mojdp-test-mwaa/asset-partition-demo/rollup-demo/prison",
    )
    ASSET_SCHEDULE = PartitionedAssetTimetable(
        assets=PRISON,
        default_partition_mapper=RollupMapper(
            upstream_mapper=FixedKeyMapper("all-prisons"),
            window=SegmentWindow(["alpha", "bravo", "charlie"]),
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
WORKFLOW = "example-partition-segment-consumer"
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
        task_id="report_all_prisons",
        name=f"{PROJECT}.{WORKFLOW}-report-all-prisons",
        compute_profile="general-spot-1vcpu-4gb",
        image=IMAGE,
        environment=ENVIRONMENT,
        project=PROJECT,
        workflow=WORKFLOW,
        cmds=["/bin/bash", "-c"],
        arguments=["echo partition_key=$PARTITION_KEY"],
        env_vars={"PARTITION_KEY": "{{ dag_run.partition_key }}"},
    )
