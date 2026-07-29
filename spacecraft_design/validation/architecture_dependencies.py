import argparse
import ast
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


PRODUCTION_PACKAGE = "spacecraft_design"
FORBIDDEN_PRODUCTION_ROOTS = {"scripts", "tasks", "tests"}
TASK_SPECIFIC_MARKERS = {
    "large_earth_observation",
    "lunar_12u",
    "leo_communications",
    "stage_test",
    "task_benchmark",
}


@dataclass(frozen=True)
class DependencyViolation:
    rule_id: str
    source_path: str
    line: int
    imported_module: str
    message: str


class ArchitectureDependencyValidator:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root.resolve()
        self.package_root = self.project_root / PRODUCTION_PACKAGE
        self.legacy_root_modules = self._legacy_root_modules()

    def validate(self) -> list[DependencyViolation]:
        violations: list[DependencyViolation] = []
        for path in self._production_files():
            relative_path = path.relative_to(self.project_root).as_posix()
            try:
                tree = ast.parse(
                    path.read_text(encoding="utf-8"),
                    filename=relative_path,
                )
            except (SyntaxError, UnicodeError) as error:
                violations.append(
                    DependencyViolation(
                        rule_id="python_source_parse",
                        source_path=relative_path,
                        line=int(getattr(error, "lineno", 0) or 0),
                        imported_module="",
                        message=f"Production source cannot be parsed: {error}",
                    )
                )
                continue
            for line, imported_module in self._imports(path, tree):
                violations.extend(
                    self._check_import(relative_path, line, imported_module)
                )
        return sorted(
            violations,
            key=lambda item: (
                item.source_path,
                item.line,
                item.rule_id,
                item.imported_module,
            ),
        )

    def report(self) -> dict[str, object]:
        violations = self.validate()
        return {
            "status": "pass" if not violations else "fail",
            "production_file_count": len(list(self._production_files())),
            "violation_count": len(violations),
            "violations": [asdict(item) for item in violations],
        }

    def _production_files(self) -> Iterable[Path]:
        if self.package_root.is_dir():
            yield from sorted(self.package_root.rglob("*.py"))
        main_path = self.project_root / "main.py"
        if main_path.is_file():
            yield main_path

    def _legacy_root_modules(self) -> set[str]:
        if not self.package_root.is_dir():
            return set()
        return {
            path.stem
            for path in self.package_root.rglob("*.py")
            if path.stem != "__init__"
        }

    def _imports(
        self, source_path: Path, tree: ast.AST
    ) -> Iterable[tuple[int, str]]:
        source_module = self._source_module(source_path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    yield node.lineno, alias.name
            elif isinstance(node, ast.ImportFrom):
                yield node.lineno, self._resolve_from_import(
                    source_module,
                    node.module,
                    node.level,
                )

    def _source_module(self, source_path: Path) -> str:
        relative = source_path.relative_to(self.project_root)
        parts = list(relative.with_suffix("").parts)
        return ".".join(parts)

    @staticmethod
    def _resolve_from_import(
        source_module: str,
        imported_module: str | None,
        level: int,
    ) -> str:
        if level == 0:
            return imported_module or ""
        package_parts = source_module.split(".")[:-1]
        retained = package_parts[: max(0, len(package_parts) - level + 1)]
        if imported_module:
            retained.extend(imported_module.split("."))
        return ".".join(retained)

    def _check_import(
        self,
        source_path: str,
        line: int,
        imported_module: str,
    ) -> list[DependencyViolation]:
        if not imported_module:
            return []
        source_parts = Path(source_path).parts
        imported_parts = imported_module.split(".")
        imported_root = imported_parts[0]
        violations: list[DependencyViolation] = []

        def add(rule_id: str, message: str) -> None:
            violations.append(
                DependencyViolation(
                    rule_id=rule_id,
                    source_path=source_path,
                    line=line,
                    imported_module=imported_module,
                    message=message,
                )
            )

        if imported_root in self.legacy_root_modules:
            add(
                "legacy_root_import",
                "Production imports must use the spacecraft_design package namespace.",
            )

        if imported_root in FORBIDDEN_PRODUCTION_ROOTS:
            add(
                "production_reverse_dependency",
                "Reusable implementation must not depend on scripts, tasks, or tests.",
            )

        source_layer = (
            source_parts[1]
            if len(source_parts) > 2 and source_parts[0] == PRODUCTION_PACKAGE
            else None
        )
        target_layer = (
            imported_parts[1]
            if len(imported_parts) > 1
            and imported_parts[0] == PRODUCTION_PACKAGE
            else None
        )
        if source_layer == "engineering" and target_layer == "missions":
            add(
                "engineering_mission_dependency",
                "Mission-independent engineering models must not import mission composition.",
            )
        if source_layer == "gates" and imported_root == "tasks":
            add(
                "gate_task_dependency",
                "Reusable gates must not import task artifacts.",
            )

        normalized_import = imported_module.lower()
        if any(marker in normalized_import for marker in TASK_SPECIFIC_MARKERS):
            add(
                "task_specific_dependency",
                "Reusable implementation must not import mission-instance modules.",
            )
        return violations


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate one-way package dependency boundaries."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    args = parser.parse_args()
    report = ArchitectureDependencyValidator(args.root).report()
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
