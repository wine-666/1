SOURCE_PRIORITY = {
    "project_config": "P0",
    "standard": "P1",
    "handbook": "P1",
    "handbook_chapter": "P1",
    "textbook": "P1",
    "technical_memorandum": "P1",
    "recommended_standard": "P1",
    "mission_handbook": "P2",
    "practice_guide": "P1",
    "guide": "P2",
    "paper": "P2",
    "method_paper": "P2",
    "informational_report": "P2",
    "design_report": "P3",
    "vendor_datasheet": "P3",
    "web": "P4",
    "model_prior": "P5",
    "reference": "P1",
}


def priority_for_doc_type(doc_type: str) -> str:
    return SOURCE_PRIORITY.get(doc_type, "P5")


def attach_source_policy(result: dict) -> dict:
    enriched = dict(result)
    enriched["source_priority"] = priority_for_doc_type(result.get("doc_type", "reference"))
    enriched["use_policy"] = use_policy_for_doc_type(result.get("doc_type", "reference"))
    return enriched


def use_policy_for_doc_type(doc_type: str) -> str:
    if doc_type in {
        "standard",
        "recommended_standard",
        "handbook",
        "handbook_chapter",
        "technical_memorandum",
        "guide",
        "practice_guide",
    }:
        return "constraint_evidence"
    if doc_type in {"paper", "method_paper", "informational_report", "textbook"}:
        return "method_reference"
    if doc_type in {"design_report", "mission_handbook"}:
        return "case_reference_do_not_copy"
    if doc_type == "web":
        return "fresh_context_verify_before_use"
    return "background_reference"
