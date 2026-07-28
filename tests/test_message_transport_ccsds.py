import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from spacecraft_design.integration.ccsds_packets import CcsdsSpacePacketAdapter  # noqa: E402
from spacecraft_design.integration.message_transports import (  # noqa: E402
    InMemoryMessageTransport,
    JsonLinesMessageTransport,
)
from spacecraft_design.missions.mission_profiles import load_mission_profile  # noqa: E402
from spacecraft_design.engineering.operations_runtime import OperationsRuntimeController  # noqa: E402


def packet(apid: int, sequence: int, message: dict) -> bytes:
    data = json.dumps(message, separators=(",", ":")).encode("utf-8")
    first = apid & 0x7FF
    second = (0b11 << 14) | (sequence & 0x3FFF)
    return (
        first.to_bytes(2, "big")
        + second.to_bytes(2, "big")
        + (len(data) - 1).to_bytes(2, "big")
        + data
    )


def telemetry_message() -> dict:
    return {
        "message_type": "telemetry",
        "message_id": "ccsds-telemetry-1",
        "occurred_at_min": 1450,
        "measurements": {
            "battery_soc": {"value": 0.60, "unit": "ratio", "quality": "valid"},
            "onboard_storage_used": {"value": 0.1, "unit": "GB", "quality": "valid"},
        },
    }


def main() -> int:
    config = yaml.safe_load(
        (ROOT / "configs" / "operations_runtime.yaml").read_text(encoding="utf-8")
    )
    adapter = CcsdsSpacePacketAdapter(config)
    raw = packet(100, 7, telemetry_message())
    header, data = adapter.parse(raw)
    assert header.apid == 100
    assert header.sequence_count == 7
    assert len(data) == header.packet_data_length
    decoded = adapter.adapt(raw)
    assert decoded["message_type"] == "telemetry"
    assert decoded["sequence"] == 7
    assert decoded["source"] == "ccsds_apid_100"
    assert OperationsRuntimeController._sequence_is_newer(decoded, 0, 16383)
    assert not OperationsRuntimeController._sequence_is_newer(decoded, 16382, 0)

    try:
        adapter.adapt(packet(101, 1, telemetry_message()))
    except ValueError as error:
        assert "Unregistered CCSDS APID" in str(error)
    else:
        raise AssertionError("Unregistered APID was accepted")
    try:
        adapter.parse(raw[:-1])
    except ValueError as error:
        assert "length mismatch" in str(error)
    else:
        raise AssertionError("Truncated CCSDS packet was accepted")

    mission = load_mission_profile("earth_observation_leo")
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        transport = InMemoryMessageTransport([raw])
        result = OperationsRuntimeController(directory).poll_transport(
            mission,
            transport,
            elapsed_min=1450,
        )
        assert result["transport_received_count"] == 1
        assert result["snapshot"]["battery_soc_percent"] == 60.0
        assert transport.receive() == []

        jsonl_path = Path(directory) / "messages.jsonl"
        jsonl_path.write_text(
            json.dumps(telemetry_message()) + "\n", encoding="utf-8"
        )
        jsonl = JsonLinesMessageTransport(jsonl_path)
        assert len(jsonl.receive()) == 1
        assert jsonl.receive() == []
    print("MESSAGE TRANSPORT AND CCSDS TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
