"""
Generate Changelog for Agent Updates
Creates detailed version diff from v1 to v2
"""

import sys
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))

from utils import get_timestamp, logger

try:
    from deepdiff import DeepDiff
    HAS_DEEPDIFF = True
except ImportError:
    HAS_DEEPDIFF = False
    logger.warning("deepdiff not installed, using basic diff")


def generate_changelog(
    v1_data: Dict[str, Any],
    v2_data: Dict[str, Any],
    changes_list: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate a detailed changelog from v1 to v2
    
    Args:
        v1_data: Original v1 account memo
        v2_data: Updated v2 account memo
        changes_list: Optional pre-computed list of changes
    
    Returns:
        Changelog dictionary
    """
    logger.info("Generating changelog")
    
    account_id = v2_data.get("account_id", v1_data.get("account_id", "unknown"))
    company_name = v2_data.get("company_name", v1_data.get("company_name", "Unknown"))
    
    changelog = {
        "account_id": account_id,
        "company_name": company_name,
        "version_change": "v1 → v2",
        "generated_at": get_timestamp(),
        "summary": {
            "total_changes": 0,
            "fields_added": 0,
            "fields_modified": 0,
            "fields_removed": 0,
            "questions_resolved": 0
        },
        "changes": [],
        "resolved_questions": [],
        "remaining_questions": v2_data.get("questions_or_unknowns", []),
        "impact_assessment": ""
    }
    
    # Use provided changes list or compute differences
    if changes_list:
        changelog["changes"] = changes_list
    else:
        changelog["changes"] = _compute_changes(v1_data, v2_data)
    
    # Update summary statistics
    for change in changelog["changes"]:
        change_type = change.get("change_type", "modified")
        if change_type == "added":
            changelog["summary"]["fields_added"] += 1
        elif change_type == "modified":
            changelog["summary"]["fields_modified"] += 1
        elif change_type == "removed":
            changelog["summary"]["fields_removed"] += 1
    
    changelog["summary"]["total_changes"] = len(changelog["changes"])
    
    # Identify resolved questions
    v1_questions = set(v1_data.get("questions_or_unknowns", []))
    v2_questions = set(v2_data.get("questions_or_unknowns", []))
    resolved = v1_questions - v2_questions
    
    changelog["resolved_questions"] = list(resolved)
    changelog["summary"]["questions_resolved"] = len(resolved)
    
    # Generate impact assessment
    changelog["impact_assessment"] = _assess_impact(changelog["changes"])
    
    # Add human-readable summary
    changelog["human_summary"] = _generate_human_summary(changelog)
    
    logger.info(f"✓ Generated changelog: {changelog['summary']['total_changes']} changes")
    
    return changelog


def _compute_changes(v1_data: Dict[str, Any], v2_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Compute the list of changes between v1 and v2"""
    
    if HAS_DEEPDIFF:
        return _compute_changes_deepdiff(v1_data, v2_data)
    else:
        return _compute_changes_basic(v1_data, v2_data)


def _compute_changes_deepdiff(v1_data: Dict[str, Any], v2_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Use DeepDiff library for detailed comparison"""
    
    # Exclude metadata from comparison
    v1_clean = {k: v for k, v in v1_data.items() if k != "_metadata"}
    v2_clean = {k: v for k, v in v2_data.items() if k != "_metadata"}
    
    diff = DeepDiff(v1_clean, v2_clean, ignore_order=True, verbose_level=2)
    
    changes = []
    
    # Handle added items
    if "dictionary_item_added" in diff:
        for path in diff["dictionary_item_added"]:
            field = _clean_path(path)
            value = _get_value_from_path(v2_data, field)
            changes.append({
                "field": field,
                "old_value": None,
                "new_value": value,
                "change_type": "added",
                "reason": "Added during onboarding"
            })
    
    # Handle removed items
    if "dictionary_item_removed" in diff:
        for path in diff["dictionary_item_removed"]:
            field = _clean_path(path)
            value = _get_value_from_path(v1_data, field)
            changes.append({
                "field": field,
                "old_value": value,
                "new_value": None,
                "change_type": "removed",
                "reason": "Removed during onboarding"
            })
    
    # Handle changed values
    if "values_changed" in diff:
        for path, change_detail in diff["values_changed"].items():
            field = _clean_path(path)
            changes.append({
                "field": field,
                "old_value": change_detail.get("old_value"),
                "new_value": change_detail.get("new_value"),
                "change_type": "modified",
                "reason": "Updated during onboarding"
            })
    
    return changes


def _compute_changes_basic(v1_data: Dict[str, Any], v2_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Basic change detection without DeepDiff"""
    
    changes = []
    
    # Get all keys from both versions
    all_keys = set(v1_data.keys()) | set(v2_data.keys())
    all_keys.discard("_metadata")
    
    for key in all_keys:
        v1_val = v1_data.get(key)
        v2_val = v2_data.get(key)
        
        if v1_val != v2_val:
            if v1_val is None:
                change_type = "added"
            elif v2_val is None:
                change_type = "removed"
            else:
                change_type = "modified"
            
            changes.append({
                "field": key,
                "old_value": v1_val,
                "new_value": v2_val,
                "change_type": change_type,
                "reason": "Updated during onboarding"
            })
    
    return changes


def _clean_path(path: str) -> str:
    """Clean DeepDiff path format to simple dot notation"""
    # Remove root[] and convert to dot notation
    path = path.replace("root", "").replace("[", ".").replace("]", "").replace("'", "")
    # Clean up dots
    while ".." in path:
        path = path.replace("..", ".")
    return path.strip(".")


def _get_value_from_path(data: Dict[str, Any], path: str) -> Any:
    """Get value from nested dictionary using dot notation path"""
    keys = path.split(".")
    value = data
    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
        else:
            return None
    return value


def _assess_impact(changes: List[Dict[str, Any]]) -> str:
    """Assess the impact level of changes"""
    
    if not changes:
        return "No changes - v2 is identical to v1"
    
    high_impact_fields = [
        "emergency_routing_rules",
        "business_hours",
        "emergency_definition",
        "call_transfer_rules"
    ]
    
    medium_impact_fields = [
        "non_emergency_routing_rules",
        "services_supported",
        "integration_constraints"
    ]
    
    high_impact_count = sum(1 for c in changes if any(h in c["field"] for h in high_impact_fields))
    medium_impact_count = sum(1 for c in changes if any(m in c["field"] for m in medium_impact_fields))
    
    if high_impact_count > 0:
        return f"HIGH - {high_impact_count} critical field(s) changed. Agent behavior will significantly change. Review and test required."
    elif medium_impact_count > 0:
        return f"MEDIUM - {medium_impact_count} important field(s) changed. Agent behavior moderately affected. Review recommended."
    else:
        return f"LOW - {len(changes)} minor field(s) changed. Minimal impact on agent behavior."


def _generate_human_summary(changelog: Dict[str, Any]) -> str:
    """Generate human-readable summary of changes"""
    
    summary_parts = []
    
    total = changelog["summary"]["total_changes"]
    added = changelog["summary"]["fields_added"]
    modified = changelog["summary"]["fields_modified"]
    removed = changelog["summary"]["fields_removed"]
    resolved = changelog["summary"]["questions_resolved"]
    
    if total == 0:
        return "No changes between v1 and v2. Onboarding confirmed existing information."
    
    summary_parts.append(f"Updated agent configuration with {total} change(s):")
    
    if added > 0:
        summary_parts.append(f"  • Added {added} new field(s)")
    if modified > 0:
        summary_parts.append(f"  • Modified {modified} existing field(s)")
    if removed > 0:
        summary_parts.append(f"  • Removed {removed} field(s)")
    
    if resolved > 0:
        summary_parts.append(f"  • Resolved {resolved} question(s) from demo")
    
    remaining = len(changelog.get("remaining_questions", []))
    if remaining > 0:
        summary_parts.append(f"  • {remaining} question(s) still need clarification")
    else:
        summary_parts.append(f"  • All questions resolved - agent fully configured!")
    
    return "\n".join(summary_parts)


def format_changelog_markdown(changelog: Dict[str, Any]) -> str:
    """
    Format changelog as Markdown for easy reading
    
    Args:
        changelog: Changelog dictionary
    
    Returns:
        Markdown formatted string
    """
    
    md_lines = []
    
    # Header
    md_lines.append(f"# Changelog: {changelog['company_name']}")
    md_lines.append(f"**Version Change:** {changelog['version_change']}")
    md_lines.append(f"**Generated:** {changelog['generated_at']}")
    md_lines.append("")
    
    # Summary
    md_lines.append("## Summary")
    md_lines.append(f"- **Total Changes:** {changelog['summary']['total_changes']}")
    md_lines.append(f"- **Fields Added:** {changelog['summary']['fields_added']}")
    md_lines.append(f"- **Fields Modified:** {changelog['summary']['fields_modified']}")
    md_lines.append(f"- **Fields Removed:** {changelog['summary']['fields_removed']}")
    md_lines.append(f"- **Questions Resolved:** {changelog['summary']['questions_resolved']}")
    md_lines.append("")
    
    # Impact
    md_lines.append("## Impact Assessment")
    md_lines.append(changelog['impact_assessment'])
    md_lines.append("")
    
    # Human summary
    md_lines.append("## What Changed")
    md_lines.append(changelog.get('human_summary', ''))
    md_lines.append("")
    
    # Detailed changes
    if changelog['changes']:
        md_lines.append("## Detailed Changes")
        md_lines.append("")
        
        for change in changelog['changes']:
            change_type = change['change_type']
            icon = "🟢" if change_type == "added" else "🟡" if change_type == "modified" else "🔴"
            
            md_lines.append(f"### {icon} {change['field']}")
            md_lines.append(f"**Change Type:** {change_type.upper()}")
            
            if change['old_value'] is not None:
                md_lines.append(f"**Old Value:** `{_format_value(change['old_value'])}`")
            if change['new_value'] is not None:
                md_lines.append(f"**New Value:** `{_format_value(change['new_value'])}`")
            
            md_lines.append(f"**Reason:** {change.get('reason', 'N/A')}")
            md_lines.append("")
    
    # Resolved questions
    if changelog['resolved_questions']:
        md_lines.append("## ✅ Resolved Questions")
        for question in changelog['resolved_questions']:
            md_lines.append(f"- {question}")
        md_lines.append("")
    
    # Remaining questions
    if changelog['remaining_questions']:
        md_lines.append("## ⚠️ Remaining Questions")
        for question in changelog['remaining_questions']:
            md_lines.append(f"- {question}")
        md_lines.append("")
    
    return "\n".join(md_lines)


def _format_value(value: Any) -> str:
    """Format a value for display"""
    if value is None:
        return "null"
    elif isinstance(value, (dict, list)):
        import json
        return json.dumps(value, indent=2)
    else:
        return str(value)


if __name__ == "__main__":
    # Test changelog generation
    import json
    from utils import console
    
    v1 = {
        "company_name": "Test Fire Co",
        "services_supported": ["fire_alarm"],
        "business_hours": None,
        "questions_or_unknowns": ["Business hours not specified", "Timezone unknown"]
    }
    
    v2 = {
        "company_name": "Test Fire Co",
        "services_supported": ["fire_alarm", "sprinkler"],
        "business_hours": {
            "timezone": "America/New_York",
            "schedule": {"monday": {"open": "08:00", "close": "17:00"}}
        },
        "questions_or_unknowns": []
    }
    
    changelog = generate_changelog(v1, v2)
    
    console.print("\n[bold]Test Changelog:[/bold]\n")
    console.print(json.dumps(changelog, indent=2))
    
    console.print("\n[bold]Markdown Format:[/bold]\n")
    md = format_changelog_markdown(changelog)
    console.print(md)
