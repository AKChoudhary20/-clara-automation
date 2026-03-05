"""
Generate Retell Agent Specification
Creates complete agent configuration from account memo
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent))

from scripts.utils import (
    logger, console, load_json, save_json, get_timestamp
)
from templates.prompt_templates import generate_system_prompt


def generate_agent_spec(account_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate complete Retell agent specification
    
    Args:
        account_data: Account memo JSON
    
    Returns:
        Agent specification dictionary
    """
    logger.info(f"Generating agent spec for: {account_data.get('company_name')}")
    
    company_name = account_data.get("company_name", "Unknown Company")
    account_id = account_data.get("account_id", "unknown")
    version = account_data.get("_metadata", {}).get("version", "v1")
    
    # Generate the system prompt
    system_prompt = generate_system_prompt(account_data)
    
    # Extract business hours for time-based routing
    business_hours = account_data.get("business_hours")
    timezone = None
    schedule = None
    
    if business_hours:
        timezone = business_hours.get("timezone")
        schedule = business_hours.get("schedule")
    
    # Extract transfer rules
    call_transfer = account_data.get("call_transfer_rules", {})
    emergency_routing = account_data.get("emergency_routing_rules", {})
    
    transfer_timeout = call_transfer.get("timeout_seconds")
    if not transfer_timeout:
        transfer_timeout = emergency_routing.get("timeout_seconds", 60)
    
    # Build agent spec
    agent_spec = {
        "agent_name": f"Clara - {company_name}",
        "agent_id": f"clara_{account_id}_{version}",
        "version": version,
        "created_at": get_timestamp(),
        
        # Account reference
        "account_id": account_id,
        "company_name": company_name,
        
        # Voice configuration
        "voice_config": {
            "voice_id": "friendly-professional-female",
            "speed": 1.0,
            "temperature": 0.7,
            "style": "Friendly, professional receptionist"
        },
        
        # The main system prompt
        "system_prompt": system_prompt,
        
        # Business context
        "business_context": {
            "services": account_data.get("services_supported", []),
            "emergency_definition": account_data.get("emergency_definition", []),
            "office_address": account_data.get("office_address"),
            "integration_constraints": account_data.get("integration_constraints", [])
        },
        
        # Time-based routing
        "time_routing": {
            "timezone": timezone,
            "business_hours": schedule,
            "use_time_based_flow": bool(timezone and schedule)
        },
        
        # Call transfer configuration
        "transfer_config": {
            "enabled": True,
            "timeout_seconds": transfer_timeout,
            "max_retries": call_transfer.get("retry_attempts", 2),
            
            "emergency_transfer": {
                "enabled": bool(emergency_routing),
                "target": emergency_routing.get("primary_contact"),
                "fallback_target": emergency_routing.get("fallback_contact"),
                "description": emergency_routing.get("description", "")
            },
            
            "business_hours_transfer": {
                "enabled": True,
                "description": account_data.get("office_hours_flow_summary", "")
            },
            
            "failure_protocol": {
                "take_message": True,
                "promise_callback": True,
                "callback_timeframe": "within a few minutes for emergencies, next business day for routine calls"
            }
        },
        
        # Call handling protocols
        "protocols": {
            "greeting_protocol": "BUSINESS_HOURS or AFTER_HOURS based on time",
            "information_collection": "Always collect: name, phone, description",
            "emergency_protocol": "Immediate transfer after collecting: name, phone, address, issue",
            "non_emergency_protocol": "Collect details, confirm callback",
            "closing_protocol": "Ask 'anything else', thank caller, end warmly"
        },
        
        # Conversation guidelines
        "conversation_guidelines": {
            "max_questions_before_action": 3,
            "repeat_back_phone_numbers": True,
            "confirm_critical_info": True,
            "empathetic_responses": True,
            "avoid_technical_jargon": True,
            "never_mention": ["functions", "tools", "AI", "system", "database"]
        },
        
        # Data collection schema
        "data_collection": {
            "required_fields": {
                "caller_name": "string",
                "caller_phone": "string",
                "call_purpose": "string"
            },
            "emergency_fields": {
                "service_address": "string",
                "emergency_type": "string",
                "safety_concerns": "string"
            },
            "optional_fields": {
                "best_callback_time": "string",
                "preferred_contact_method": "string"
            }
        },
        
        # Integration points (for future use)
        "integrations": {
            "crm_system": "ServiceTrade",
            "calendar_system": None,
            "dispatch_system": None,
            "constraints": account_data.get("integration_constraints", [])
        },
        
        # Quality and safety
        "safety_rules": [
            "Never collect payment information",
            "Never collect social security numbers",
            "Never provide medical advice",
            "Direct life-threatening emergencies to 911 first",
            "Never make unauthorized service commitments"
        ],
        
        # Metadata
        "_metadata": {
            "generated_at": get_timestamp(),
            "generated_from_account_version": account_data.get("_metadata", {}).get("version", "v1"),
            "questions_remaining": account_data.get("questions_or_unknowns", []),
            "notes": account_data.get("notes", "")
        }
    }
    
    logger.info(f"✓ Generated agent spec version {version}")
    
    return agent_spec


def validate_agent_spec(spec: Dict[str, Any]) -> bool:
    """
    Validate that agent spec has all required fields
    
    Returns:
        True if valid, raises exception if not
    """
    required_top_level = [
        "agent_name", "agent_id", "version", "system_prompt",
        "voice_config", "transfer_config", "protocols"
    ]
    
    for field in required_top_level:
        if field not in spec:
            raise ValueError(f"Missing required field: {field}")
    
    # Validate system prompt is not empty
    if not spec["system_prompt"] or len(spec["system_prompt"]) < 100:
        raise ValueError("System prompt is too short or empty")
    
    # Validate business context
    if "business_context" not in spec or not spec["business_context"].get("services"):
        logger.warning("No services specified in business context")
    
    logger.info("✓ Agent spec validation passed")
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Generate Retell agent specification from account memo"
    )
    parser.add_argument(
        "--account",
        required=True,
        help="Path to account memo JSON file"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to output agent spec JSON file"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate the generated spec"
    )
    
    args = parser.parse_args()
    
    # Display header
    console.print("\n[bold cyan]═══ Clara Automation - Agent Spec Generator ═══[/bold cyan]\n")
    console.print(f"Account Memo: {args.account}")
    console.print(f"Output: {args.output}\n")
    
    try:
        # Load account data
        console.print("[yellow]Loading account memo...[/yellow]")
        account_data = load_json(args.account)
        logger.info(f"Loaded account: {account_data.get('company_name')}")
        
        # Generate agent spec
        console.print("[yellow]Generating agent specification...[/yellow]")
        agent_spec = generate_agent_spec(account_data)
        
        # Validate if requested
        if args.validate:
            console.print("[yellow]Validating agent spec...[/yellow]")
            validate_agent_spec(agent_spec)
        
        # Save output
        console.print("[yellow]Saving agent spec...[/yellow]")
        save_json(agent_spec, args.output)
        
        # Display summary
        console.print("\n[bold green]✓ Agent Spec Generated![/bold green]\n")
        console.print(f"Agent Name: [cyan]{agent_spec['agent_name']}[/cyan]")
        console.print(f"Version: [cyan]{agent_spec['version']}[/cyan]")
        console.print(f"Prompt Length: {len(agent_spec['system_prompt'])} characters")
        console.print(f"Services: {len(agent_spec['business_context']['services'])}")
        console.print(f"Transfer Enabled: {agent_spec['transfer_config']['enabled']}")
        
        if agent_spec['_metadata'].get('questions_remaining'):
            questions = agent_spec['_metadata']['questions_remaining']
            console.print(f"\n[yellow]⚠ Remaining Questions: {len(questions)}[/yellow]")
            for q in questions[:3]:
                console.print(f"  • {q}")
            if len(questions) > 3:
                console.print(f"  ... and {len(questions) - 3} more")
        
        console.print(f"\n[dim]Output saved to: {args.output}[/dim]\n")
        
    except Exception as e:
        console.print(f"\n[bold red]✗ Generation Failed:[/bold red] {e}\n")
        import traceback
        if logger.level == logging.DEBUG:
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    import logging
    main()
