import json
import time
from confluent_kafka import KafkaException, TopicPartition
from novamarket.kafka_s6 import consumer, publish

TOPIC = "nova.orders.s6"

def relay(valid_orders, run_id):
    """Relire les positions acquittées de cette publication."""
    fields = [(origin, order) for origin, order in valid_orders]
    if not fields:
        return []
    positions = publish(TOPIC, [
        (order["order_id"], {"run_id": run_id, "origin": origin, "order": order})
        for origin, order in fields
    ])
    wanted = {(p.partition, p.offset) for p in positions}
    starts = {}
    for partition, offset in sorted(wanted):
        starts.setdefault(partition, offset)
    orders = []
    deadline = time.monotonic() + 15
    with consumer(f"nova-s6-{run_id}") as client:
        client.assign([TopicPartition(TOPIC, p, o) for p, o in starts.items()])
        while wanted and time.monotonic() < deadline:
            message = client.poll(0.5)
            if message is None:
                continue
            if message.error():
                raise KafkaException(message.error())
            position = (message.partition(), message.offset())
            if position not in wanted:
                continue
            envelope = json.loads(message.value())
            if envelope["run_id"] != run_id or message.key() != envelope["order"]["order_id"].encode():
                raise ValueError(f"Provenance Kafka incohérente à {position}")
            wanted.remove(position)
            orders.append(({"source": "api", "origin": envelope["origin"], "data": envelope["order"]}, envelope["order"]))
    if wanted:
        raise TimeoutError(f"{len(wanted)} positions Kafka non relues")
    return orders
