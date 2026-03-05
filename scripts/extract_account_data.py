"""
Extract Account Data from Demo Call Transcripts
Generates v1 account memo JSON from demo call conversations
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))

from utils import (
    llm_client, logger, console, load_text, save_json,
    sanitize_account_id, extract_json_from_text, get_timestamp
)


# System prompt for account data extraction
EXTRACTION_SYSTEM_PROMPT = """You are an expert data extraction system for Clara Answers, an AI voice agent platform for service trade businesses.

Your task is to extract structured account information from demo call transcripts. These are exploratory conversations where clients describe their business needs.

CRITICAL RULES:
1. Extract ONLY information explicitly stated in the transcript
2. Do NOT invent or assume missing details
3. If information is unclear or missing, leave the field empty or add to "questions_or_unknowns"
4. Do NOT hallucinate business hours, phone numbers, or routing rules
5. Demo calls often have incomplete information - this is expected and acceptable

OUTPUT FORMAT:
Return ONLY valid JSON matching this schema:

{
  "company_name": "string (exact company name mentioned)",
  "business_hours": {
    "timezone": "string (only if explicitly mentioned, otherwise null)",
    "schedule": {
      "monday": {"open": "HH:MM", "close": "HH:MM"},
      ...only include days explicitly mentioned...
    }
  },
  "office_address": "string (if mentioned)",
  "services_supported": ["list of services mentioned"],
  "emergency_definition": ["list of what constitutes an emergency for this client"],
  "emergency_routing_rules": {
    "description": "how emergencies should be handled (textual description)",
    "primary_contact": "phone number or 'dispatch' or null",
    "fallback_contact": "phone number or null",
    "timeout_seconds": number or null
  },
  "non_emergency_routing_rules": {
    "description": "how non-emergencies should be handled"
  },
  "call_transfer_rules": {
    "description": "when and how to transfer calls"
  },
  "integration_constraints": ["list any ServiceTrade or system constraints mentioned"],
  "after_hours_flow_summary": "description of after-hours handling",
  "office_hours_flow_summary": "description of business hours handling",
  "questions_or_unknowns": ["list anything unclear or missing that needs clarification"],
  "notes": "any additional context or important points"
}

EXAMPLES OF GOOD EXTRACTION:

Transcript: "We're ABC Fire Protection. We do sprinkler and alarm work. If someone calls about a sprinkler leak, that's always an emergency."

Good extraction:
{
  "company_name": "ABC Fire Protection",
  "services_supported": ["fire_sprinkler", "fire_alarm"],
  "emergency_definition": ["sprinkler_leak"],
  "questions_or_unknowns": ["Business hours not specified", "After-hours routing not discussed", "Timezone not mentioned"]
}

Bad extraction (hallucinating):
{
  "company_name": "ABC Fire Protection",
  "business_hours": {"timezone": "America/New_York", ...},  // NOT mentioned!
  "emergency_routing_rules": {"primary_contact": "+1-555-0100", ...}  // NOT provided!
}

Remember: It's better to have incomplete data in v1 than to invent details. The onboarding call will fill in the gaps.
"""


def extract_account_data(transcript: str, stage: str = "demo") -> Dict[str, Any]:
    """
    Extract structured account data from transcript
    
    Args:
        transcript: Full text of the call transcript
        stage: "demo" or "onboarding" (affects handling of unknowns)
    
    Returns:
        Structured account data dictionary
    """
    logger.info(f"Extracting account data from {stage} transcript ({len(transcript)} chars)")
    
    user_prompt = f"""Extract account information from this {stage} call transcript.

=== TRANSCRIPT START ===
{transcript}
=== TRANSCRIPT END ===

Extract all explicitly mentioned information. For any missing details, add them to "questions_or_unknowns".

Return ONLY the JSON output, no additional text or explanation."""

    # Call LLM for extraction
    try:
        response = llm_client.call(
            system_prompt=EXTRACTION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_format="json"
        )
        
        # Extract JSON from response
        account_data = extract_json_from_text(response)
        
        if not account_data:
            raise Exception("Failed to extract valid JSON from LLM response")
        
        # Add metadata
        account_data["_metadata"] = {
            "extracted_at": get_timestamp(),
            "stage": stage,
            "version": "v1" if stage == "demo" else "v2",
            "transcript_length": len(transcript),
            "extraction_method": "llm"
        }
        
        # Generate account_id if we have company name
        if "company_name" in account_data and account_data["company_name"]:
            account_data["account_id"] = sanitize_account_id(account_data["company_name"])
        else:
            logger.warning("No company name extracted, using generic account_id")
            account_data["account_id"] = f"unknown_{get_timestamp()}"
        
        # Validate and clean up
        account_data = _validate_and_clean(account_data)
        
        logger.info(f"✓ Extracted data for: {account_data.get('company_name', 'Unknown')}")
        logger.info(f"  Account ID: {account_data['account_id']}")
        logger.info(f"  Services: {len(account_data.get('services_supported', []))}")
        logger.info(f"  Unknowns: {len(account_data.get('questions_or_unknowns', []))}")
        
        return account_data
        
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        raise


def _validate_and_clean(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate extracted data and ensure required fields exist
    Clean up any malformed data
    """
    # Ensure required top-level fields
    required_fields = [
        "account_id", "company_name", "services_supported",
        "emergency_definition", "questions_or_unknowns"
    ]
    
    for field in required_fields:
        if field not in data:
            if field in ["services_supported", "emergency_definition", "questions_or_unknowns"]:
                data[field] = []
            else:
                data[field] = None
    
    # Ensure questions_or_unknowns is a list
    if not isinstance(data.get("questions_or_unknowns"), list):
        data["questions_or_unknowns"] = []
    
    # Clean up business_hours if present but empty
    if "business_hours" in data:
        if not data["business_hours"] or not isinstance(data["business_hours"], dict):
            data["business_hours"] = None
        elif "schedule" in data["business_hours"]:
            if not data["business_hours"]["schedule"]:
                data["business_hours"] = None
    
    # Ensure routing rules have description field
    for rule_field in ["emergency_routing_rules", "non_emergency_routing_rules", "call_transfer_rules"]:
        if rule_field in data and isinstance(data[rule_field], dict):
            if "description" not in data[rule_field]:
                data[rule_field]["description"] = ""
    
    # Add standard fields if missing
    standard_fields = {
        "office_address": None,
        "integration_constraints": [],
        "after_hours_flow_summary": "",
        "office_hours_flow_summary": "",
        "notes": ""
    }
    
    for field, default_value in standard_fields.items():
        if field not in data:
            data[field] = default_value
    
    return data


def main():
    parser = argparse.ArgumentParser(
        description="Extract account data from demo call transcript"
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to transcript file (.txt)"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to output JSON file"
    )
    parser.add_argument(
        "--stage",
        default="demo",
        choices=["demo", "onboarding"],
        help="Call stage (demo or onboarding)"
    )
    
    args = parser.parse_args()
    
    # Display header
    console.print("\n[bold cyan]═══ Clara Automation - Account Data Extraction ═══[/bold cyan]\n")
    console.print(f"Input: {args.input}")
    console.print(f"Output: {args.output}")
    console.print(f"Stage: {args.stage}\n")
    
    try:
        # Load transcript
        console.print("[yellow]Loading transcript...[/yellow]")
        transcript = load_text(args.input)
        logger.info(f"Loaded transcript: {len(transcript)} characters")
        
        # Extract data
        console.print("[yellow]Extracting account data...[/yellow]")
        account_data = extract_account_data(transcript, stage=args.stage)
        
        # Save output
        console.print("[yellow]Saving output...[/yellow]")
        save_json(account_data, args.output)
        
        # Display summary
        console.print("\n[bold green]✓ Extraction Complete![/bold green]\n")
        console.print(f"Company: [cyan]{account_data.get('company_name')}[/cyan]")
        console.print(f"Account ID: [cyan]{account_data['account_id']}[/cyan]")
        console.print(f"Services: {', '.join(account_data.get('services_supported', []))}")
        
        if account_data.get("questions_or_unknowns"):
            console.print(f"\n[yellow]⚠ Unknowns ({len(account_data['questions_or_unknowns'])}):[/yellow]")
            for unknown in account_data["questions_or_unknowns"][:5]:
                console.print(f"  • {unknown}")
            if len(account_data["questions_or_unknowns"]) > 5:
                console.print(f"  ... and {len(account_data['questions_or_unknowns']) - 5} more")
        
        console.print(f"\n[dim]Output saved to: {args.output}[/dim]\n")
        
    except Exception as e:
        console.print(f"\n[bold red]✗ Extraction Failed:[/bold red] {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
