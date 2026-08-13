from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any

import yaml

from config import (
    list_agents,
    resolve_agent_config,
    resolve_agent_dir,
    resolve_agent_skills_dir,
    resolve_agent_workspace,
    resolve_global_skills_dir,
)


logger = logging.getLogger(__name__)

REQUIRED_SKILL_FIELDS = ("name", "description")
OPTIONAL_SKILL_FIELDS = ("version", "location")


def _parse_skill_frontmatter(skill_md_path: Path) -> dict[str, str] | None:
    try:
        text = skill_md_path.read_text(encoding="utf-8")
    except Exception as e:
        logger.warning(f"Failed to read {skill_md_path}: {e}")
        return None
    if not text.startswith("---"):
        return None
    end = text.find("---", 3)
    if end == -1:
        return None
    fm_text = text[3:end].strip()
    try:
        data = yaml.safe_load(fm_text)
        if isinstance(data, dict):
            return data
        logger.warning(f"Invalid frontmatter in {skill_md_path}: not a dict")
    except yaml.YAMLError as e:
        logger.warning(f"YAML parse error in {skill_md_path}: {e}")
    except Exception as e:
        logger.warning(f"Failed to parse frontmatter in {skill_md_path}: {e}")
    return None


def validate_skill_frontmatter(
    fm: dict[str, str] | None, skill_dir_name: str
) -> list[str]:
    if not fm or not isinstance(fm, dict):
        return ["缺少有效 frontmatter"]
    errors: list[str] = []
    for field in REQUIRED_SKILL_FIELDS:
        val = fm.get(field)
        if not val or (isinstance(val, str) and not val.strip()):
            errors.append(f"缺少必填字段: {field}")
    return errors


def _resolve_agent_skills_allowlist(agent_id: str) -> set[str] | None:
    cfg = resolve_agent_config(agent_id)
    raw = cfg.get("skills")
    if raw is None:
        return None
    if not isinstance(raw, list):
        return None
    return set(s.strip() for s in raw if isinstance(s, str) and s.strip())


def sync_global_skills_to_workspace(agent_id: str) -> None:
    global_dir = resolve_global_skills_dir()
    workspace_skills = resolve_agent_workspace(agent_id) / "skills"
    if not global_dir.exists():
        return
    workspace_skills.mkdir(parents=True, exist_ok=True)
    for skill_dir in global_dir.iterdir():
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        dest = workspace_skills / skill_dir.name
        if dest.exists() and (dest / "SKILL.md").exists():
            for item in skill_dir.rglob("*"):
                if item.is_file():
                    rel = item.relative_to(skill_dir)
                    dest_file = dest / rel
                    if not dest_file.exists():
                        dest_file.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, dest_file)
            continue
        shutil.copytree(skill_dir, dest, dirs_exist_ok=True)


def scan_skills_for_agent(agent_id: str) -> list[dict[str, str]]:
    skills: list[dict[str, str]] = []
    seen_names: set[str] = set()
    allowlist = _resolve_agent_skills_allowlist(agent_id)

    def _is_enabled(name: str) -> bool:
        if allowlist is None:
            return True
        return name in allowlist

    def _add(name: str, description: str, location: str) -> None:
        if name not in seen_names:
            seen_names.add(name)
            skills.append(
                {
                    "name": name,
                    "description": description,
                    "location": location,
                    "enabled": _is_enabled(name),
                }
            )

    agent_skills_dir = resolve_agent_skills_dir(agent_id)
    if agent_skills_dir.exists():
        for skill_dir in sorted(agent_skills_dir.iterdir()):
            skill_md = skill_dir / "SKILL.md"
            if skill_md.exists():
                fm = _parse_skill_frontmatter(skill_md)
                if fm:
                    errs = validate_skill_frontmatter(fm, skill_dir.name)
                    if errs:
                        logger.warning(
                            "Skill %s SKILL.md 不符合规范: %s (需含 name, description)",
                            skill_dir.name,
                            "; ".join(errs),
                        )
                    name = fm.get("name", skill_dir.name) or skill_dir.name
                    desc = fm.get("description", "") or ""
                    _add(name, desc, f"skills/{skill_dir.name}/SKILL.md")
    return skills


def generate_skills_snapshot(agent_id: str) -> str:
    all_skills = scan_skills_for_agent(agent_id)
    skills = [s for s in all_skills if s.get("enabled", True)]
    if not skills:
        return "<available_skills>\n(暂无可用技能)\n</available_skills>"
    lines = ["<available_skills>"]
    for s in skills:
        lines.append("  <skill>")
        lines.append(f"    <name>{s['name']}</name>")
        lines.append(f"    <description>{s['description']}</description>")
        lines.append(f"    <location>{s['location']}</location>")
        lines.append("  </skill>")
    lines.append("</available_skills>")
    return "\n".join(lines)


def write_skills_snapshot(agent_id: str) -> None:
    sync_global_skills_to_workspace(agent_id)
    content = generate_skills_snapshot(agent_id)
    agent_dir = resolve_agent_dir(agent_id)
    snapshot_path = agent_dir / "SKILLS_SNAPSHOT.md"
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(content, encoding="utf-8")


def scan_skills_detailed(agent_id: str) -> list[dict[str, Any]]:
    skills: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    allowlist = _resolve_agent_skills_allowlist(agent_id)

    def _is_enabled(name: str) -> bool:
        if allowlist is None:
            return True
        return name in allowlist

    agent_skills_dir = resolve_agent_skills_dir(agent_id)
    if not agent_skills_dir.exists():
        return skills
    for skill_dir in sorted(agent_skills_dir.iterdir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        fm = _parse_skill_frontmatter(skill_md)
        if not fm:
            continue
        name = fm.get("name", skill_dir.name) or skill_dir.name
        if name in seen_names:
            continue
        seen_names.add(name)
        errs = validate_skill_frontmatter(fm, skill_dir.name)
        metadata = fm.get("metadata", {}) or {}
        nanobot_meta = metadata.get("nanobot", {}) or {}
        requires = nanobot_meta.get("requires", {}) or {}
        status = "available"
        missing_deps: list[str] = []
        for bin_name in requires.get("bins") or []:
            import shutil

            if not shutil.which(bin_name):
                missing_deps.append(f"bin:{bin_name}")
                status = "missing_deps"
        for env_name in requires.get("env") or []:
            import os

            if not os.environ.get(env_name):
                missing_deps.append(f"env:{env_name}")
                status = "missing_deps"
        if errs:
            status = "invalid"
        skill_body = ""
        try:
            text = skill_md.read_text(encoding="utf-8")
            end = text.find("---", 3)
            if end != -1:
                skill_body = text[end + 3 :].strip()[:500]
        except Exception:
            pass
        skills.append(
            {
                "name": name,
                "description": fm.get("description", "") or "",
                "version": fm.get("version", "1.0"),
                "location": f"skills/{skill_dir.name}/SKILL.md",
                "enabled": _is_enabled(name),
                "status": status,
                "missing_deps": missing_deps,
                "validation_errors": errs,
                "always": nanobot_meta.get("always", False),
                "emoji": nanobot_meta.get("emoji", ""),
                "body_preview": skill_body[:200] if skill_body else "",
            }
        )
    return skills


def scan_all_skills() -> None:
    for agent in list_agents():
        write_skills_snapshot(agent["id"])
