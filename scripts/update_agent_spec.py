"""
Update Agent Specification from Onboarding Data
Takes v1 agent and updates it to v2 based on onboarding call/form
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent))

from scripts.utils import (
    logger, console, load_json, save_json, load_text,
    merge_dicts, get_timestamp, llm_client, extract_json_from_text
)
from scripts.generate_agent_spec import generate_agent_spec
from scripts.generate_changelog import generate_changelog


# System prompt for onboarding extraction
ONBOARDING_EXTRACTION_PROMPT = """You are an expert data extraction system for Clara Answers.

Your task is to extract UPDATES and CLARIFICATIONS from an onboarding call or form submission.

CONTEXT:
- A preliminary agent (v1) was already created from a demo call
- The onboarding process fills in missing details and corrects assumptions
- You need to extract ONLY the new or changed information

CRITICAL RULES:
1. Extract ONLY information that is NEW or DIFFERENT from what might have been in the demo
2. Focus on CONCRETE details: exact hours, specific phone numbers, confirmed protocols
3. Flag any information that CONTRADICTS or OVERRIDES previous assumptions
4. Leave fields empty if not mentioned in onboarding

COMMON ONBOARDING CLARIFICATIONS:
- Exact business hours and timezone
- Specific emergency routing phone numbers
- After-hours escalation procedures
- Transfer timeout settings
- Integration constraints (e.g., "never create sprinkler jobs in ServiceTrade")
- Confirmed emergency definitions
- Fallback protocols

OUTPUT FORMAT:
Return ONLY valid JSON with the same schema as account_memo.json, but include ONLY fields that are:
1. Newly provided
2. Explicitly changed/corrected
3. Explicitly confirmed

If a field is not mentioned in the onboarding, omit it entirely.

Example:
If onboarding says: "We're open Monday through Friday, 8 AM to 5 PM Eastern Time, and all sprinkler emergencies should call dispatch at 555-0100"

Good output:
{
  "business_hours": {
    "timezone": "America/New_York",
    "schedule": {
      "monday": {"open": "08:00", "close": "17:00"},
      "tuesday": {"open": "08:00", "close": "17:00"},
      "wednesday": {"open": "08:00", "close": "17:00"},
      "thursday": {"open": "08:00", "close": "17:00"},
      "friday": {"open": "08:00", "close": "17:00"}
    }
  },
  "emergency_routing_rules": {
    "description": "Transfer sprinkler emergencies to dispatch",
    "primary_contact": "+1-555-0100",
    "timeout_seconds": 60
  }
}

Bad output (including unchanged fields):
{
  "company_name": "ACME Fire",  // NOT mentioned in onboarding, don't include
  "services_supported": [...],  // NOT changed, don't include
  ...
}

Return ONLY the JSON, no additional text."""


def extract_onboarding_updates(onboarding_text: str, v1_account_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract updates from onboarding call/form
    
    Args:
        onboarding_text: Onboarding transcript or form data
        v1_account_data: The v1 account memo for context
    
    Returns:
        Dictionary of updates/changes only
    """
    logger.info(f"Extracting onboarding updates ({len(onboarding_text)} chars)")
    
    # Prepare context about v1
    v1_summary = {
        "company_name": v1_account_data.get("company_name"),
        "services": v1_account_data.get("services_supported"),
        "has_business_hours": bool(v1_account_data.get("business_hours")),
        "has_emergency_routing": bool(v1_account_data.get("emergency_routing_rules")),
        "unknowns": v1_account_data.get("questions_or_unknowns", [])
    }
    
    user_prompt = f"""Extract updates from this onboarding session.

=== V1 CONTEXT (for reference) ===
Company: {v1_summary['company_name']}
Services: {', '.join(v1_summary['services'])}
Has business hours: {v1_summary['has_business_hours']}
Has emergency routing: {v1_summary['has_emergency_routing']}
Open questions from demo: {', '.join(v1_summary['unknowns'][:5])}

=== ONBOARDING DATA ===
{onboarding_text}

Extract ONLY the new or updated information as JSON. Omit any fields not mentioned in the onboarding data."""

    try:
        response = llm_client.call(
            system_prompt=ONBOARDING_EXTRACTION_PROMPT,
            user_prompt=user_prompt,
            response_format="json"
        )
        
        updates = extract_json_from_text(response)
        
        if not updates:
            logger.warning("No updates extracted from onboarding")
            return {}
        
        logger.info(f"✓ Extracted {len(updates)} field updates")
        return updates
        
    except Exception as e:
        logger.error(f"Onboarding extraction failed: {e}")
        raise


def apply_updates(v1_data: Dict[str, Any], updates: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Apply updates to v1 data and track changes
    
    Args:
        v1_data: Original v1 account memo
        updates: Updates from onboarding
    
    Returns:
        Tuple of (v2_data, list_of_changes)
    """
    logger.info("Applying updates to v1 data")
    
    # Start with v1 data
    v2_data = v1_data.copy()
    changes = []
    
    # Track changes as we merge
    def track_changes(path: str, old_value: Any, new_value: Any, reason: str):
        if old_value != new_value:
            changes.append({
                "field": path,
                "old_value": old_value,
                "new_value": new_value,
                "change_type": _classify_change(old_value, new_value),
                "reason": reason
            })
    
    # Apply updates field by field
    for key, new_value in updates.items():
        if key in ["_metadata", "account_id"]:
            continue  # Skip metadata fields
        
        old_value = v2_data.get(key)
        
        if isinstance(new_value, dict) and isinstance(old_value, dict):
            # Merge nested dictionaries
            merged = merge_dicts(old_value, new_value)
            if merged != old_value:
                track_changes(key, old_value, merged, "Updated from onboarding")
                v2_data[key] = merged
        else:
            # Direct replacement
            if new_value is not None and new_value != old_value:
                track_changes(key, old_value, new_value, "Set from onboarding")
                v2_data[key] = new_value
    
    # Update metadata
    v2_data["_metadata"] = {
        "extracted_at": get_timestamp(),
        "stage": "onboarding",
        "version": "v2",
        "updated_from_v1": True,
        "update_timestamp": get_timestamp(),
        "changes_count": len(changes)
    }
    
    # Clear out resolved questions
    if changes and v2_data.get("questions_or_unknowns"):
        # Remove questions that have been answered
        resolved_fields = {change["field"].split(".")[0] for change in changes}
        v2_data["questions_or_unknowns"] = [
            q for q in v2_data["questions_or_unknowns"]
            if not any(field in q.lower() for field in resolved_fields)
        ]
    
    logger.info(f"✓ Applied {len(changes)} changes")
    
    return v2_data, changes


def _classify_change(old_value: Any, new_value: Any) -> str:
    """Classify the type of change"""
    if old_value is None:
        return "added"
    elif new_value is None:
        return "removed"
    else:
        return "modified"


def main():
    parser = argparse.ArgumentParser(
        description="Update agent from v1 to v2 using onboarding data"
    )
    parser.add_argument(
        "--account-id",
        required=True,
        help="Account ID to update"
    )
    parser.add_argument(
        "--onboarding-input",
        required=True,
        help="Path to onboarding transcript or form data (.txt or .json)"
    )
    parser.add_argument(
        "--v1-path",
        required=True,
        help="Path to v1 directory containing account_memo.json and agent_spec.json"
    )
    parser.add_argument(
        "--output-path",
        required=True,
        help="Path to v2 output directory"
    )
    
    args = parser.parse_args()
    
    # Display header
    console.print("\n[bold cyan]═══ Clara Automation - Agent Update (v1 → v2) ═══[/bold cyan]\n")
    console.print(f"Account ID: {args.account_id}")
    console.print(f"Onboarding Input: {args.onboarding_input}")
    console.print(f"v1 Path: {args.v1_path}")
    console.print(f"Output Path: {args.output_path}\n")
    
    try:
        # Load v1 data
        console.print("[yellow]Loading v1 account memo...[/yellow]")
        v1_memo_path = Path(args.v1_path) / "account_memo.json"
        v1_data = load_json(str(v1_memo_path))
        logger.info(f"Loaded v1 for: {v1_data.get('company_name')}")
        
        # Load onboarding data
        console.print("[yellow]Loading onboarding data...[/yellow]")
        onboarding_path = Path(args.onboarding_input)
        
        if onboarding_path.suffix == ".json":
            # Structured form data
            onboarding_data = load_json(str(onboarding_path))
            onboarding_text = json.dumps(onboarding_data, indent=2)
        else:
            # Transcript
            onboarding_text = load_text(str(onboarding_path))
        
        logger.info(f"Loaded onboarding data: {len(onboarding_text)} chars")
        
        # Extract updates
        console.print("[yellow]Extracting updates from onboarding...[/yellow]")
        updates = extract_onboarding_updates(onboarding_text, v1_data)
        
        if not updates:
            console.print("[yellow]⚠ No updates found in onboarding data[/yellow]")
            console.print("This might mean:")
            console.print("  • Onboarding only confirmed existing info")
            console.print("  • Extraction failed to find new details")
            console.print("  • Input format was unexpected")
            
        # Apply updates
        console.print("[yellow]Applying updates to create v2...[/yellow]")
        v2_data, changes = apply_updates(v1_data, updates)
        
        # Generate v2 agent spec
        console.print("[yellow]Generating v2 agent specification...[/yellow]")
        v2_agent_spec = generate_agent_spec(v2_data)
        
        # Generate changelog
        console.print("[yellow]Generating changelog...[/yellow]")
        changelog = generate_changelog(v1_data, v2_data, changes)
        
        # Save outputs
        console.print("[yellow]Saving v2 outputs...[/yellow]")
        output_dir = Path(args.output_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        save_json(v2_data, str(output_dir / "account_memo.json"))
        save_json(v2_agent_spec, str(output_dir / "agent_spec.json"))
        save_json(changelog, str(output_dir / "changelog.json"))
        
        # Display summary
        console.print("\n[bold green]✓ Update Complete! (v1 → v2)[/bold green]\n")
        console.print(f"Company: [cyan]{v2_data.get('company_name')}[/cyan]")
        console.print(f"Changes Applied: {len(changes)}")
        
        if changes:
            console.print(f"\n[cyan]Key Changes:[/cyan]")
            for change in changes[:5]:
                change_type = change['change_type']
                icon = "+" if change_type == "added" else "~" if change_type == "modified" else "-"
                console.print(f"  {icon} {change['field']}")
            if len(changes) > 5:
                console.print(f"  ... and {len(changes) - 5} more")
        
        remaining_questions = v2_data.get("questions_or_unknowns", [])
        if remaining_questions:
            console.print(f"\n[yellow]⚠ Still Unknown: {len(remaining_questions)}[/yellow]")
            for q in remaining_questions[:3]:
                console.print(f"  • {q}")
        else:
            console.print(f"\n[green]✓ All questions resolved![/green]")
        
        console.print(f"\n[dim]Outputs saved to: {args.output_path}[/dim]\n")
        
    except Exception as e:
        console.print(f"\n[bold red]✗ Update Failed:[/bold red] {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    import json
    main()
