#!/usr/bin/env python3
"""
Pi Course Templates
====================
Turn a plain YAML file (course info + questions + point values) into a
formal, branded homework PDF and a matching solutions/grading-key PDF.

Usage:
    python3 generate.py examples/shm_homework.yaml
    python3 generate.py examples/shm_homework.yaml --outdir output --logo assets/pi_logo.png
    python3 generate.py mycontent.yaml --homework-only
    python3 generate.py mycontent.yaml --solutions-only

See README.md for the full YAML schema and a worked example.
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


def compute_totals(data: dict) -> dict:
    """Fill in each section's point subtotal, a sensible default
    points_label, and the document's grand total automatically -- so the
    author never has to add these up (or phrase them) by hand."""
    total = 0
    for s in data["sections"]:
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
    data["has_ungraded"] = any(not s.get("graded", True) for s in data["sections"])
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
    ap.add_argument("--logo", default=str(REPO_ROOT / "assets" / "pi_logo.png"),
                    help="Path to a logo image to place in the header (default: assets/pi_logo.png)")
    ap.add_argument("--outdir", default="output", help="Where finished PDFs are copied (default: output/)")
    ap.add_argument("--build", default="build", help="Scratch directory for LaTeX intermediates (default: build/)")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--homework-only", action="store_true", help="Only generate the student-facing PDF")
    group.add_argument("--solutions-only", action="store_true", help="Only generate the solutions/grading-key PDF")
    args = ap.parse_args()

    content_path = Path(args.content)
    data = yaml.safe_load(content_path.read_text(encoding="utf-8"))
    data = compute_totals(data)

    build_dir = Path(args.build)
    out_dir = Path(args.outdir)
    build_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy(TEMPLATES_DIR / "picourse_style.tex", build_dir / "picourse_style.tex")
    shutil.copy(args.logo, build_dir / "pi_logo.png")

    env = make_env()
    stem = content_path.stem

    if not args.solutions_only:
        render(env, "homework.tex.j2", data, build_dir / "homework.tex")
        pdf = compile_pdf(build_dir / "homework.tex")
        dest = out_dir / f"{stem}.pdf"
        shutil.copy(pdf, dest)
        print(f"[ok] wrote {dest}")

    if not args.homework_only:
        render(env, "solutions.tex.j2", data, build_dir / "solutions.tex")
        pdf = compile_pdf(build_dir / "solutions.tex")
        dest = out_dir / f"{stem}_solutions.pdf"
        shutil.copy(pdf, dest)
        print(f"[ok] wrote {dest}")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        print(f"[error] {e}", file=sys.stderr)
        sys.exit(1)
