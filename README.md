# Pi Course Templates

Turn a plain YAML file — just the questions and how many points each is worth —
into a fully branded, formal **homework PDF** and a matching **solutions &
grading-key PDF**, both in the Pi Course theme (logo, colors, instructions
box, auto-computed scorecard, hint boxes, "for fun / ungraded" boxes, and a
per-question grading breakdown).

You write the content. The template handles the title page, subtitle,
instructor line, course name, instructions section, estimated time, section
banners, point totals, and the scorecard table.

| Input | Output |
|---|---|
| `examples/shm_homework.yaml` | `output/shm_homework.pdf` (student copy) |
| | `output/shm_homework_solutions.pdf` (instructor copy, with worked solutions + grading breakdown) |

## Quick start

```bash
pip install -r requirements.txt
python3 generate.py examples/shm_homework.yaml
```

That's it — `output/shm_homework.pdf` and `output/shm_homework_solutions.pdf`
appear. Requires a working TeX install with `xelatex` (TeX Live is fine) since
PDFs are typeset via LaTeX, not just laid out as plain text.

```bash
python3 generate.py mycontent.yaml                       # both PDFs
python3 generate.py mycontent.yaml --homework-only        # student copy only
python3 generate.py mycontent.yaml --solutions-only        # instructor copy only
python3 generate.py mycontent.yaml --logo assets/other_logo.png
python3 generate.py mycontent.yaml --outdir dist --build /tmp/scratch
```

## Writing a homework file

A content file has two top-level keys: `meta` (course/document info) and
`sections` (the actual homework).

### `meta`

```yaml
meta:
  program: "Pi Course"                 # your brand / tutoring program name
  course: "Vibrations and Waves"       # the course this homework is for
  instructor: "Levent Kaan Oğuz"
  title: "Homework Set 1 --- The Simple Harmonic Oscillator"
  subtitle: "Undamped SHM: Equation of Motion, General Solution, and Energy"
  estimated_time: "3 hours"
  footer_label: "Homework Set 1"       # short label shown in the page footer
  instructions: |
    Whatever you want students to read before starting. Raw LaTeX is fine here
    (\textbf{bold}, \emph{italic}, inline math with $...$).
  solutions_note: |
    Same idea, but shown at the top of the solutions/grading-key PDF instead
    (e.g. instructions to a TA on how to use the grading breakdowns).
```

### `sections`

A list of sections, rendered in order, each becoming a full-width colored
banner in the PDF. Two section "flavors" exist:

**1. A `truefalse` section** (a simple T/F block):

```yaml
- id: A
  title: "True / False"
  type: truefalse
  points_each: 2                       # default points per question
  intro: "Circle T or F. No justification required for this section."
  questions:
    - id: A1
      text: "The angular frequency $\\omega$ depends on the amplitude."
      answer: false                    # true / false
      why: "Explanation shown only in the solutions PDF."
```

**2. A standard section** (derivations, numerics, or a mix — anything with
sub-parts, hints, and worked solutions):

```yaml
- id: B
  title: "Derivations"
  questions:
    - id: B1
      title: "From Hooke's Law to the Equation of Motion"
      points: 8
      body: "Optional intro text/context shown before the sub-parts."
      parts:
        - "Starting from Hooke's Law and Newton's Second Law, ..."
        - "Rewrite it in the standard form ..."
      hint: "Shown in a yellow hint box on the homework PDF only."
      solution: "Full worked solution --- shown only in the solutions PDF."
      grading: "Point breakdown per sub-part --- shown only in the solutions PDF."
```

**An ungraded "bonus" section** (exactly like a standard section, but add
`graded: false` and an optional `disclaimer` shown in a red callout box at
the top of the section):

```yaml
- id: E
  title: "For Fun"
  graded: false
  disclaimer: "Well beyond this course --- no points, don't worry if you can't solve these."
  questions:
    - id: E1
      title: "The Relativistic Spring"
      body: "..."
      parts: ["...", "..."]
      solution: "..."   # 'points' and 'grading' are simply omitted
```

### Section-level fields (all optional unless noted)

| Field | Meaning |
|---|---|
| `id` *(required)* | Short section label (`A`, `B`, ...) used in headers and question numbering |
| `title` *(required)* | Section name shown in the banner |
| `type` | `truefalse` or omit for a standard section |
| `graded` | `false` marks the section ungraded (default `true`) |
| `points_each` | Default per-question points for a `truefalse` section |
| `points_label` | Override the auto-generated `"(30 points)"` style label |
| `intro` | Shown above the question list in a `truefalse` section |
| `disclaimer` | Red callout shown at the top of the section (typically for ungraded/bonus sections) |
| `pagebreak_after` | `true` inserts a page break after this section |
| `questions` *(required)* | The list of questions (schema above) |

### Question-level fields

| Field | Meaning |
|---|---|
| `id` *(required)* | Short label (`B1`, `C2`, ...) |
| `title` | Question title (standard sections) |
| `text` | The statement (T/F sections only) |
| `points` | Point value. Omit entirely for an ungraded question — the PDF will print `[not graded]` |
| `body` | Optional paragraph shown before the lettered sub-parts |
| `parts` | List of strings, auto-numbered (a), (b), (c)... |
| `hint` | Yellow hint box — homework PDF only |
| `answer` | `true`/`false` (T/F sections only) |
| `why` | Explanation — solutions PDF only (T/F sections only) |
| `solution` | Full worked solution — solutions PDF only |
| `grading` | Point breakdown — solutions PDF only |

**Points and totals are computed automatically** — every section subtotal and
the grand total on the scorecard are summed from the `points` you give each
question, so you never edit a total by hand. Add a question, and the numbers
update themselves next time you run `generate.py`.

### A note on LaTeX content

Every text field (`body`, `hint`, `solution`, `instructions`, ...) is inserted
into the LaTeX source verbatim, so you can freely use inline math (`$x^2$`),
`\textbf{}`, `\emph{}`, `\begin{itemize}...\end{itemize}`, etc. Two practical
tips:

- Use YAML's literal block scalar (`|`) for any field containing backslashes
  or math, e.g. `body: |` followed by an indented block. Plain (unquoted)
  YAML scalars also preserve backslashes literally, but block scalars are
  safest for anything longer than one line.
- Avoid YAML double-quoted strings (`"..."`) for LaTeX-heavy text — YAML
  interprets backslashes as escape sequences inside double quotes, which
  will mangle things like `"$\omega$"`. Single-quoted or unquoted/block
  scalars don't have this problem.

## Customizing the look

- **Logo:** replace `assets/pi_logo.png` (or pass `--logo path/to/logo.png`).
  Keep it roughly square-to-portrait; it's placed at a fixed 2.1 cm width.
- **Colors / boxes:** edit `templates/picourse_style.tex`. The palette lives
  at the top as `xcolor` definitions (`piblue`, `pired`, `pigold`, plus the
  background/text pairs used by each box type) — change those and every box,
  banner, and rule updates together.
- **Layout of a single question / the T/F table:** edit the Jinja macros in
  `templates/macros.tex.j2` — both `homework.tex.j2` and `solutions.tex.j2`
  share these, so a change applies to both PDFs at once.

## Repository structure

```
pi-course-templates/
├── generate.py                  # YAML -> PDF build script
├── requirements.txt
├── templates/
│   ├── picourse_style.tex       # colors, fonts, header/footer, box styles
│   ├── macros.tex.j2            # shared question/T-F rendering logic
│   ├── homework.tex.j2          # student-facing document
│   └── solutions.tex.j2         # instructor-facing document
├── assets/
│   └── pi_logo.png              # default logo
├── examples/
│   └── shm_homework.yaml        # full worked example (SHM homework set)
└── output/                      # generated PDFs land here (git-ignored)
```

## How this works under the hood

`generate.py` loads the YAML, computes point subtotals/totals, and renders
two Jinja2 templates into `.tex` files. Jinja2's delimiters are remapped
(`\VAR{ }`, `\BLOCK{ }`, `\#{ }`) so they don't collide with LaTeX's own use
of `{ }`, `%`, and `#` — this is the standard approach for mixing Jinja2 with
LaTeX. The resulting `.tex` files are compiled with `xelatex` (run twice, so
page-count references resolve), and the finished PDFs are copied into
`output/`.

## Requirements

- Python 3.8+
- A TeX distribution providing `xelatex` with the packages: `fontspec`,
  `xcolor`, `colortbl`, `booktabs`, `tabularx`, `tcolorbox` (with the `skins`
  and `breakable` libraries), `graphicx`, `enumitem`, `titlesec`, `fancyhdr`,
  `lastpage`, `needspace`, `amsmath`, `amssymb`, `parskip`, `ragged2e`,
  `hyperref`. All of these ship with a full TeX Live install.
- The `Liberation Sans` font (widely available; swap `\setmainfont{}` in
  `picourse_style.tex` if you'd rather use something else).

## License

MIT — see `LICENSE`. Use this for your own course materials freely.
