"""
Batch Process Demo and Onboarding Calls
Processes entire dataset at once
"""

import argparse
import sys
from pathlib import Path
from typing import List, Tuple, Dict, Any
import time

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent))

from scripts.utils import (
    logger, console, load_text, save_json,
    sanitize_account_id, ProgressTracker
)
from scripts.extract_account_data import extract_account_data
from scripts.generate_agent_spec import generate_agent_spec
from scripts.update_agent_spec import extract_onboarding_updates, apply_updates
from scripts.generate_changelog import generate_changelog, format_changelog_markdown


def find_matching_files(demo_dir: Path, onboarding_dir: Path) -> List[Tuple[str, Path, Path]]:
    """
    Find matching pairs of demo and onboarding files
    
    Returns:
        List of (account_id, demo_path, onboarding_path) tuples
    """
    logger.info("Scanning for demo and onboarding files...")
    
    demo_files = list(demo_dir.glob("*.txt"))
    onboarding_files = list(onboarding_dir.glob("*.txt"))
    
    # Also check for JSON files (form submissions)
    onboarding_files.extend(onboarding_dir.glob("*.json"))
    
    logger.info(f"Found {len(demo_files)} demo files")
    logger.info(f"Found {len(onboarding_files)} onboarding files")
    
    matches = []
    
    for demo_file in demo_files:
        # Extract base name (remove _demo suffix if present)
        base_name = demo_file.stem.replace("_demo", "").replace("-demo", "")
        account_id = sanitize_account_id(base_name)
        
        # Find matching onboarding file
        onboarding_file = None
        
        for ob_file in onboarding_files:
            ob_base = ob_file.stem.replace("_onboarding", "").replace("-onboarding", "")
            ob_account_id = sanitize_account_id(ob_base)
            
            if ob_account_id == account_id:
                onboarding_file = ob_file
                break
        
        matches.append((account_id, demo_file, onboarding_file))
    
    logger.info(f"Matched {sum(1 for _, _, ob in matches if ob)} complete pairs")
    logger.info(f"Found {sum(1 for _, _, ob in matches if not ob)} demo-only files")
    
    return matches


def process_demo(demo_file: Path, account_id: str, output_dir: Path) -> Dict[str, Any]:
    """
    Process a single demo call
    
    Returns:
        Processing result dictionary
    """
    result = {
        "account_id": account_id,
        "success": False,
        "stage": "demo",
        "error": None,
        "output_path": None
    }
    
    try:
        # Load transcript
        transcript = load_text(str(demo_file))
        
        # Extract account data
        account_data = extract_account_data(transcript, stage="demo")
        
        # Override account_id to match file naming
        account_data["account_id"] = account_id
        
        # Generate agent spec
        agent_spec = generate_agent_spec(account_data)
        
        # Save outputs
        v1_dir = output_dir / account_id / "v1"
        v1_dir.mkdir(parents=True, exist_ok=True)
        
        save_json(account_data, str(v1_dir / "account_memo.json"))
        save_json(agent_spec, str(v1_dir / "agent_spec.json"))
        
        result["success"] = True
        result["output_path"] = str(v1_dir)
        result["company_name"] = account_data.get("company_name")
        result["unknowns_count"] = len(account_data.get("questions_or_unknowns", []))
        
    except Exception as e:
        logger.error(f"Demo processing failed for {account_id}: {e}")
        result["error"] = str(e)
    
    return result


def process_onboarding(
    onboarding_file: Path,
    account_id: str,
    output_dir: Path
) -> Dict[str, Any]:
    """
    Process a single onboarding call/form
    
    Returns:
        Processing result dictionary
    """
    result = {
        "account_id": account_id,
        "success": False,
        "stage": "onboarding",
        "error": None,
        "output_path": None
    }
    
    try:
        # Load v1 data
        v1_dir = output_dir / account_id / "v1"
        v1_memo_path = v1_dir / "account_memo.json"
        
        if not v1_memo_path.exists():
            raise FileNotFoundError(f"v1 account memo not found for {account_id}")
        
        from scripts.utils import load_json
        v1_data = load_json(str(v1_memo_path))
        
        # Load onboarding input
        if onboarding_file.suffix == ".json":
            import json
            onboarding_data = load_json(str(onboarding_file))
            onboarding_text = json.dumps(onboarding_data, indent=2)
        else:
            onboarding_text = load_text(str(onboarding_file))
        
        # Extract updates
        updates = extract_onboarding_updates(onboarding_text, v1_data)
        
        # Apply updates
        v2_data, changes = apply_updates(v1_data, updates)
        
        # Generate v2 agent spec
        v2_agent_spec = generate_agent_spec(v2_data)
        
        # Generate changelog
        changelog = generate_changelog(v1_data, v2_data, changes)
        
        # Save outputs
        v2_dir = output_dir / account_id / "v2"
        v2_dir.mkdir(parents=True, exist_ok=True)
        
        save_json(v2_data, str(v2_dir / "account_memo.json"))
        save_json(v2_agent_spec, str(v2_dir / "agent_spec.json"))
        save_json(changelog, str(v2_dir / "changelog.json"))
        
        # Also save markdown changelog
        md_changelog = format_changelog_markdown(changelog)
        from scripts.utils import save_text
        save_text(md_changelog, str(v2_dir / "changelog.md"))
        
        result["success"] = True
        result["output_path"] = str(v2_dir)
        result["changes_count"] = len(changes)
        result["resolved_count"] = changelog["summary"]["questions_resolved"]
        
    except Exception as e:
        logger.error(f"Onboarding processing failed for {account_id}: {e}")
        result["error"] = str(e)
    
    return result


def generate_summary_report(
    demo_results: List[Dict[str, Any]],
    onboarding_results: List[Dict[str, Any]],
    output_dir: Path
) -> None:
    """Generate and save summary report"""
    
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "summary": {
            "total_accounts": len(demo_results),
            "demo_success": sum(1 for r in demo_results if r["success"]),
            "demo_failed": sum(1 for r in demo_results if not r["success"]),
            "onboarding_success": sum(1 for r in onboarding_results if r["success"]),
            "onboarding_failed": sum(1 for r in onboarding_results if not r["success"]),
            "fully_configured": sum(1 for r in onboarding_results if r["success"]),
        },
        "demo_results": demo_results,
        "onboarding_results": onboarding_results
    }
    
    # Save JSON report
    save_json(report, str(output_dir / "batch_processing_report.json"))
    
    # Generate markdown report
    md_lines = [
        "# Clara Automation - Batch Processing Report",
        f"**Generated:** {report['generated_at']}",
        "",
        "## Summary",
        f"- **Total Accounts Processed:** {report['summary']['total_accounts']}",
        f"- **Demo Calls Successful:** {report['summary']['demo_success']} / {len(demo_results)}",
        f"- **Demo Calls Failed:** {report['summary']['demo_failed']}",
        f"- **Onboarding Successful:** {report['summary']['onboarding_success']} / {len(onboarding_results)}",
        f"- **Onboarding Failed:** {report['summary']['onboarding_failed']}",
        f"- **Fully Configured Accounts:** {report['summary']['fully_configured']}",
        "",
        "## Demo Processing Results",
        ""
    ]
    
    for result in demo_results:
        status = "✅" if result["success"] else "❌"
        md_lines.append(f"### {status} {result['account_id']}")
        if result["success"]:
            md_lines.append(f"- **Company:** {result.get('company_name', 'N/A')}")
            md_lines.append(f"- **Unknowns:** {result.get('unknowns_count', 0)}")
            md_lines.append(f"- **Output:** `{result.get('output_path', 'N/A')}`")
        else:
            md_lines.append(f"- **Error:** {result.get('error', 'Unknown error')}")
        md_lines.append("")
    
    if onboarding_results:
        md_lines.append("## Onboarding Processing Results")
        md_lines.append("")
        
        for result in onboarding_results:
            status = "✅" if result["success"] else "❌"
            md_lines.append(f"### {status} {result['account_id']}")
            if result["success"]:
                md_lines.append(f"- **Changes Applied:** {result.get('changes_count', 0)}")
                md_lines.append(f"- **Questions Resolved:** {result.get('resolved_count', 0)}")
                md_lines.append(f"- **Output:** `{result.get('output_path', 'N/A')}`")
            else:
                md_lines.append(f"- **Error:** {result.get('error', 'Unknown error')}")
            md_lines.append("")
    
    from scripts.utils import save_text
    save_text("\n".join(md_lines), str(output_dir / "batch_processing_report.md"))


def main():
    parser = argparse.ArgumentParser(
        description="Batch process demo and onboarding calls"
    )
    parser.add_argument(
        "--demo-dir",
        default="inputs/demo_calls",
        help="Directory containing demo call transcripts"
    )
    parser.add_argument(
        "--onboarding-dir",
        default="inputs/onboarding_calls",
        help="Directory containing onboarding transcripts/forms"
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/accounts",
        help="Output directory for generated configurations"
    )
    parser.add_argument(
        "--demo-only",
        action="store_true",
        help="Process only demo calls (skip onboarding)"
    )
    
    args = parser.parse_args()
    
    demo_dir = Path(args.demo_dir)
    onboarding_dir = Path(args.onboarding_dir)
    output_dir = Path(args.output_dir)
    
    # Display header
    console.print("\n[bold cyan]═══════════════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]   Clara Automation - Batch Processing        [/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════════════[/bold cyan]\n")
    
    console.print(f"Demo Directory: {demo_dir}")
    console.print(f"Onboarding Directory: {onboarding_dir}")
    console.print(f"Output Directory: {output_dir}\n")
    
    # Ensure directories exist
    if not demo_dir.exists():
        console.print(f"[red]✗ Demo directory not found: {demo_dir}[/red]")
        sys.exit(1)
    
    if not args.demo_only and not onboarding_dir.exists():
        console.print(f"[yellow]⚠ Onboarding directory not found: {onboarding_dir}[/yellow]")
        console.print("[yellow]Will process demo calls only[/yellow]\n")
        args.demo_only = True
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        # Find matching files
        matches = find_matching_files(demo_dir, onboarding_dir)
        
        if not matches:
            console.print("[red]✗ No demo files found[/red]")
            sys.exit(1)
        
        console.print(f"\n[cyan]Processing {len(matches)} account(s)...[/cyan]\n")
        
        # Process demo calls
        console.print("[bold yellow]STAGE 1: Processing Demo Calls[/bold yellow]\n")
        demo_results = []
        
        tracker = ProgressTracker(len(matches), "Demo Processing")
        
        for account_id, demo_file, _ in matches:
            console.print(f"  Processing: [cyan]{account_id}[/cyan]")
            result = process_demo(demo_file, account_id, output_dir)
            demo_results.append(result)
            tracker.update()
            time.sleep(0.5)  # Rate limiting for LLM API
        
        tracker.finish()
        
        # Display demo summary
        success_count = sum(1 for r in demo_results if r["success"])
        console.print(f"\n[green]✓ Demo Processing Complete:[/green] {success_count}/{len(demo_results)} successful\n")
        
        # Process onboarding calls if not demo-only
        onboarding_results = []
        
        if not args.demo_only:
            # Filter to only accounts with onboarding files
            onboarding_matches = [(aid, df, of) for aid, df, of in matches if of is not None]
            
            if onboarding_matches:
                console.print("[bold yellow]STAGE 2: Processing Onboarding Calls[/bold yellow]\n")
                
                tracker = ProgressTracker(len(onboarding_matches), "Onboarding Processing")
                
                for account_id, _, onboarding_file in onboarding_matches:
                    console.print(f"  Processing: [cyan]{account_id}[/cyan]")
                    result = process_onboarding(onboarding_file, account_id, output_dir)
                    onboarding_results.append(result)
                    tracker.update()
                    time.sleep(0.5)  # Rate limiting
                
                tracker.finish()
                
                # Display onboarding summary
                success_count = sum(1 for r in onboarding_results if r["success"])
                console.print(f"\n[green]✓ Onboarding Processing Complete:[/green] {success_count}/{len(onboarding_results)} successful\n")
        
        # Generate summary report
        console.print("[yellow]Generating summary report...[/yellow]")
        generate_summary_report(demo_results, onboarding_results, output_dir)
        
        # Final summary
        console.print("\n[bold green]═══ Batch Processing Complete! ═══[/bold green]\n")
        console.print(f"Total Accounts: {len(demo_results)}")
        console.print(f"v1 Agents Created: {sum(1 for r in demo_results if r['success'])}")
        console.print(f"v2 Agents Created: {sum(1 for r in onboarding_results if r['success'])}")
        console.print(f"\nOutputs: [cyan]{output_dir}[/cyan]")
        console.print(f"Report: [cyan]{output_dir / 'batch_processing_report.md'}[/cyan]\n")
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Processing interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]✗ Batch Processing Failed:[/bold red] {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
