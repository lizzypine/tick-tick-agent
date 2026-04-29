"""TickTick API client."""
import requests
from typing import List, Dict, Any, Optional
from src.auth import TokenManager


class TickTickClient:
    """HTTP wrapper for TickTick Open API."""

    BASE_URL = "https://api.ticktick.com/open/v1"

    def __init__(self):
        self.token_manager = TokenManager()
        self.session = requests.Session()
        self._set_headers()

    def _set_headers(self):
        """Set authorization header."""
        token = self.token_manager.get_token()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        })

    def get_projects(self) -> List[Dict[str, Any]]:
        """Fetch all projects."""
        resp = self.session.get(f"{self.BASE_URL}/project")
        resp.raise_for_status()
        return resp.json()

    def get_inbox_id(self) -> str:
        """Find and return the Inbox project ID."""
        projects = self.get_projects()

        # First look for a project explicitly named Inbox.
        for p in projects:
            if p.get("name", "").lower() == "inbox":
                return p["id"]

        # Then look for a special TickTick inbox ID prefix.
        for p in projects:
            pid = p.get("id", "")
            if isinstance(pid, str) and pid.startswith("inbox"):
                return pid

        # Finally search active tasks for a special inbox projectId.
        resp = self.session.post(
            f"{self.BASE_URL}/task/filter",
            json={"status": [0]},
        )
        resp.raise_for_status()
        all_tasks = resp.json()
        if isinstance(all_tasks, list):
            for task in all_tasks:
                pid = task.get("projectId")
                if isinstance(pid, str) and pid.startswith("inbox"):
                    return pid

        raise ValueError("No Inbox project found")

    def get_inbox_tasks(self) -> List[Dict[str, Any]]:
        """Fetch unfinished tasks from inbox."""
        inbox_id = self.get_inbox_id()

        payload = {
            "projectIds": [inbox_id],
            "status": [0],  # status 0 = active/unfinished
        }

        resp = self.session.post(f"{self.BASE_URL}/task/filter", json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, list) else []

    def update_task(self, task_id: str, project_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update a task with new priority, dueDate, etc."""
        # Prepare payload with task ID and projectId (required)
        payload = {
            "id": task_id,
            "projectId": project_id,
            **updates,
        }
        
        resp = self.session.post(f"{self.BASE_URL}/task/{task_id}", json=payload)
        resp.raise_for_status()
        return resp.json()

    def move_task_to_project(self, task_id: str, from_project_id: str, to_project_id: str) -> Dict[str, Any]:
        """Move task from one project to another."""
        payload = [{
            "fromProjectId": from_project_id,
            "toProjectId": to_project_id,
            "taskId": task_id,
        }]
        
        resp = self.session.post(f"{self.BASE_URL}/task/move", json=payload)
        resp.raise_for_status()
        result = resp.json()
        return result[0] if isinstance(result, list) else result
