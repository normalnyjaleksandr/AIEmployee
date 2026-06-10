#!/usr/bin/env python3
"""Assign and classify GitHub issues into the AIEmployee project."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv


GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPT_DIR / "project_config.json"


class IssueManager:
    def __init__(self, token: str, owner: str, repo: str, project_id: str, config: Optional[Dict[str, Any]] = None) -> None:
        self.token = token
        self.owner = owner
        self.repo = repo
        self.project_id = project_id
        self.config = config or {}
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

    def _graphql(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        response = self.session.post(
            GRAPHQL_ENDPOINT,
            json={"query": query, "variables": variables or {}},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()

        if payload.get("errors"):
            message = "; ".join(error.get("message", "Unknown GraphQL error") for error in payload["errors"])
            raise RuntimeError(message)

        return payload["data"]

    def _lookup_issue(self, issue_number: int) -> Dict[str, Any]:
        query = """
        query($owner: String!, $repo: String!, $number: Int!) {
          repository(owner: $owner, name: $repo) {
            issue(number: $number) {
              id
              number
              title
              body
              labels(first: 20) { nodes { name } }
            }
          }
        }
        """
        data = self._graphql(query, {"owner": self.owner, "repo": self.repo, "number": issue_number})
        repository = data.get("repository")
        if not repository or not repository.get("issue"):
            raise RuntimeError(f"Issue #{issue_number} not found in {self.owner}/{self.repo}")
        return repository["issue"]

    def add_issue_to_project(self, issue_number: int) -> Dict[str, Any]:
        issue = self._lookup_issue(issue_number)

        add_item_mutation = """
        mutation($projectId: ID!, $contentId: ID!) {
          addProjectV2ItemById(input: {projectId: $projectId, contentId: $contentId}) {
            item { id }
          }
        }
        """
        item = self._graphql(add_item_mutation, {"projectId": self.project_id, "contentId": issue["id"]})
        project_item_id = item["addProjectV2ItemById"]["item"]["id"]

        field_updates = self._build_field_updates(issue)
        for field_id, value in field_updates.items():
            mutation = """
            mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $value: String!) {
              updateProjectV2ItemFieldValue(input: {projectId: $projectId, itemId: $itemId, fieldId: $fieldId, value: { singleSelectOptionId: $value }}) {
                projectV2Item { id }
              }
            }
            """
            self._graphql(mutation, {"projectId": self.project_id, "itemId": project_item_id, "fieldId": field_id, "value": value})

        return {"issue": issue, "project_item_id": project_item_id, "field_updates": field_updates}

    def _build_field_updates(self, issue: Dict[str, Any]) -> Dict[str, str]:
        updates: Dict[str, str] = {}
        fields = self.config.get("fields", {})
        labels = {node["name"].lower() for node in issue.get("labels", {}).get("nodes", [])}
        title = issue.get("title", "").lower()
        body = issue.get("body") or ""
        text = f"{title} {body.lower()}"

        status_field = fields.get("Status")
        priority_field = fields.get("Priority")
        type_field = fields.get("Type")

        if status_field:
            updates[status_field["id"]] = self._select_option_id(status_field, "Ready")

        if priority_field:
            if {"critical", "urgent", "p0"} & labels or "critical" in text or "urgent" in text:
                updates[priority_field["id"]] = self._select_option_id(priority_field, "Critical")
            elif {"high", "p1"} & labels:
                updates[priority_field["id"]] = self._select_option_id(priority_field, "High")
            elif {"low", "p3"} & labels:
                updates[priority_field["id"]] = self._select_option_id(priority_field, "Low")
            else:
                updates[priority_field["id"]] = self._select_option_id(priority_field, "Medium")

        if type_field:
            if {"bug", "defect"} & labels or "bug" in text:
                updates[type_field["id"]] = self._select_option_id(type_field, "Bug")
            elif {"feature", "enhancement"} & labels:
                updates[type_field["id"]] = self._select_option_id(type_field, "Feature")
            elif {"epic"} & labels:
                updates[type_field["id"]] = self._select_option_id(type_field, "Epic")
            else:
                updates[type_field["id"]] = self._select_option_id(type_field, "Task")

        return updates

    @staticmethod
    def _select_option_id(field: Dict[str, Any], option_name: str) -> str:
        for option in field.get("options", []):
            if option.get("name") == option_name:
                return option["id"]
        raise RuntimeError(f"Option '{option_name}' not found in field '{field.get('name')}'")


def load_project_config() -> Dict[str, Any]:
    if not CONFIG_PATH.exists():
        raise SystemExit("project_config.json not found. Run project_manager.py first.")
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Add a GitHub issue to the AIEmployee project")
    parser.add_argument("issue_number", type=int, nargs="?", default=os.getenv("ISSUE_NUMBER"), help="Issue number")
    parser.add_argument("--owner", default=os.getenv("GITHUB_OWNER"), help="GitHub owner or organization")
    parser.add_argument("--repo", default=os.getenv("GITHUB_REPO"), help="Repository name")
    parser.add_argument("--token", default=os.getenv("GITHUB_TOKEN"), help="GitHub token")
    return parser


def main() -> None:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()

    if args.issue_number is None:
        raise SystemExit("Issue number is required")

    missing = [name for name, value in [("GITHUB_TOKEN", args.token), ("GITHUB_OWNER", args.owner), ("GITHUB_REPO", args.repo)] if not value]
    if missing:
        raise SystemExit(f"Missing required values: {', '.join(missing)}")

    config = load_project_config()
    project_id = config["project"]["id"]
    manager = IssueManager(token=args.token, owner=args.owner, repo=args.repo, project_id=project_id, config=config)
    result = manager.add_issue_to_project(int(args.issue_number))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()