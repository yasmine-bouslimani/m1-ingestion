# Charger depuis la racine du projet (T1 et T2)
export NOVA_S9_ROOT="$PWD"
export NOVA_S9_PORT="${NOVA_S9_PORT:-8088}"
export AIRFLOW_HOME="$PWD/.runtime/s9/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/orchestration/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__EXECUTOR=LocalExecutor
export AIRFLOW__CORE__PARALLELISM=2
export AIRFLOW__CORE__MAX_ACTIVE_TASKS_PER_DAG=2
export AIRFLOW__API__HOST=127.0.0.1
export AIRFLOW__API__PORT="$NOVA_S9_PORT"
export AIRFLOW__API__BASE_URL="http://127.0.0.1:$NOVA_S9_PORT"
export AIRFLOW__CORE__EXECUTION_API_SERVER_URL="http://127.0.0.1:$NOVA_S9_PORT/execution/"
export AIRFLOW__DAG_PROCESSOR__REFRESH_INTERVAL=5
export AIRFLOW__DAG_PROCESSOR__MIN_FILE_PROCESS_INTERVAL=5
export AF="$PWD/.runtime/s9/venv/bin/airflow"
export PATH="${AF%/*}:$PATH"
