import json
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from spacecraft_design.validation.sandbox_delivery import (  # noqa: E402
    build_delivery_acceptance,
    template_secret_violations,
    write_delivery_acceptance,
)
from spacecraft_design.integration.sandbox_setup import (  # noqa: E402
    read_user_json,
    read_user_text,
)


def main() -> int:
    acceptance = build_delivery_acceptance(ROOT)
    assert acceptance["status"] == "pass", acceptance["failed_checks"]
    assert acceptance["check_count"] == 10
    assert acceptance["secrets_included"] is False
    assert "API_KEY" not in json.dumps(acceptance)
    assert template_secret_violations(
        {"OPENAI_API_KEY": "real-secret-value"}
    ) == ["OPENAI_API_KEY"]
    with tempfile.TemporaryDirectory() as directory:
        temporary_root = Path(directory)
        paths = write_delivery_acceptance(acceptance, temporary_root)
        assert Path(paths["json"]).is_file()
        assert Path(paths["markdown"]).is_file()
        request_path = temporary_root / "mission_request.txt"
        decision_path = temporary_root / "design_decision.json"
        request_path.write_text("设计一颗卫星。", encoding="utf-8-sig")
        decision_path.write_text("{}", encoding="utf-8-sig")
        assert read_user_text(request_path) == "设计一颗卫星。"
        assert read_user_json(decision_path) == {}
    print("SANDBOX DELIVERY TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
