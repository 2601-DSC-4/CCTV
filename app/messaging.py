import json
import time
from typing import Any

import pika

from app.config import Settings


def create_rabbitmq_connection(settings: Settings) -> pika.BlockingConnection:
    credentials = pika.PlainCredentials(settings.rabbitmq_user, settings.rabbitmq_password)
    parameters = pika.ConnectionParameters(
        host=settings.rabbitmq_host,
        port=settings.rabbitmq_port,
        credentials=credentials,
        heartbeat=30,
        blocked_connection_timeout=30,
    )

    while True:
        try:
            return pika.BlockingConnection(parameters)
        except pika.exceptions.AMQPConnectionError as exc:
            print(f"RabbitMQ not ready yet: {exc}. Retrying in 2 seconds...", flush=True)
            time.sleep(2)


def declare_queues(channel: pika.adapters.blocking_connection.BlockingChannel, settings: Settings) -> None:
    channel.queue_declare(queue=settings.frame_task_queue, durable=True)
    channel.queue_declare(queue=settings.analysis_result_queue, durable=True)


def publish_json(
    channel: pika.adapters.blocking_connection.BlockingChannel,
    queue_name: str,
    payload: dict[str, Any],
) -> None:
    channel.basic_publish(
        exchange="",
        routing_key=queue_name,
        body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2,
        ),
    )


def decode_json_message(body: bytes) -> dict[str, Any]:
    return json.loads(body.decode("utf-8"))
