from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable

from spacecraft_design.integration.message_transports import (
    InMemoryMessageTransport,
    ReliableJsonLinesMessageTransport,
    TransportDelivery,
)


TransportFactory = Callable[[dict[str, Any]], Any]


class TransportPluginRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, TransportFactory] = {}
        self.register("memory", lambda config: InMemoryMessageTransport(config.get("messages", [])))
        self.register(
            "reliable_jsonl",
            lambda config: ReliableJsonLinesMessageTransport(
                config["path"], config["checkpoint_path"]
            ),
        )
        self.register("mqtt", lambda config: MqttMessageTransport(config))

    def register(self, name: str, factory: TransportFactory) -> None:
        normalized = str(name).strip().lower()
        if not normalized:
            raise ValueError("Transport plugin name is required")
        self._factories[normalized] = factory

    def create(self, name: str, config: dict[str, Any] | None = None) -> Any:
        normalized = str(name).strip().lower()
        if normalized not in self._factories:
            raise ValueError(
                f"Unknown transport plugin: {name}; available={sorted(self._factories)}"
            )
        return self._factories[normalized](config or {})

    def available(self) -> list[str]:
        return sorted(self._factories)


class MqttMessageTransport:
    def __init__(self, config: dict[str, Any]) -> None:
        try:
            import paho.mqtt.client as mqtt
        except ImportError as error:
            raise RuntimeError(
                "MQTT transport requires the optional paho-mqtt package"
            ) from error
        self.config = config
        self._mqtt = mqtt
        self._queue: deque[tuple[TransportDelivery, float]] = deque()
        self._inflight: dict[str, tuple[Any, int]] = {}
        self._local_attempts: dict[str, int] = {}
        self.client = mqtt.Client(client_id=str(config.get("client_id", "cubesat_mvp")))
        if not hasattr(self.client, "manual_ack_set") or not hasattr(self.client, "ack"):
            raise RuntimeError("Installed paho-mqtt version lacks manual acknowledgement support")
        self.client.manual_ack_set(True)
        username = config.get("username")
        if username:
            self.client.username_pw_set(str(username), config.get("password"))
        if config.get("tls", False):
            self.client.tls_set(ca_certs=config.get("ca_certs"))
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def start(self) -> None:
        self.client.connect(
            str(self.config["host"]),
            int(self.config.get("port", 8883 if self.config.get("tls") else 1883)),
            int(self.config.get("keepalive_seconds", 60)),
        )
        self.client.loop_start()

    def stop(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()

    def receive_deliveries(self, max_messages: int = 100) -> list[TransportDelivery]:
        deliveries = []
        for _ in range(max(0, int(max_messages))):
            if not self._queue:
                break
            delivery, available_at = self._queue[0]
            if available_at > time.monotonic():
                break
            self._queue.popleft()
            deliveries.append(delivery)
        return deliveries

    def acknowledge(self, delivery_id: str) -> None:
        if delivery_id not in self._inflight:
            raise ValueError(f"Unknown MQTT delivery: {delivery_id}")
        message, _ = self._inflight.pop(delivery_id)
        self.client.ack(message.mid, message.qos)
        self._local_attempts.pop(delivery_id, None)

    def reject(
        self,
        delivery_id: str,
        *,
        requeue: bool = True,
        retry_after_seconds: float = 0.0,
    ) -> None:
        if delivery_id not in self._inflight:
            raise ValueError(f"Unknown MQTT delivery: {delivery_id}")
        message, attempt = self._inflight[delivery_id]
        if requeue:
            payload = self._decode_payload(message.payload)
            next_attempt = attempt + 1
            self._inflight[delivery_id] = (message, next_attempt)
            self._queue.appendleft(
                (
                    TransportDelivery(delivery_id, payload, next_attempt),
                    time.monotonic() + max(0.0, float(retry_after_seconds)),
                )
            )

    def _on_connect(self, client: Any, userdata: Any, flags: Any, reason_code: Any, properties: Any = None) -> None:
        client.subscribe(
            str(self.config["topic"]), int(self.config.get("qos", 1))
        )

    def _on_message(self, client: Any, userdata: Any, message: Any) -> None:
        delivery_id = f"mqtt:{message.mid}"
        attempt = self._local_attempts.get(delivery_id, 0) + 1
        self._local_attempts[delivery_id] = attempt
        self._inflight[delivery_id] = (message, attempt)
        self._queue.append(
            (
                TransportDelivery(
                    delivery_id, self._decode_payload(message.payload), attempt
                ),
                time.monotonic(),
            )
        )

    def _decode_payload(self, payload: bytes) -> dict[str, Any] | bytes:
        if self.config.get("payload_format", "json") == "ccsds":
            return bytes(payload)
        try:
            value = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("MQTT JSON payload is invalid") from error
        if not isinstance(value, dict):
            raise ValueError("MQTT JSON payload must be an object")
        return value
