import os
from pathlib import Path

template = Path("infra/kafka.properties.in").read_text()
template = template.replace("@BROKER@", os.environ["KAFKA_PORT"])
template = template.replace("@CONTROLLER@", os.environ["KRAFT_PORT"])
template = template.replace("@ROOT@", str(Path.cwd()))
Path(".runtime/kafka.properties").write_text(template)
