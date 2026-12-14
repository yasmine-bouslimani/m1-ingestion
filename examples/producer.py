import json
import os
from confluent_kafka import Producer

producer = Producer({
    "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
    "enable.idempotence": True,
})

delivery_failed = False

def delivery(error, message):
    global delivery_failed
    if error:
        delivery_failed = True
        print("ÉCHEC", error)
    else:
        print("ENVOYÉ", message.topic(), message.partition(), message.offset())

for label in ["alpha", "beta", "gamma"]:
    payload = json.dumps({"message": label}).encode("utf-8")
    producer.produce("s2.demo", key=label.encode(), value=payload, on_delivery=delivery)
    producer.poll(0)

remaining = producer.flush(10)
if remaining or delivery_failed:
    raise RuntimeError(f"Publication non validée : restant={remaining}, erreur_livraison={delivery_failed}")
