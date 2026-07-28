from __future__ import annotations

import json
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


MessagePayload = dict[str, Any] | bytes


@dataclass(frozen=True)
class TransportDelivery:
    delivery_id: str
    payload: MessagePayload
    attempt: int = 1


class MessageTransport(Protocol):
    def receive(self, max_messages: int = 100) -> list[MessagePayload]:
        ...


class ReliableMessageTransport(Protocol):
    def receive_deliveries(
        self, max_messages: int = 100
    ) -> list[TransportDelivery]:
        ...

    def acknowledge(self, delivery_id: str) -> None:
        ...

    def reject(
        self,
        delivery_id: str,
        *,
        requeue: bool = True,
        retry_after_seconds: float = 0.0,
    ) -> None:
        ...


class InMemoryMessageTransport:
    def __init__(
        self,
        messages: list[MessagePayload] | None = None,
        *,
        clock: Any = time.monotonic,
    ) -> None:
        self._messages: deque[tuple[str, MessagePayload, int, float]] = deque()
        self._inflight: dict[str, tuple[MessagePayload, int]] = {}
        self._next_id = 0
        self._clock = clock
        for message in messages or []:
            self.publish(message)

    def publish(self, message: MessagePayload) -> None:
        delivery_id = f"memory:{self._next_id}"
        self._next_id += 1
        self._messages.append((delivery_id, message, 1, self._clock()))

    def receive(self, max_messages: int = 100) -> list[MessagePayload]:
        deliveries = self.receive_deliveries(max_messages=max_messages)
        for delivery in deliveries:
            self.acknowledge(delivery.delivery_id)
        return [delivery.payload for delivery in deliveries]

    def receive_deliveries(
        self, max_messages: int = 100
    ) -> list[TransportDelivery]:
        batch = []
        for _ in range(max(0, int(max_messages))):
            if not self._messages:
                break
            delivery_id, payload, attempt, available_at = self._messages[0]
            if available_at > self._clock():
                break
            self._messages.popleft()
            self._inflight[delivery_id] = (payload, attempt)
            batch.append(TransportDelivery(delivery_id, payload, attempt))
        return batch

    def acknowledge(self, delivery_id: str) -> None:
        if delivery_id not in self._inflight:
            raise ValueError(f"Unknown in-memory delivery: {delivery_id}")
        del self._inflight[delivery_id]

    def reject(
        self,
        delivery_id: str,
        *,
        requeue: bool = True,
        retry_after_seconds: float = 0.0,
    ) -> None:
        if delivery_id not in self._inflight:
            raise ValueError(f"Unknown in-memory delivery: {delivery_id}")
        payload, attempt = self._inflight.pop(delivery_id)
        if requeue:
            self._messages.appendleft(
                (
                    delivery_id,
                    payload,
                    attempt + 1,
                    self._clock() + max(0.0, float(retry_after_seconds)),
                )
            )


class JsonLinesMessageTransport:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._offset = 0

    def receive(self, max_messages: int = 100) -> list[dict[str, Any]]:
        if not self.path.is_file():
            return []
        messages = []
        with self.path.open("r", encoding="utf-8") as stream:
            stream.seek(self._offset)
            while len(messages) < max(0, int(max_messages)):
                line = stream.readline()
                if not line:
                    break
                if not line.strip():
                    continue
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError("JSONL transport messages must be objects")
                messages.append(value)
            self._offset = stream.tell()
        return messages


class ReliableJsonLinesMessageTransport:
    def __init__(self, path: str | Path, checkpoint_path: str | Path) -> None:
        self.path = Path(path)
        self.checkpoint_path = Path(checkpoint_path)
        self._committed_offset, self._attempt = self._load_checkpoint()
        self._inflight: dict[str, tuple[int, dict[str, Any]]] = {}
        self._batch_end_offset: int | None = None
        self._batch_delivery_ids: set[str] = set()
        self._retry_not_before = 0.0

    def receive_deliveries(
        self, max_messages: int = 100
    ) -> list[TransportDelivery]:
        if self._inflight:
            return []
        if time.monotonic() < self._retry_not_before:
            return []
        if not self.path.is_file():
            return []
        deliveries = []
        with self.path.open("r", encoding="utf-8") as stream:
            stream.seek(self._committed_offset)
            while len(deliveries) < max(0, int(max_messages)):
                start = stream.tell()
                line = stream.readline()
                if not line:
                    break
                end = stream.tell()
                if not line.strip():
                    self._committed_offset = end
                    continue
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError("Reliable JSONL messages must be objects")
                delivery_id = f"jsonl:{start}:{end}"
                self._inflight[delivery_id] = (end, value)
                deliveries.append(
                    TransportDelivery(delivery_id, value, self._attempt)
                )
            self._batch_end_offset = stream.tell()
        self._batch_delivery_ids = {item.delivery_id for item in deliveries}
        return deliveries

    def acknowledge(self, delivery_id: str) -> None:
        if delivery_id not in self._inflight:
            raise ValueError(f"Unknown JSONL delivery: {delivery_id}")
        del self._inflight[delivery_id]
        self._batch_delivery_ids.discard(delivery_id)
        if not self._batch_delivery_ids and self._batch_end_offset is not None:
            self._committed_offset = self._batch_end_offset
            self._attempt = 1
            self._save_checkpoint()
            self._batch_end_offset = None

    def reject(
        self,
        delivery_id: str,
        *,
        requeue: bool = True,
        retry_after_seconds: float = 0.0,
    ) -> None:
        if delivery_id not in self._batch_delivery_ids:
            raise ValueError(f"Unknown JSONL delivery: {delivery_id}")
        self._inflight.pop(delivery_id, None)
        self._batch_delivery_ids.discard(delivery_id)
        if not self._batch_delivery_ids:
            if requeue:
                self._attempt += 1
                self._retry_not_before = time.monotonic() + max(
                    0.0, float(retry_after_seconds)
                )
                self._save_checkpoint()
                self._batch_end_offset = None
            elif self._batch_end_offset is not None:
                self._committed_offset = self._batch_end_offset
                self._attempt = 1
                self._save_checkpoint()
                self._batch_end_offset = None

    def _load_checkpoint(self) -> tuple[int, int]:
        if not self.checkpoint_path.is_file():
            return 0, 1
        value = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        return (
            int(value.get("committed_offset", 0)),
            int(value.get("retry_attempt", 1)),
        )

    def _save_checkpoint(self) -> None:
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.checkpoint_path.with_suffix(
            self.checkpoint_path.suffix + ".tmp"
        )
        temporary.write_text(
            json.dumps(
                {
                    "committed_offset": self._committed_offset,
                    "retry_attempt": self._attempt,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        temporary.replace(self.checkpoint_path)
