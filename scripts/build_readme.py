#!/usr/bin/env python3
"""Generate the GitHub profile README from local config and GitHub metadata."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = PROJECT_ROOT / "data" / "projects.toml"
DEFAULT_TEMPLATE = PROJECT_ROOT / "templates" / "README.md.tpl"
DEFAULT_OUTPUT = PROJECT_ROOT / "README.md"
DEFAULT_CACHE = PROJECT_ROOT / "data" / "github-cache.json"
GITHUB_API = "https://api.github.com/repos/{owner}/{repo}"


@dataclass(frozen=True)
class RepoMeta:
    language: str | None = None
    stars: int | None = None
    pushed_at: str | None = None
    archived: bool = False


def meta_from_dict(payload: dict[str, Any]) -> RepoMeta:
    return RepoMeta(
        language=payload.get("language"),
        stars=payload.get("stars"),
        pushed_at=payload.get("pushed_at"),
        archived=bool(payload.get("archived")),
    )


def meta_to_dict(meta: RepoMeta) -> dict[str, Any]:
    return {
        "language": meta.language,
        "stars": meta.stars,
        "pushed_at": meta.pushed_at,
        "archived": meta.archived,
    }


def load_config(path: Path) -> dict[str, Any]:
    with path.open("rb") as file:
        return tomllib.load(file)


def load_template(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_cache(path: Path) -> dict[str, RepoMeta]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"[warn] GitHub 缓存不是合法 JSON：{path}", file=sys.stderr)
        return {}
    repos = payload.get("repos", {})
    if not isinstance(repos, dict):
        return {}
    return {repo: meta_from_dict(value) for repo, value in repos.items() if isinstance(value, dict)}


def write_cache(path: Path, metadata: dict[str, RepoMeta | None]) -> None:
    repos = {
        repo: meta_to_dict(meta)
        for repo, meta in sorted(metadata.items())
        if meta is not None
    }
    path.write_text(json.dumps({"repos": repos}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def github_request(url: str, token: str | None) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "bi-boo-profile-readme-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_repo_meta(owner: str, repo: str, token: str | None) -> RepoMeta | None:
    url = GITHUB_API.format(owner=owner, repo=repo)
    try:
        payload = github_request(url, token)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[warn] 无法读取 GitHub 元数据：{owner}/{repo}: {exc}", file=sys.stderr)
        return None
    return RepoMeta(
        language=payload.get("language"),
        stars=payload.get("stargazers_count"),
        pushed_at=payload.get("pushed_at") or payload.get("updated_at"),
        archived=bool(payload.get("archived")),
    )


def collect_metadata(
    owner: str,
    repos: list[str],
    offline: bool,
    cache: dict[str, RepoMeta],
) -> dict[str, RepoMeta | None]:
    if offline:
        return {repo: cache.get(repo) for repo in repos}
    token = os.environ.get("GITHUB_TOKEN")
    metadata: dict[str, RepoMeta | None] = {}
    for repo in repos:
        fetched = fetch_repo_meta(owner, repo, token)
        metadata[repo] = fetched if fetched is not None else cache.get(repo)
    return metadata


def format_date(iso_value: str | None) -> str | None:
    if not iso_value:
        return None
    try:
        return datetime.fromisoformat(iso_value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return iso_value[:10] if len(iso_value) >= 10 else iso_value


def format_meta(meta: RepoMeta | None) -> str:
    if meta is None:
        return "GitHub 数据暂不可用"
    parts: list[str] = []
    if meta.language:
        parts.append(meta.language)
    if meta.stars is not None:
        parts.append(f"★ {meta.stars}")
    updated = format_date(meta.pushed_at)
    if updated:
        parts.append(f"更新 {updated}")
    if meta.archived:
        parts.append("已归档")
    return " · ".join(parts) if parts else "GitHub 数据暂不可用"


def repo_url(owner: str, repo: str) -> str:
    return f"https://github.com/{owner}/{repo}"


def bullet_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def render_intro(items: list[str]) -> str:
    return "\n\n".join(items)


def render_featured_table(owner: str, projects: list[dict[str, Any]], metadata: dict[str, RepoMeta | None]) -> str:
    rows = [
        "| 你想看什么 | 项目 | GitHub 数据 | 说明 |",
        "|---|---|---|---|",
    ]
    for project in projects:
        repo = str(project["repo"])
        title = str(project["title"])
        summary = str(project["summary"])
        label = str(project["label"])
        rows.append(
            f"| {label} | [{title}]({repo_url(owner, repo)}) | {format_meta(metadata.get(repo))} | {summary} |"
        )
    return "\n".join(rows)


def render_other_projects(owner: str, projects: list[dict[str, Any]], metadata: dict[str, RepoMeta | None]) -> str:
    lines = []
    for project in projects:
        repo = str(project["repo"])
        title = str(project["title"])
        summary = str(project["summary"])
        lines.append(f"- [{title}]({repo_url(owner, repo)})：{summary}（{format_meta(metadata.get(repo))}）")
    return "\n".join(lines)


def render(config: dict[str, Any], template: str, metadata: dict[str, RepoMeta | None]) -> str:
    profile = config["profile"]
    owner = str(config["github"]["owner"])
    featured = list(config.get("featured_projects", []))
    other = list(config.get("other_projects", []))

    replacements = {
        "{{PROFILE_NAME}}": str(profile["name"]),
        "{{INTRO_BLOCK}}": render_intro(list(profile["intro"])),
        "{{FOCUS_LIST}}": bullet_list(list(profile["focus"])),
        "{{FEATURED_TABLE}}": render_featured_table(owner, featured, metadata),
        "{{OTHER_PROJECTS}}": render_other_projects(owner, other, metadata),
        "{{PRINCIPLES_LIST}}": bullet_list(list(profile["principles"])),
        "{{TECH_LIST}}": "、".join(str(item) for item in profile["tech"]) + "。",
    }

    output = template
    for placeholder, value in replacements.items():
        output = output.replace(placeholder, value)
    return output.rstrip() + "\n"


def all_repos(config: dict[str, Any]) -> list[str]:
    repos = []
    for key in ("featured_projects", "other_projects"):
        for project in config.get(key, []):
            repos.append(str(project["repo"]))
    return repos


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate README.md for the bi-boo GitHub profile.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--offline", action="store_true", help="Skip GitHub API calls and render fallback metadata.")
    parser.add_argument("--check", action="store_true", help="Fail if README.md is not up to date.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config(args.config)
    template = load_template(args.template)
    owner = str(config["github"]["owner"])
    cache = load_cache(args.cache)
    metadata = collect_metadata(owner, all_repos(config), args.offline, cache)
    rendered = render(config, template, metadata)

    if args.check:
        existing = args.output.read_text(encoding="utf-8") if args.output.exists() else ""
        if existing != rendered:
            print(f"{args.output} 不是最新生成结果，请运行 scripts/build_readme.py", file=sys.stderr)
            return 1
        return 0

    args.output.write_text(rendered, encoding="utf-8")
    if not args.offline:
        write_cache(args.cache, metadata)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
