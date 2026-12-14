import argparse
import json
import os
import time
import psycopg
from confluent_kafka import Consumer, KafkaException
from novamarket.events import validate

def run(groupe, maximum, attente, crash):
    config = {"bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
              "group.id": groupe, "auto.offset.reset": "earliest",
              "enable.auto.commit": False, "enable.auto.offset.store": False,
              "session.timeout.ms": 6000}
    client = Consumer(config)
    try:
        with psycopg.connect(connect_timeout=5, autocommit=True) as db:
            client.subscribe(["nova.orders"])
            compte = 0
            fin = time.monotonic() + attente
            while compte < maximum:
                if time.monotonic() > fin:
                    raise TimeoutError(f"{compte} événement(s) traités, attendu {maximum}")
                msg = client.poll(1)
                if msg is None:
                    continue
                if msg.error():
                    raise KafkaException(msg.error())
                event = validate(json.loads(msg.value()))
                if msg.key() != event["order_id"].encode():
                    raise ValueError("Clé Kafka incohérente")
                with db.transaction():
                    cur = db.execute(
                        "INSERT INTO order_events (event_id,order_id,total_cents,currency) "
                        "VALUES (%(event_id)s,%(order_id)s,%(total_cents)s,%(currency)s) "
                        "ON CONFLICT (event_id) DO NOTHING", event)
                etat = "inséré" if cur.rowcount else "doublon ignoré"
                print(f"{event['event_id']} partition={msg.partition()} offset={msg.offset()} {etat}; SQL validé", flush=True)
                if crash == event["event_id"]:
                    os._exit(86)
                erreurs = client.commit(message=msg, asynchronous=False)
                if any(x.error for x in erreurs):
                    raise RuntimeError(f"Échec commit Kafka : {erreurs}")
                print(f"Offset suivant validé={msg.offset()+1}", flush=True)
                compte += 1
    finally:
        client.close()

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--groupe", default="nova-s3")
    p.add_argument("--max", type=int, required=True)
    p.add_argument("--attente", type=float, default=35)
    p.add_argument("--crash-apres-sql")
    a = p.parse_args()
    run(a.groupe, a.max, a.attente, a.crash_apres_sql)
