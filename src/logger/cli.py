"""
CLI interface for Hamsta Logger.

Usage:
    python -m logger.cli list
    python -m logger.cli new "CWMUN Singapore 2026" --deadline 22/04/2026
    python -m logger.cli log <id> "Session 1" "Attended intro session" --place Singapore
    python -m logger.cli show <id>
    python -m logger.cli export <id> --out status_tracker.md

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

from __future__ import annotations

import argparse
import sys
from typing import List

from .config import Config
from .core import LoggerCore


# ── colour helpers (no external deps) ──────────────────────────────────────

_RESET  = "\033[0m"
_BOLD   = "\033[1m"
_CYAN   = "\033[96m"
_GREEN  = "\033[92m"
_YELLOW = "\033[93m"
_RED    = "\033[91m"
_GREY   = "\033[90m"


def _c(text: str, colour: str) -> str:
    return f"{colour}{text}{_RESET}"


def _banner() -> str:
    return (
        f"\n{_CYAN}"
        "╔══════════════════════════════════════════╗\n"
        "║        HAMSTA LOGGER  v1.0.0             ║\n"
        "║   Real-time Project Status Tracker       ║\n"
        "╚══════════════════════════════════════════╝"
        f"{_RESET}\n"
    )


# ── subcommand handlers ────────────────────────────────────────────────────

def _resolve_project(core: LoggerCore, id_prefix: str):
    project = core.get_project(id_prefix)
    if project:
        return project
    for p in core.list_projects():
        if p.id.startswith(id_prefix):
            return p
    return None


def cmd_list(core: LoggerCore, _args) -> int:
    projects = core.list_projects()
    if not projects:
        print(_c("No projects found.  Run: hamsta-logger new \"My Project\"", _GREY))
        return 0
    print(_c(f"{'ID':10}  {'NAME':30}  {'PROGRESS':8}  {'DEADLINE':12}  {'DAYS LEFT':9}", _BOLD))
    print("─" * 76)
    for p in projects:
        days = p.days_until_deadline()
        days_str = f"{days}d" if days is not None else "—"
        colour = _GREEN if (days or 999) > 14 else _YELLOW if (days or 999) > 3 else _RED
        print(
            f"{p.id[:8]}  "
            f"{p.name[:30]:30}  "
            f"{p.overall_progress:>7}%  "
            f"{p.deadline:>12}  "
            f"{_c(days_str, colour):>9}"
        )
    return 0


def cmd_new(core: LoggerCore, args) -> int:
    p = core.create_project(args.name, args.description, args.deadline)
    print(_c(f"[CREATED]", _GREEN), f"{p.name}  —  ID: {p.id}")
    return 0


def cmd_log(core: LoggerCore, args) -> int:
    project = _resolve_project(core, args.project_id)
    if not project:
        print(_c(f"[ERROR] Project not found: {args.project_id}", _RED))
        return 1
    tags: List[str] = args.tags or []
    entry = core.add_log_entry(
        project, args.title, args.content,
        args.category, tags, args.place,
    )
    print(_c("[LOGGED]", _GREEN))
    print(entry.stamp.render())
    return 0


def cmd_show(core: LoggerCore, args) -> int:
    project = _resolve_project(core, args.project_id)
    if not project:
        print(_c(f"[ERROR] Project not found: {args.project_id}", _RED))
        return 1
    print(core.export_markdown(project))
    return 0


def cmd_export(core: LoggerCore, args) -> int:
    project = _resolve_project(core, args.project_id)
    if not project:
        print(_c(f"[ERROR] Project not found: {args.project_id}", _RED))
        return 1
    md = core.export_markdown(project)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(md)
        print(_c(f"[EXPORTED] {args.out}", _GREEN))
    else:
        print(md)
    return 0


def cmd_phase_add(core: LoggerCore, args) -> int:
    project = _resolve_project(core, args.project_id)
    if not project:
        print(_c(f"[ERROR] Project not found: {args.project_id}", _RED))
        return 1
    phase = core.add_phase(project, args.name, args.priority, args.window)
    print(_c(f"[PHASE ADDED]", _GREEN), f"{phase.name}  —  ID: {phase.id[:8]}")
    return 0


def cmd_risk_add(core: LoggerCore, args) -> int:
    project = _resolve_project(core, args.project_id)
    if not project:
        print(_c(f"[ERROR] Project not found: {args.project_id}", _RED))
        return 1
    risk = core.add_risk(project, args.level.upper(), args.description, args.mitigation)
    print(_c(f"[RISK ADDED]", _YELLOW), f"[{risk.level}] {risk.description[:60]}")
    return 0


# ── entry point ────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hamsta-logger",
        description="Hamsta Logger — Project Status Tracker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  hamsta-logger new \"CWMUN 2026\" --deadline 22/04/2026\n"
            "  hamsta-logger list\n"
            "  hamsta-logger log <id> \"Session 1\" \"Attended intro...\"\n"
            "  hamsta-logger export <id> --out status_tracker.md\n"
        ),
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # list
    sub.add_parser("list", help="List all projects")

    # new
    p_new = sub.add_parser("new", help="Create a new project")
    p_new.add_argument("name")
    p_new.add_argument("--deadline", default="", metavar="DD/MM/YYYY")
    p_new.add_argument("--description", default="")

    # log
    p_log = sub.add_parser("log", help="Add a journal log entry")
    p_log.add_argument("project_id")
    p_log.add_argument("title")
    p_log.add_argument("content")
    p_log.add_argument("--category", default="General")
    p_log.add_argument("--place", default=None)
    p_log.add_argument("--tags", nargs="*", default=[])

    # show
    p_show = sub.add_parser("show", help="Print project as Markdown")
    p_show.add_argument("project_id")

    # export
    p_exp = sub.add_parser("export", help="Export project to Markdown file")
    p_exp.add_argument("project_id")
    p_exp.add_argument("--out", default=None, metavar="FILE")

    # phase add
    p_pa = sub.add_parser("phase-add", help="Add a phase to a project")
    p_pa.add_argument("project_id")
    p_pa.add_argument("name")
    p_pa.add_argument("--priority", default="Medium",
                      choices=["Critical", "High", "Medium", "Low"])
    p_pa.add_argument("--window", default="", metavar="TARGET_WINDOW")

    # risk add
    p_ra = sub.add_parser("risk-add", help="Add a risk to a project")
    p_ra.add_argument("project_id")
    p_ra.add_argument("level", choices=["HIGH", "MEDIUM", "LOW"])
    p_ra.add_argument("description")
    p_ra.add_argument("--mitigation", default="")

    return parser


def main(argv=None) -> int:
    print(_banner())
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    core = LoggerCore()
    dispatch = {
        "list":      cmd_list,
        "new":       cmd_new,
        "log":       cmd_log,
        "show":      cmd_show,
        "export":    cmd_export,
        "phase-add": cmd_phase_add,
        "risk-add":  cmd_risk_add,
    }
    handler = dispatch.get(args.command)
    if handler:
        return handler(core, args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
