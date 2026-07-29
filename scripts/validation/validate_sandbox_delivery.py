import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.validation.sandbox_delivery import (  # noqa: E402
    build_delivery_acceptance,
    write_delivery_acceptance,
)


def main() -> int:
    acceptance = build_delivery_acceptance(ROOT)
    paths = write_delivery_acceptance(acceptance, ROOT / "doc/framework")
    print(
        json.dumps(
            {
                "status": acceptance["status"],
                "check_count": acceptance["check_count"],
                "failed_check_count": acceptance["failed_check_count"],
                "paths": paths,
            },
            indent=2,
        )
    )
    return 0 if acceptance["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
