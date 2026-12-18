"""DAG NovaMarket : l'orchestration appelle les programmes S7/S8."""
from datetime import datetime, timedelta, timezone
from os import environ

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

ROOT = environ["NOVA_S9_ROOT"]

with DAG(
    dag_id="novamarket_s9",
    start_date=datetime(2026, 12, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["novamarket", "s9"],
) as dag:

    def etape(nom, **options):
        return BashOperator(
            task_id=nom,
            bash_command=f'bash "$NOVA_S9_ROOT/infra/airflow-task.sh" {nom}',
            cwd=ROOT,
            append_env=True,
            env={
                "NOVA_S9_RUN": "{{ run_id }}",
                "NOVA_S9_SCENARIO": "{{ dag_run.conf.get('scenario', 'nominal') }}",
                "NOVA_S9_ATTEMPT": "{{ ti.try_number }}",
            },
            do_xcom_push=False,
            **options,
        )

    verifier_les_sources = etape("verifier_les_sources")
    collecter_donnees = etape(
        "collecter_donnees", retries=1, retry_delay=timedelta(seconds=15)
    )
    controler_qualite = etape("controler_qualite")
    auditer_integrite = etape("auditer_integrite")
    archiver_resultats = etape("archiver_resultats")
    produire_bilan = etape("produire_bilan")

    verifier_les_sources >> collecter_donnees
    collecter_donnees >> [controler_qualite, auditer_integrite]
    [controler_qualite, auditer_integrite] >> archiver_resultats
    archiver_resultats >> produire_bilan
