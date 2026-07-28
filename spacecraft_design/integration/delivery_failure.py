from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from spacecraft_design.integration.message_transports import ReliableMessageTransport, TransportDelivery


class DeadLetterStore:
    def __init__(self, path: str | Path, *, include_payload: bool = True) -> None:
        self.path = Path(path)
        self.include_payload = include_payload

    def append(self, delivery: TransportDelivery, error: Exception) -> dict[str, Any]:
        serialized, payload_format = self._serialize_payload(delivery.payload)
        payload_bytes = serialized.encode("utf-8")
        record = {
            "dead_lettered_at": datetime.now(timezone.utc).isoformat(),
            "delivery_id": delivery.delivery_id,
            "attempt": delivery.attempt,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "payload_format": payload_format,
            "payload_sha256": hashlib.sha256(payload_bytes).hexdigest(),
        }
        if self.include_payload:
            record["payload"] = serialized
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    @staticmethod
    def _serialize_payload(payload: dict[str, Any] | bytes) -> tuple[str, str]:
        if isinstance(payload, bytes):
            return base64.b64encode(payload).decode("ascii"), "base64"
        return (
            json.dumps(payload, ensure_ascii=False, sort_keys=True),
            "json",
        )


class DeliveryFailurePolicy:
    def __init__(self, config: dict[str, Any], dead_letter_store: DeadLetterStore) -> None:
        self.maximum_attempts = int(config["maximum_attempts"])
        self.initial_backoff_seconds = float(config["initial_backoff_seconds"])
        self.backoff_multiplier = float(config["backoff_multiplier"])
        self.maximum_backoff_seconds = float(config["maximum_backoff_seconds"])
        if self.maximum_attempts < 1:
            raise ValueError("maximum_attempts must be positive")
        self.dead_letter_store = dead_letter_store

    def handle(
        self,
        transport: ReliableMessageTransport,
        deliveries: Iterable[TransportDelivery],
        error: Exception,
    ) -> dict[str, Any]:
        requeued = []
        dead_lettered = []
        ordered = list(deliveries)
        for delivery in reversed(ordered):
            if delivery.attempt >= self.maximum_attempts:
                dead_lettered.append(self.dead_letter_store.append(delivery, error))
                transport.reject(delivery.delivery_id, requeue=False)
                continue
            delay = min(
                self.maximum_backoff_seconds,
                self.initial_backoff_seconds
                * self.backoff_multiplier ** max(0, delivery.attempt - 1),
            )
            transport.reject(
                delivery.delivery_id,
                requeue=True,
                retry_after_seconds=delay,
            )
            requeued.append(
                {
                    "delivery_id": delivery.delivery_id,
                    "next_attempt": delivery.attempt + 1,
                    "retry_after_seconds": delay,
                }
            )
        return {
            "requeued": list(reversed(requeued)),
            "dead_lettered": list(reversed(dead_lettered)),
        }
