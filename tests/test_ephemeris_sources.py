import os
import sys
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spacecraft_design.agents.multi_agent import EphemerisSourceResolver  # noqa: E402


def main() -> int:
    config = {
        "ephemeris_source": {
            "web_discovery_enabled": False,
            "discovery_query": "official JPL Horizons ephemeris",
        }
    }
    offline = EphemerisSourceResolver().resolve(config)
    assert offline["mode"] == "offline_analytical"
    assert offline["status"] == "not_requested"

    payload = {
        "enabled": True,
        "provider": "test_search",
        "results": [{"title": "JPL Horizons", "url": "https://ssd.jpl.nasa.gov/horizons/"}],
    }
    with patch.dict(os.environ, {"EPHEMERIS_WEB_DISCOVERY": "1"}), patch(
        "spacecraft_design.agents.multi_agent.web_search", return_value=payload
    ):
        online = EphemerisSourceResolver().resolve(config)
    assert online["mode"] == "web_source_discovery"
    assert online["status"] == "available"
    assert online["results"][0]["title"] == "JPL Horizons"
    assert "not parsed as numerical ephemeris" in online["note"]
    print("EPHEMERIS SOURCE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
