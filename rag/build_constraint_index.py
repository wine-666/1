import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from .common import CONSTRAINT_CARDS_FILE, CHUNKS_FILE
    from .source_policy import attach_source_policy
except ImportError:
    from common import CONSTRAINT_CARDS_FILE, CHUNKS_FILE
    from source_policy import attach_source_policy


NORMATIVE_PATTERNS = [
    r"\bshall\b",
    r"\bmust\b",
    r"\brequired\b",
    r"\brequirement\b",
    r"\bshould\b",
    r"\bminimum\b",
    r"\bmaximum\b",
    r"\blimit\b",
    r"\bconstraint\b",
    r"\bverify\b",
    r"\bverification\b",
    r"\btest\b",
    r"\banalysis\b",
    r"\binterface\b",
    r"\bmargin\b",
    r"\btolerance\b",
    r"必须",
    r"不得",
    r"应",
    r"需要",
    r"要求",
    r"约束",
    r"裕度",
    r"验证",
    r"试验",
    r"接口",
    r"上限",
    r"下限",
]

CATEGORIES = {
    "mass": ["mass", "kg", "weight", "质量"],
    "power": ["power", "watt", "voltage", "current", "battery", "solar", "功率", "电源"],
    "thermal": ["thermal", "temperature", "heater", "radiator", "热", "温度"],
    "mechanical": ["mechanical", "deploy", "rail", "envelope", "structure", "机构", "包络"],
    "telecom": ["antenna", "frequency", "link", "data rate", "telecom", "rf", "通信"],
    "adcs": ["pointing", "attitude", "jitter", "slew", "姿态", "指向"],
    "orbit": ["orbit", "delta-v", "trajectory", "lunar", "轨道"],
    "verification": ["verify", "verification", "test", "analysis", "验证", "试验"],
    "interface": ["interface", "connector", "icd", "接口"],
}

COPY_RISK_DOC_TYPES = {"design_report"}
NON_CONSTRAINT_PREFIXES = (
    "figure ",
    "figures ",
    "table of ",
    "list of ",
    "in conclusion",
    "contents ",
)


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。！？])\s+|\n+", text)
    return [part.strip() for part in parts if len(part.strip()) >= 80]


def is_normative(sentence: str) -> bool:
    lowered = sentence.lower().strip()
    if lowered.startswith(NON_CONSTRAINT_PREFIXES):
        return False
    if re.search(r"\.{5,}\s*\d*\s*$", sentence):
        return False
    if any(
        marker in lowered
        for marker in [
            "cover photos:",
            "top left: in this photo",
            "top right: water impact test",
            "bottom left: two test mirror",
        ]
    ):
        return False
    if not any(re.search(pattern, sentence, re.IGNORECASE) for pattern in NORMATIVE_PATTERNS):
        return False
    if sentence[:1].islower():
        return False
    return True


def classify_category(sentence: str) -> str:
    lowered = sentence.lower()
    matches = []
    for category, keywords in CATEGORIES.items():
        score = sum(1 for keyword in keywords if keyword.lower() in lowered)
        if score:
            matches.append((score, category))
    if not matches:
        return "general"
    matches.sort(reverse=True)
    return matches[0][1]


def load_chunks(path: Path = CHUNKS_FILE) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def build_cards(chunks_path: Path = CHUNKS_FILE) -> list[dict[str, Any]]:
    cards = []
    seen_keys = set()
    for chunk in load_chunks(chunks_path):
        for sentence_index, sentence in enumerate(split_sentences(chunk["text"])):
            if not is_normative(sentence):
                continue
            dedupe_key = (chunk["source"], re.sub(r"\s+", " ", sentence).strip()[:500])
            if dedupe_key in seen_keys:
                continue
            seen_keys.add(dedupe_key)
            card = attach_source_policy(
                {
                    "id": f"{chunk['id']}::sent::{sentence_index:03d}",
                    "source": chunk["source"],
                    "doc_type": chunk.get("doc_type", "reference"),
                    "file_name": chunk.get("file_name", ""),
                    "chunk_index": chunk["chunk_index"],
                    "category": classify_category(sentence),
                    "statement": sentence[:1200],
                    "design_copy_risk": chunk.get(
                        "case_copy_risk",
                        chunk.get("doc_type") in COPY_RISK_DOC_TYPES,
                    ),
                    "production_allowed": chunk.get("production_allowed", True),
                    "use_policy": chunk.get("use_policy", "legacy_compatibility"),
                    "recommended_use": (
                        "Use as constraint or verification evidence. "
                        "Do not copy mission architecture or subsystem layout."
                    ),
                }
            )
            cards.append(card)
    return cards


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chunks-input", type=Path, default=CHUNKS_FILE)
    parser.add_argument("--output", type=Path, default=CONSTRAINT_CARDS_FILE)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args()
    cards = build_cards(args.chunks_input)
    if args.dry_run:
        print(f"would build {len(cards)} constraint cards")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for card in cards:
            handle.write(json.dumps(card, ensure_ascii=False) + "\n")
    print(f"constraint cards: {args.output} ({len(cards)} records)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
