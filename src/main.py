"""Main orchestration: fetch inbox → analyze → triage."""
import json
import click
from src.ticktick_client import TickTickClient
from src.task_analyzer import TaskAnalyzer


@click.group()
def cli():
    """TickTick Inbox Triage Agent CLI."""
    pass


@cli.command()
def setup_oauth():
    """Setup OAuth token (interactive)."""
    from src.auth import TokenManager
    TokenManager().cli_setup()


@cli.command()
@click.option("--dry-run", is_flag=True, help="Show changes without applying them")
@click.option("--output-json", type=click.Path(dir_okay=False, writable=True), help="Write analysis results to JSON")
def triage(dry_run, output_json):
    """Fetch inbox tasks, analyze, and assign priority + category."""
    click.echo("🚀 Starting triage...\n")

    # Initialize clients
    tt_client = TickTickClient()
    
    # Get all projects to pass as categories
    projects = tt_client.get_projects()
    project_map = {p["id"]: p["name"] for p in projects}
    categories = [p["name"] for p in projects if p["name"].lower() != "inbox"]
    
    click.echo(f"Found {len(projects)} projects")
    click.echo(f"Available categories: {', '.join(categories)}\n")

    # Get inbox tasks
    tasks = tt_client.get_inbox_tasks()
    click.echo(f"Found {len(tasks)} inbox tasks\n")

    if not tasks:
        click.echo("✓ Inbox is empty!")
        return

    # Analyze each task
    analyzer = TaskAnalyzer(available_categories=categories)
    results = []
    
    for task in tasks:
        task_id = task["id"]
        project_id = task["projectId"]
        title = task.get("title", "Untitled")
        desc = task.get("desc", "") or task.get("content", "")

        click.echo(f"Analyzing: {title}")
        
        try:
            result = analyzer.analyze(task_id, title, desc)
            click.echo(f"  Priority: {result.priority} {'⭐' * result.priority}")
            click.echo(f"  Category: {result.category or '(no category)'}")
            click.echo(f"  Reasoning: {result.reasoning}\n")

            results.append({
                "task_id": result.task_id,
                "title": result.title,
                "priority": result.priority,
                "category": result.category,
                "reasoning": result.reasoning,
            })

            if not dry_run:
                # Build update payload
                updates = {"priority": result.priority}
                
                # If a category was suggested and it's not Inbox, move task
                if result.category and result.category.lower() != "inbox":
                    target_project = next((p for p in projects if p["name"] == result.category), None)
                    if target_project:
                        updates["projectId"] = target_project["id"]
                
                # Apply update
                tt_client.update_task(task_id, project_id, updates)
                click.echo(f"  ✓ Updated task\n")

        except Exception as e:
            click.echo(f"  ✗ Error: {e}\n")
            results.append({
                "task_id": task_id,
                "title": title,
                "error": str(e),
            })

    if output_json:
        with open(output_json, "w", encoding="utf-8") as f:
            json.dump({"tasks": results}, f, indent=2, ensure_ascii=False)
        click.echo(f"Suggestions saved to {output_json}")

    click.echo("✓ Triage complete!")


@cli.command()
def status():
    """Check if OAuth token is valid."""
    from src.auth import TokenManager
    tm = TokenManager()
    if tm.load_token():
        click.echo("✓ Valid OAuth token found")
    else:
        click.echo("✗ No token. Run: python -m src.main setup-oauth")


if __name__ == "__main__":
    cli()
