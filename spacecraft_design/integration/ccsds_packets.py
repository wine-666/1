from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CcsdsPrimaryHeader:
    version: int
    packet_type: int
    secondary_header_flag: int
    apid: int
    sequence_flags: int
    sequence_count: int
    packet_data_length: int


class CcsdsSpacePacketAdapter:
    PRIMARY_HEADER_LENGTH = 6

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config["ccsds"]

    def parse(self, packet: bytes) -> tuple[CcsdsPrimaryHeader, bytes]:
        if len(packet) < self.PRIMARY_HEADER_LENGTH:
            raise ValueError("CCSDS packet is shorter than the primary header")
        first = int.from_bytes(packet[0:2], "big")
        second = int.from_bytes(packet[2:4], "big")
        length_field = int.from_bytes(packet[4:6], "big")
        header = CcsdsPrimaryHeader(
            version=(first >> 13) & 0x7,
            packet_type=(first >> 12) & 0x1,
            secondary_header_flag=(first >> 11) & 0x1,
            apid=first & 0x7FF,
            sequence_flags=(second >> 14) & 0x3,
            sequence_count=second & 0x3FFF,
            packet_data_length=length_field + 1,
        )
        if header.version != int(self.config.get("required_version", 0)):
            raise ValueError(f"Unsupported CCSDS version: {header.version}")
        expected_length = self.PRIMARY_HEADER_LENGTH + header.packet_data_length
        if len(packet) != expected_length:
            raise ValueError(
                f"CCSDS packet length mismatch: expected={expected_length} actual={len(packet)}"
            )
        maximum = int(self.config.get("maximum_packet_bytes", 65542))
        if len(packet) > maximum:
            raise ValueError("CCSDS packet exceeds configured maximum size")
        return header, packet[self.PRIMARY_HEADER_LENGTH :]

    def adapt(self, packet: bytes) -> dict[str, Any]:
        header, data = self.parse(packet)
        apid_config = self.config.get("apids", {}).get(header.apid)
        if apid_config is None:
            apid_config = self.config.get("apids", {}).get(str(header.apid))
        if apid_config is None:
            raise ValueError(f"Unregistered CCSDS APID: {header.apid}")
        if apid_config.get("encoding") != "json_utf8":
            raise ValueError(f"Unsupported CCSDS payload encoding for APID {header.apid}")
        try:
            message = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Invalid JSON payload for CCSDS APID {header.apid}") from error
        if not isinstance(message, dict):
            raise ValueError("CCSDS JSON payload must be an object")
        expected_type = apid_config.get("message_type")
        if expected_type and message.get("message_type") != expected_type:
            raise ValueError(f"CCSDS APID {header.apid} message_type mismatch")
        message.setdefault("source", f"ccsds_apid_{header.apid}")
        message.setdefault("sequence", header.sequence_count)
        message["ccsds"] = {
            "apid": header.apid,
            "sequence_flags": header.sequence_flags,
            "sequence_count": header.sequence_count,
            "secondary_header_flag": header.secondary_header_flag,
        }
        return message
