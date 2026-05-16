import json
import time
from datetime import datetime

import redis

from app.config import get_settings
from app.messaging import create_rabbitmq_connection, decode_json_message, declare_queues
from app.schemas import AnalysisResult


def create_redis_client(settings):
    client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True,
    )
    while True:
        try:
            client.ping()
            return client
        except redis.RedisError as exc:
            print(f"Redis not ready yet: {exc}. Retrying in 2 seconds...", flush=True)
            time.sleep(2)


def main() -> None:
    settings = get_settings()
    redis_client = create_redis_client(settings)
    connection = create_rabbitmq_connection(settings)
    channel = connection.channel()
    declare_queues(channel, settings)
    channel.basic_qos(prefetch_count=1)

    print("Result aggregator started.", flush=True)

    def handle_message(channel, method, properties, body) -> None:
        try:
            result = AnalysisResult.model_validate(decode_json_message(body))
            road_status = result.model_dump()
            road_status["updatedAt"] = datetime.now().astimezone().isoformat(timespec="seconds")

            pipeline = redis_client.pipeline()
            pipeline.set(f"road:{result.roadId}", json.dumps(road_status, ensure_ascii=False))
            pipeline.sadd("roads", result.roadId)
            pipeline.execute()

            channel.basic_ack(delivery_tag=method.delivery_tag)
            print(f"Updated Redis road:{result.roadId} -> {road_status}", flush=True)
        except Exception as exc:
            print(f"Failed to aggregate result: {exc}", flush=True)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_consume(queue=settings.analysis_result_queue, on_message_callback=handle_message)
    channel.start_consuming()


if __name__ == "__main__":
    main()
