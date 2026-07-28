import json
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from rag.web_search import web_search  # noqa: E402


OUTPUT = (
    ROOT
    / "tasks"
    / "large_earth_observation_stage_test"
    / "inputs"
    / "evidence"
    / "component_specific_web_search_evidence.json"
)

QUERY_SETS = {
    "optical_payload": [
        "SATLANTIS iSIM-170 payload datasheet PDF",
        "site:satlantis.com iSIM optical payload mass power",
        "Earth observation optical payload product aperture mass power official",
        "Simera Sense HyperScape100 datasheet mass power aperture",
        "Sodern NAOMI optical instrument mass power official",
    ],
    "onboard_computer": [
        "GR740-CPCI datasheet PDF Gaisler",
        "site:gaisler.com GR740-CPCI",
        "GR740 space computer board mass power official",
        "Frontgrade Gaisler GR740-CPCI product brochure",
        "GR740 onboard computer assembly product mass power SpaceWire",
    ],
    "green_monopropellant_thruster": [
        "ECAPS 5N HPGP thruster datasheet PDF",
        "site:bradford-space.com HPGP thruster 5 N",
        "LMP-103S 5N thruster mass specific impulse",
        "ECAPS 5N thruster product brochure Bradford Space",
        "green monopropellant 5 N spacecraft thruster product datasheet",
    ],
    "battery_module": [
        "space battery module datasheet PDF EnerSys ABSL",
        "site:saft.com space lithium ion battery module VES datasheet",
        "satellite battery module mass Wh qualified product",
        "EnerSys ABSL space battery module technical data mass energy",
        "Saft VES space battery module datasheet satellite",
    ],
    "solar_array_deployment_mechanism": [
        "solar array drive mechanism datasheet PDF spacecraft",
        "spacecraft solar array hold down release mechanism product datasheet",
        "space qualified solar array deployment hinge product",
        "Moog small satellite solar array drive assembly datasheet",
        "space solar array hold down release mechanism HDRM product",
    ],
}


def collect_query_set(queries: list[str]) -> dict:
    searches = []
    merged_results = {}
    for query in queries:
        payload = web_search(query, max_results=5)
        searches.append({"query": query, "result": payload})
        for result in payload.get("results", []):
            key = result.get("url") or (
                result.get("title", "") + result.get("snippet", "")[:120]
            )
            if key and key not in merged_results:
                merged_results[key] = result
    enabled = any(item["result"].get("enabled") for item in searches)
    return {
        "enabled": enabled,
        "provider": searches[0]["result"].get("provider") if searches else "",
        "results": list(merged_results.values()),
        "searches": searches,
        "note": "Merged and deduplicated multi-query product search results.",
    }


def main() -> int:
    evidence = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "policy": (
            "Web evidence is P4 fresh context. Values require source review "
            "before they become production constraints or final selections."
        ),
        "queries": {},
    }
    for evidence_id, queries in QUERY_SETS.items():
        evidence["queries"][evidence_id] = {
            "queries": queries,
            "result": collect_query_set(queries),
        }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(OUTPUT),
                "product_count": len(QUERY_SETS),
                "query_count": sum(len(queries) for queries in QUERY_SETS.values()),
                "result_counts": {
                    key: len(item["result"].get("results", []))
                    for key, item in evidence["queries"].items()
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
