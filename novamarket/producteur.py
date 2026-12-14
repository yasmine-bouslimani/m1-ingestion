import argparse
import json
import os
from urllib.request import urlopen
from confluent_kafka import Producer
from novamarket.events import validate

def publier(lot):
    with urlopen(f"{os.environ['API_URL']}/events/{lot}", timeout=5) as r:
        events = json.load(r)
    if not isinstance(events, list):
        raise ValueError("Liste JSON attendue")
    producer = Producer({"bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
                         "enable.idempotence": True, "message.timeout.ms": 10000})
    erreurs = []
    def livraison(err, msg):
        if err:
            erreurs.append(str(err))
        else:
            print(f"Publié {msg.key().decode()} partition={msg.partition()} offset={msg.offset()}")
    for event in map(validate, events):
        producer.produce("nova.orders", key=event["order_id"],
                         value=json.dumps(event), on_delivery=livraison)
        producer.poll(0)
    restants = producer.flush(12)
    if restants or erreurs:
        raise RuntimeError(f"Échecs de livraison : {erreurs}; restants={restants}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("lot", choices=["initial", "suite", "incident"])
    publier(p.parse_args().lot)
