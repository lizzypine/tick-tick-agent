"""Task analysis using OpenAI."""
from dataclasses import dataclass
from typing import Optional, List
from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL


@dataclass
class TriageResult:
    """Result of task analysis."""
    task_id: str
    title: str
    priority: int  # 0 (none), 1 (low), 2 (medium), 3 (high)
    category: Optional[str]  # Target TickTick project/category
    reasoning: str


class TaskAnalyzer:
    """Analyze tasks and assign priority + category using OpenAI."""

    def __init__(self, available_categories: List[str]):
        """
        Args:
            available_categories: List of TickTick project names (categories) to assign to.
        """
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.model = OPENAI_MODEL
        self.categories = available_categories

    def analyze(self, task_id: str, title: str, description: str = "") -> TriageResult:
        """
        Analyze a task and return priority + category suggestion.

        Args:
            task_id: TickTick task ID
            title: Task title
            description: Task description/content
            
        Returns:
            TriageResult with priority (0-3) and suggested category
        """
        task_text = f"Title: {title}"
        if description:
            task_text += f"\nDescription: {description}"

        categories_str = ", ".join(self.categories)
        
        prompt = f"""You are a task triage agent. Analyze this task and assign:
1. Priority (0=none, 1=low, 2=medium, 3=high)
2. Best matching category from: {categories_str}

Task:
{task_text}

Respond in JSON format:
{{
  "priority": <int 0-3>,
  "category": "<category name or null>",
  "reasoning": "<brief explanation>"
}}"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            response_format={"type": "json_object"},
        )

        import json
        content = response.choices[0].message.content
        data = json.loads(content)

        return TriageResult(
            task_id=task_id,
            title=title,
            priority=int(data.get("priority", 0)),
            category=data.get("category"),
            reasoning=data.get("reasoning", ""),
        )
