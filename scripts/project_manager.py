#!/usr/bin/env python3
"""Create and configure a GitHub Projects V2 board for AIEmployee."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv


GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPT_DIR / "project_config.json"


@dataclass(frozen=True)
class FieldOption:
    name: str


@dataclass(frozen=True)
class FieldDefinition:
    name: str
    data_type: str
    options: List[FieldOption] = field(default_factory=list)


@dataclass(frozen=True)
class ViewDefinition:
    name: str
    layout: str
    description: str = ""


class GitHubProjectManager:
    """Manage the creation of a GitHub Projects V2 board."""

    def __init__(self, token: str, owner: str, repo: str) -> None:
        self.token = token
        self.owner = owner
        self.repo = repo
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

        self.field_definitions = [
            FieldDefinition(
                name="Status",
                data_type="SINGLE_SELECT",
                options=[
                    FieldOption("Draft"),
                    FieldOption("Ready"),
                    FieldOption("In Progress"),
                    FieldOption("In Review"),
                    FieldOption("Done"),
                ],
            ),
            FieldDefinition(
                name="Priority",
                data_type="SINGLE_SELECT",
                options=[
                    FieldOption("Critical"),
                    FieldOption("High"),
                    FieldOption("Medium"),
                    FieldOption("Low"),
                ],
            ),
            FieldDefinition(
                name="Type",
                data_type="SINGLE_SELECT",
                options=[
                    FieldOption("Task"),
                    FieldOption("Bug"),
                    FieldOption("Feature"),
                    FieldOption("Epic"),
                ],
            ),
            FieldDefinition(name="Target Date", data_type="DATE"),
        ]

        self.view_definitions = [
            ViewDefinition("Инбокс", "TABLE", "Table view для новых задач"),
            ViewDefinition("Дорожная карта", "ROADMAP", "Roadmap по целевым датам"),
            ViewDefinition("Бэкенд", "BOARD", "Задачи backend"),
            ViewDefinition("Фронтенд", "BOARD", "Задачи frontend"),
            ViewDefinition("Фулстек", "BOARD", "Задачи fullstack"),
            ViewDefinition("Тестирование", "BOARD", "Задачи QA и testing"),
            ViewDefinition("Баги", "BOARD", "Задачи по ошибкам"),
            ViewDefinition("Срочное", "BOARD", "Критичные задачи"),
        ]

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

    def _lookup_owner_id(self) -> str:
        query = """
        query($login: String!) {
          user(login: $login) { id }
          organization(login: $login) { id }
        }
        """
        data = self._graphql(query, {"login": self.owner})
        node = data.get("user") or data.get("organization")
        if not node:
            raise RuntimeError(f"Unable to resolve GitHub owner: {self.owner}")
        return node["id"]

    def _find_existing_project(self, title: str) -> Optional[Dict[str, str]]:
        query = """
                query($login: String!) {
          user(login: $login) {
                        projectsV2(first: 100) {
              nodes { id title url }
            }
          }
          organization(login: $login) {
                        projectsV2(first: 100) {
              nodes { id title url }
            }
          }
        }
        """
        data = self._graphql(query, {"login": self.owner})
        for container_key in ("user", "organization"):
            container = data.get(container_key)
            if not container:
                continue
            for node in container["projectsV2"]["nodes"]:
                if node["title"] == title:
                    return node
        return None

    def create_project(self, title: str) -> Dict[str, str]:
        existing = self._find_existing_project(title)
        if existing:
            return existing

        mutation = """
        mutation($ownerId: ID!, $title: String!) {
          createProjectV2(input: {ownerId: $ownerId, title: $title}) {
            projectV2 { id title url }
          }
        }
        """
        data = self._graphql(mutation, {"ownerId": self._lookup_owner_id(), "title": title})
        return data["createProjectV2"]["projectV2"]

    def create_field(self, project_id: str, definition: FieldDefinition) -> Dict[str, Any]:
        mutation = """
        mutation($projectId: ID!, $name: String!, $dataType: ProjectV2FieldType!) {
          createProjectV2Field(input: {projectId: $projectId, name: $name, dataType: $dataType}) {
            projectV2Field { id name dataType }
          }
        }
        """
        data = self._graphql(
            mutation,
            {"projectId": project_id, "name": definition.name, "dataType": definition.data_type},
        )
        field_info = data["createProjectV2Field"]["projectV2Field"]

        if definition.data_type == "SINGLE_SELECT" and definition.options:
            field_info["options"] = []
            for option in definition.options:
                option_mutation = """
                mutation($fieldId: ID!, $name: String!) {
                  createProjectV2SingleSelectFieldOption(input: {fieldId: $fieldId, name: $name}) {
                    projectV2SingleSelectFieldOption { id name }
                  }
                }
                """
                option_data = self._graphql(option_mutation, {"fieldId": field_info["id"], "name": option.name})
                field_info["options"].append(option_data["createProjectV2SingleSelectFieldOption"]["projectV2SingleSelectFieldOption"])

        return field_info

    def create_view(self, project_id: str, definition: ViewDefinition) -> Dict[str, Any]:
        mutation = """
        mutation($projectId: ID!, $name: String!, $layout: ProjectV2ViewLayout!) {
          createProjectV2View(input: {projectId: $projectId, name: $name, layout: $layout}) {
            projectV2View { id name layout }
          }
        }
        """
        data = self._graphql(
            mutation,
            {"projectId": project_id, "name": definition.name, "layout": definition.layout},
        )
        return data["createProjectV2View"]["projectV2View"]

    def setup_project(self, project_title: Optional[str] = None) -> Dict[str, Any]:
        title = project_title or f"{self.repo} Project"
        project = self.create_project(title)

        created_fields: List[Dict[str, Any]] = []
        for definition in self.field_definitions:
            created_fields.append(self.create_field(project["id"], definition))

        created_views: List[Dict[str, Any]] = []
        for definition in self.view_definitions:
            created_views.append(self.create_view(project["id"], definition))

        config = {
            "owner": self.owner,
            "repo": self.repo,
            "project": project,
            "fields": {field_item["name"]: field_item for field_item in created_fields},
            "views": {view_item["name"]: view_item for view_item in created_views},
        }
        CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create and configure a GitHub Projects V2 board")
    parser.add_argument("--owner", default=os.getenv("GITHUB_REPOSITORY").split("/", 1)[0], help="GitHub owner or organization")
    parser.add_argument("--repo", default=os.getenv("GITHUB_REPOSITORY"), help="Repository name")
    parser.add_argument("--token", default=os.getenv("GITHUB_TOKEN"), help="GitHub token")
    parser.add_argument(
        "--title",
        default=os.getenv("GITHUB_REPOSITORY").split("/", 1)[1],
        help="Project title. Defaults to '<repo> Project'",
    )
    return parser


def main() -> None:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()

    missing = [name for name, value in [("GITHUB_TOKEN", args.token), ("GITHUB_OWNER", args.owner), ("GITHUB_REPOSITORY", args.repo)] if not value]
    if missing:
        raise SystemExit(f"Missing required values: {', '.join(missing)}")

    manager = GitHubProjectManager(token=args.token, owner=args.owner, repo=args.repo)
    config = manager.setup_project(args.title)

    print(json.dumps(config, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()