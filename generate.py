#!/usr/bin/env python3
"""
Pi Course Templates
====================
Turn a plain YAML file (course info + content) into a formal, branded PDF --
a homework set (+ matching solutions/grading key), a program syllabus, or a
mock exam (+ matching solutions/grading key) -- all in the same visual theme.

Usage:
    python3 generate.py examples/shm_homework.yaml
    python3 generate.py examples/vibrations_waves_syllabus.yaml
    python3 generate.py examples/shm_mock_exam.yaml --outdir output
    python3 generate.py mycontent.yaml --homework-only     # skip the solutions PDF
    python3 generate.py mycontent.yaml --solutions-only    # skip the student PDF
    python3 generate.py mycontent.yaml --logo path/to/logo.png

The file's top-level `doctype:` key selects the template pair:
    doctype: homework   ->  templates/homework.tex.j2   + templates/solutions.tex.j2
    doctype: syllabus   ->  templates/syllabus.tex.j2    (single document)
    doctype: exam       ->  templates/exam.tex.j2        + templates/exam_solutions.tex.j2
(defaults to "homework" if omitted, for backwards compatibility)

Every field under `meta:` falls back to defaults.yaml if omitted -- out of
the box that means "Pi Course" / "Levent Kaan Oğuz" / the bundled logo, but
anyone can override any of it per-file (or replace defaults.yaml wholesale
to rebrand the whole repo). See README.md for the full schema reference.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader

REPO_ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = REPO_ROOT / "templates"
DEFAULTS_PATH = REPO_ROOT / "defaults.yaml"

# doctype -> (student-facing template, solutions template or None)
DOCTYPE_TEMPLATES = {
    "homework": ("homework.tex.j2", "solutions.tex.j2"),
    "exam": ("exam.tex.j2", "exam_solutions.tex.j2"),
    "syllabus": ("syllabus.tex.j2", None),
}

# per-doctype default wording for meta fields the author didn't set
DOCTYPE_META_DEFAULTS = {
    "homework": {"time_label": "Estimated time"},
    "exam": {"time_label": "Duration", "id_label": "Student Number"},
    "syllabus": {},
}


def make_env() -> Environment:
    """A Jinja2 environment reconfigured so its delimiters don't collide
    with LaTeX's own use of { }, %, and #."""
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        line_statement_prefix="%%",
        line_comment_prefix="%#",
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
    )


def load_defaults() -> dict:
    if DEFAULTS_PATH.exists():
        return yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8")) or {}
    return {}


def apply_defaults(data: dict, defaults: dict, doctype: str) -> dict:
    meta = data.setdefault("meta", {})
    for k, v in defaults.items():
        meta.setdefault(k, v)
    for k, v in DOCTYPE_META_DEFAULTS.get(doctype, {}).items():
        meta.setdefault(k, v)
    return data


def compute_question_totals(data: dict) -> dict:
    """Fill in each section's point subtotal, a sensible default
    points_label, and the document's grand total automatically (used by
    both the 'homework' and 'exam' doctypes)."""
    total = 0
    for s in data.get("sections", []):
        graded = s.get("graded", True)
        if s.get("type") == "truefalse":
            pts_each = s.get("points_each", 1)
            subtotal = sum(q.get("points", pts_each) for q in s["questions"])
        else:
            subtotal = sum(q.get("points", 0) or 0 for q in s["questions"])
        s["subtotal"] = subtotal

        if not s.get("points_label"):
            if not graded:
                s["points_label"] = "ungraded --- not part of your score"
            elif s.get("type") == "truefalse":
                pts_each = s.get("points_each", 1)
                s["points_label"] = f"{pts_each} points each --- {subtotal} total"
            else:
                s["points_label"] = f"{subtotal} points"

        if graded:
            total += subtotal
    data["total_points"] = total
    data["has_ungraded"] = any(not s.get("graded", True) for s in data.get("sections", []))
    return data


def fmt_hours(h) -> str:
    if h is None:
        return ""
    h = float(h)
    if h == int(h):
        return f"{int(h)}h"
    return f"{h:g}h"


def fmt_duration(h) -> str:
    if h is None:
        return ""
    h = float(h)
    label = f"{int(h)}" if h == int(h) else f"{h:g}"
    unit = "hour" if h == 1 else "hours"
    return f"{label} {unit}"


def compute_syllabus_table(data: dict) -> dict:
    """Flatten sessions into a list of table rows (session / subtotal /
    total), grouping consecutive sessions that share a `group` key and
    inserting a subtotal row whenever the group changes -- e.g. a "Topic
    sessions total" row right before the "Exam Practice" sessions begin,
    then a "Exam practice total" row, then the grand "Program total"."""
    sessions = data.get("sessions", [])
    group_labels = data.get("meta", {}).get("group_labels", {})
    rows = []
    group_hours = {}
    for i, s in enumerate(sessions):
        g = s.get("group", "topics")
        s["group"] = g
        s["number_padded"] = f"{int(s['number']):02d}"
        s["detail_label"] = s.get("status") or fmt_duration(s.get("hours"))
        rows.append({"kind": "session", **s})
        group_hours[g] = group_hours.get(g, 0) + (s.get("hours") or 0)
        next_g = sessions[i + 1].get("group", "topics") if i + 1 < len(sessions) else None
        if next_g != g:
            label = group_labels.get(g, f"{g.title()} total")
            rows.append({"kind": "subtotal", "label": label, "hours": group_hours[g]})
    total_hours = sum(group_hours.values())
    rows.append({"kind": "total", "label": "Program total", "hours": total_hours})
    data["table_rows"] = rows
    data["program_total_hours"] = total_hours
    return data


def render(env: Environment, template_name: str, context: dict, out_path: Path):
    tpl = env.get_template(template_name)
    out_path.write_text(tpl.render(**context), encoding="utf-8")


def compile_pdf(tex_path: Path) -> Path:
    """Run xelatex twice (so cross-references / page counts resolve)."""
    last_result = None
    for _ in range(2):
        last_result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", tex_path.name],
            cwd=tex_path.parent,
            capture_output=True,
            text=True,
        )
    pdf_path = tex_path.with_suffix(".pdf")
    if last_result.returncode != 0 or not pdf_path.exists():
        log_tail = last_result.stdout[-4000:] if last_result else ""
        raise RuntimeError(
            f"xelatex failed while compiling {tex_path.name}.\n"
            f"--- last log output ---\n{log_tail}"
        )
    return pdf_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("content", help="Path to a YAML content file (see README.md for schema)")
    ap.add_argument("--logo", default=None,
                    help="Path to a logo image (overrides meta.logo / defaults.yaml for this run)")
    ap.add_argument("--outdir", default="output", help="Where finished PDFs are copied (default: output/)")
    ap.add_argument("--build", default="build", help="Scratch directory for LaTeX intermediates (default: build/)")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--homework-only", action="store_true", help="Only generate the student-facing PDF (homework/exam doctypes)")
    group.add_argument("--solutions-only", action="store_true", help="Only generate the solutions/grading-key PDF (homework/exam doctypes)")
    args = ap.parse_args()

    content_path = Path(args.content)
    data = yaml.safe_load(content_path.read_text(encoding="utf-8"))
    doctype = data.get("doctype", "homework")
    if doctype not in DOCTYPE_TEMPLATES:
        print(f"[error] unknown doctype '{doctype}'; expected one of {list(DOCTYPE_TEMPLATES)}", file=sys.stderr)
        sys.exit(1)

    data = apply_defaults(data, load_defaults(), doctype)

    if doctype in ("homework", "exam"):
        data = compute_question_totals(data)
    elif doctype == "syllabus":
        data = compute_syllabus_table(data)

    build_dir = Path(args.build)
    out_dir = Path(args.outdir)
    build_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    logo_path = args.logo or data["meta"].get("logo") or str(REPO_ROOT / "assets" / "pi_logo.png")
    logo_path = Path(logo_path)
    if not logo_path.is_absolute() and not logo_path.exists():
        # allow logo paths in the YAML to be given relative to the repo root
        logo_path = REPO_ROOT / logo_path

    shutil.copy(TEMPLATES_DIR / "picourse_style.tex", build_dir / "picourse_style.tex")
    shutil.copy(logo_path, build_dir / "pi_logo.png")

    env = make_env()
    env.filters["fmt_hours"] = fmt_hours
    env.filters["fmt_duration"] = fmt_duration
    stem = content_path.stem

    student_tpl, solutions_tpl = DOCTYPE_TEMPLATES[doctype]

    if not args.solutions_only:
        render(env, student_tpl, data, build_dir / "doc.tex")
        pdf = compile_pdf(build_dir / "doc.tex")
        dest = out_dir / f"{stem}.pdf"
        shutil.copy(pdf, dest)
        print(f"[ok] wrote {dest}")

    if solutions_tpl and not args.homework_only:
        render(env, solutions_tpl, data, build_dir / "doc_solutions.tex")
        pdf = compile_pdf(build_dir / "doc_solutions.tex")
        dest = out_dir / f"{stem}_solutions.pdf"
        shutil.copy(pdf, dest)
        print(f"[ok] wrote {dest}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        print(f"[error] {e}", file=sys.stderr)
        sys.exit(1)
