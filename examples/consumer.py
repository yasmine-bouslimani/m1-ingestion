import json
import os
import time
from confluent_kafka import Consumer, KafkaException

consumer = Consumer({
    "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP"],
    "group.id": os.environ.get("GROUP_ID", "s2-groupe-a"),
    "auto.offset.reset": "earliest",
    "enable.auto.commit": False,
})
consumer.subscribe(["s2.demo"])
deadline = time.monotonic() + int(os.environ.get("CONSUMER_WAIT_SECONDS", "20"))
count = 0
try:
    while time.monotonic() < deadline:
        msg = consumer.poll(0.5)
        if msg is None:
            continue
        if msg.error():
            raise KafkaException(msg.error())
        data = json.loads(msg.value())
        print("LU", msg.partition(), msg.offset(), data)
        consumer.commit(message=msg, asynchronous=False)
        count += 1
finally:
    consumer.close()
print("TOTAL", count)
