# Airflow com um ambiente Python separado para o projeto.
# Assim as bibliotecas do pipeline não brigam com as do próprio Airflow.
FROM apache/airflow:2.10.4-python3.12

COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /opt/airflow/venv-projeto \
    && /opt/airflow/venv-projeto/bin/pip install --no-cache-dir -r /tmp/requirements.txt
