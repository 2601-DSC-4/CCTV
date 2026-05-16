import time

from app.config import get_settings
from app.detectors.factory import create_detector
from app.messaging import create_rabbitmq_connection, decode_json_message, declare_queues, publish_json
from app.schemas import FrameTask


def classify_congestion(vehicle_count: int) -> str:
    if vehicle_count <= 10:
        return "SMOOTH"
    if vehicle_count <= 25:
        return "NORMAL"
    return "JAMMED"


def main() -> None:
    settings = get_settings()
    detector = create_detector(settings)
    connection = create_rabbitmq_connection(settings)
    channel = connection.channel()
    declare_queues(channel, settings)
    channel.basic_qos(prefetch_count=1)

    print(
        f"Vision worker started. detector={settings.detector_type}, "
        f"fake inference={settings.fake_inference_seconds}s",
        flush=True,
    )

    def handle_message(channel, method, properties, body) -> None:
        try:
            task = FrameTask.model_validate(decode_json_message(body))
            started_at = time.perf_counter()
            detection = detector.detect(task.imagePath)
            processing_time_ms = int((time.perf_counter() - started_at) * 1000)

            result = {
                "frameId": task.frameId,
                "roadId": task.roadId,
                "vehicleCount": detection.vehicle_count,
                "congestionLevel": classify_congestion(detection.vehicle_count),
                "processingTimeMs": processing_time_ms,
            }
            publish_json(channel, settings.analysis_result_queue, result)
            channel.basic_ack(delivery_tag=method.delivery_tag)
            print(f"Processed frame: {result}", flush=True)
        except Exception as exc:
            print(f"Failed to process message: {exc}", flush=True)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_consume(queue=settings.frame_task_queue, on_message_callback=handle_message)
    channel.start_consuming()


if __name__ == "__main__":
    main()
