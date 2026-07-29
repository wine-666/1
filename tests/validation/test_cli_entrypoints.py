import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def run(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *arguments],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def main() -> int:
    design_help = run("main.py", "--help")
    assert design_help.returncode == 0, design_help.stderr
    assert "profile" in design_help.stdout
    assert "requirements" in design_help.stdout
    assert "agent" in design_help.stdout

    command_list = run("scripts/cli.py", "--list")
    assert command_list.returncode == 0, command_list.stderr
    assert "design-profile" in command_list.stdout
    assert "validate-tests" in command_list.stdout
    assert "release-package" in command_list.stdout
    assert "sandbox-init" in command_list.stdout
    assert "sandbox-validate" in command_list.stdout
    assert "sandbox-design" in command_list.stdout
    assert "design-interactive" in command_list.stdout
    assert "review-design" in command_list.stdout

    test_command = run(
        "scripts/cli.py",
        "--show-command",
        "validate-tests",
        "quick",
        "--allow-pending-rebaseline",
    )
    assert test_command.returncode == 0, test_command.stderr
    assert "run_tests.py" in test_command.stdout
    assert "quick" in test_command.stdout

    design_command = run(
        "scripts/cli.py",
        "--show-command",
        "design-profile",
        "lunar_orbiter",
    )
    assert design_command.returncode == 0, design_command.stderr
    assert "main.py" in design_command.stdout
    assert "profile" in design_command.stdout
    assert "lunar_orbiter" in design_command.stdout

    request_command = run(
        "scripts/cli.py",
        "--show-command",
        "design-interactive",
        "--request-file",
        "requests/mission_request.txt",
    )
    assert request_command.returncode == 0, request_command.stderr
    assert "main.py" in request_command.stdout
    assert "--request-file" in request_command.stdout

    review_command = run(
        "scripts/cli.py",
        "--show-command",
        "review-design",
        "--state",
        "tasks/example/outputs/state/design_state.json",
    )
    assert review_command.returncode == 0, review_command.stderr
    assert "review_design_with_model.py" in review_command.stdout

    guided_command = run(
        "scripts/cli.py",
        "--show-command",
        "sandbox-design",
        "--accept-defaults",
    )
    assert guided_command.returncode == 0, guided_command.stderr
    assert "guided_design.py" in guided_command.stdout
    assert "--accept-defaults" in guided_command.stdout

    print("CLI ENTRYPOINT TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
