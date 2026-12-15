import json
import os
from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition

def publish(topic, records):
    producer = Producer({
        "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
        "enable.idempotence": True,
        "message.timeout.ms": 10000,
    })
    errors = []
    positions = []

    def delivered(error, message):
        if error is not None:
            errors.append(str(error))
        else:
            positions.append(TopicPartition(message.topic(), message.partition(), message.offset()))
            print(f"Publié clé={message.key().decode()} partition={message.partition()} offset={message.offset()}")

    for key, event in records:
        producer.produce(topic, key=key, value=json.dumps(event), on_delivery=delivered)
        producer.poll(0)
    pending = producer.flush(12)
    if pending or errors:
        raise RuntimeError(f"Publications non confirmées={pending}, erreurs={errors}")
    return positions

def consumer(group):
    return Consumer({
        "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
        "group.id": group,
        "session.timeout.ms": 6000,
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
        "enable.auto.offset.store": False,
    })

def commit(client, message):
    for partition in client.commit(message=message, asynchronous=False):
        if partition.error:
            raise KafkaException(partition.error)
