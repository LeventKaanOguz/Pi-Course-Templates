# Pi Course Templates

Turn a plain YAML file into a formal, branded PDF — no LaTeX knowledge
required, no title page or scorecard to lay out by hand. One generator, three
document types, all in the same visual theme:

| `doctype:` | Produces | Example |
|---|---|---|
| `homework` | A homework set + matching solutions/grading-key PDF | `examples/shm_homework.yaml` |
| `exam` | A mock exam (T/F, multiple choice, derivations, numerics, an optional formula sheet) + solutions/grading key | `examples/shm_mock_exam.yaml` |
| `syllabus` | A program overview: session table with running totals, then per-session detail pages | `examples/vibrations_waves_syllabus.yaml` |

**This repo is Pi Course / Levent Kaan Oğuz branded out of the box** — that's
what `defaults.yaml` sets — but every one of those defaults is a plain
override away. See [Rebranding this for your own course](#rebranding-this-for-your-own-course).

## Quick start

```bash
pip install -r requirements.txt
python3 generate.py examples/shm_homework.yaml
python3 generate.py examples/shm_mock_exam.yaml
python3 generate.py examples/vibrations_waves_syllabus.yaml
```

Each produces its PDF(s) in `output/`. Requires a working TeX install with
`xelatex` (a full TeX Live install has everything needed).

```bash
python3 generate.py mycontent.yaml                    # both PDFs (homework/exam)
python3 generate.py mycontent.yaml --homework-only     # student copy only
python3 generate.py mycontent.yaml --solutions-only    # instructor copy only
python3 generate.py mycontent.yaml --logo path/to/logo.png
python3 generate.py mycontent.yaml --outdir dist --build /tmp/scratch
```

The content file's top-level `doctype:` key selects which template pair is
used (defaults to `homework` if omitted).

## Rebranding this for your own course

Every field under a content file's `meta:` falls back to `defaults.yaml` if
omitted. Out of the box that file sets:

```yaml
program: "Pi Course"
instructor: "Levent Kaan Oğuz"
logo: "assets/pi_logo.png"
```

To reuse this for your own tutoring brand or course, either:
- **Edit `defaults.yaml`** once to rebrand the whole repo (your name, your
  logo, done), or
- **Override per-file** by setting the same key under that file's own
  `meta:` block — handy if you tutor multiple subjects/brands from one repo.

Colors, fonts, and box styles live in `templates/picourse_style.tex` (see
[Customizing the look](#customizing-the-look)) — change those once and every
document type picks it up.

---

## `doctype: homework` and `doctype: exam`

These two share an identical content schema (a homework set and a mock exam
are structurally the same thing: sections of point-valued questions), so
they're documented together. The differences are just cosmetic defaults:
`exam` labels the time field "Duration" and adds a "Student Number" field
next to Name/Date; `homework` says "Estimated time" and only asks for
Name/Date.

### `meta`

```yaml
doctype: homework   # or: exam

meta:
  # program / instructor / logo fall back to defaults.yaml if omitted
  course: "Vibrations and Waves"
  title: "Homework Set 1 --- The Simple Harmonic Oscillator"
  subtitle: "Undamped SHM: Equation of Motion, General Solution, and Energy"
  estimated_time: "3 hours"            # shown next to time_label ("Estimated time" / "Duration")
  footer_label: "Homework Set 1"       # short label shown in the page footer
  instructions: |
    Raw LaTeX is fine here (\textbf{bold}, \emph{italic}, inline math $...$).
  solutions_note: |
    Shown at the top of the solutions/grading-key PDF instead.
  formula_sheet: |                     # optional -- exam doctype only, omit for homework
    A final page of reference formulas, appended after all sections.
```

### `sections`

Two section "flavors":

**A `truefalse` section:**

```yaml
- id: A
  title: "True / False"
  type: truefalse
  points_each: 2
  intro: "Circle T or F. No justification required for this section."
  questions:
    - id: A1
      text: "The angular frequency $\\omega$ depends on the amplitude."
      answer: false
      why: "Shown only in the solutions PDF."
```

**A standard section** (derivations, numerics, multiple choice, or any mix):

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
      hint: "Yellow hint box, homework PDF only. Usually omitted on exams."
      solution: "Full worked solution --- solutions PDF only."
      grading: "Point breakdown per sub-part --- solutions PDF only."
```

**A multiple-choice question** (set `qtype: mcq` on an individual question,
inside any standard section — you can freely mix MCQ and open-ended
questions in the same section):

```yaml
- id: B1
  title: "Scaling the Spring Constant"
  qtype: mcq
  points: 5
  body: "A mass-spring system has k quadrupled. What happens to the period?"
  options:
    - "It doubles"
    - "It stays the same"
    - "It is halved"
    - "It is quartered"
  correct: "C"                # the letter, shown in the solutions PDF
  solution: "Explanation shown next to the correct-answer callout."
  grading: "5 pts for the correct letter; 3 pts partial credit for ..."
```

**An ungraded "bonus" section** (standard section + `graded: false` + an
optional `disclaimer` callout):

```yaml
- id: E
  title: "For Fun"          # or "Bonus" for an exam
  graded: false
  disclaimer: "Well beyond this course --- no points, don't worry if you can't solve these."
  questions:
    - id: E1
      title: "The Relativistic Spring"
      body: "..."
      parts: ["...", "..."]
      solution: "..."        # 'points' and 'grading' are simply omitted
```

### Section-level fields

| Field | Meaning |
|---|---|
| `id`, `title` *(required)* | Section label and banner text |
| `type` | `truefalse`, or omit for a standard section |
| `graded` | `false` marks the section ungraded (default `true`) |
| `points_each` | Default per-question points for a `truefalse` section |
| `points_label` | Override the auto-generated `"(30 points)"` style label |
| `intro` | Shown above the question list in a `truefalse` section |
| `disclaimer` | Callout at the top of the section (typically ungraded/bonus) |
| `pagebreak_after` | `true` forces a page break after this section. **Use sparingly** — see the note below |
| `questions` *(required)* | The list of questions |

> **A note on `pagebreak_after`:** forcing a page break is only safe once you
> know roughly how much content precedes it (e.g. right before a distinctly
> "bonus"/final section, after content that reliably already fills most of a
> page). Used on a section whose length varies, it can strand the last
> line or two of the *previous* section alone on an otherwise-blank page. The
> shared style already sets aggressive widow/orphan penalties and a
> `\needspace` guard before every question header to avoid this in the
> common case — prefer leaving `pagebreak_after` off and letting content flow
> naturally unless you've checked the rendered output.

### Question-level fields

| Field | Meaning |
|---|---|
| `id` *(required)* | Short label (`B1`, `C2`, ...) |
| `title` | Question title (standard sections) |
| `text` | The statement (T/F sections only) |
| `points` | Point value. Omit for an ungraded question — prints `[not graded]` |
| `qtype` | `mcq` for multiple choice; omit for the default open/derivation style |
| `body` | Optional paragraph shown before the sub-parts / options |
| `parts` | List of strings, auto-numbered (a), (b), (c)... (open questions) |
| `options` | List of strings, auto-lettered (A), (B), (C)... (`qtype: mcq` only) |
| `correct` | The correct letter, e.g. `"B"` (`qtype: mcq` only) |
| `hint` | Yellow hint box — homework/exam PDF only |
| `answer` | `true`/`false` (T/F sections only) |
| `why` | Explanation — solutions PDF only (T/F sections only) |
| `solution` | Full worked solution / MCQ explanation — solutions PDF only |
| `grading` | Point breakdown — solutions PDF only |

**Points and totals are computed automatically** from the `points` you give
each question — section subtotals and the grand total on the scorecard
always stay in sync; add or remove a question and the numbers update
themselves next time you run `generate.py`.

---

## `doctype: syllabus`

A single document (no solutions counterpart): a "Program at a Glance" table
with running subtotals by group, followed by one detail page per session,
and a closing note.

```yaml
doctype: syllabus

meta:
  course: "Vibrations and Waves, KU Leuven"
  title: "Vibrations and Waves"
  subtitle: "Exam Preparation Program"
  format_label: "14 sessions"
  footer_label: "Vibrations and Waves Exam Prep"
  intro: |
    Paragraph shown right under the Instructor/Course/Format line.
  transition_note: |
    Optional short paragraph shown right after the table (e.g. "Session 1 is
    already complete...").
  closing_title: "The Goal"          # defaults to "The Goal" if omitted
  closing_text: |
    Closing paragraph, shown on its own page.
  sign_off: "Levent Kaan Oğuz"
  group_labels:
    topics: "Topic sessions total"     # subtotal-row label for group: topics
    practice: "Exam practice total"    # subtotal-row label for group: practice

sessions:
  - number: 1
    title: "Simple Harmonic Motion \\& Energy"
    hours: 2.5
    status: "Completed"        # optional; renders as a green badge in both places
    description: |
      Shown on that session's detail page. Raw LaTeX/math is fine.
  - number: 2
    title: "The Simple Pendulum"
    hours: 1
    description: |
      ...
  - number: 13
    title: "Exam Practice A --- 4 Past Exams"
    hours: 3
    group: practice             # starts a new subtotal group
    description: |
      ...
```

**Grouping and subtotals:** every session belongs to a `group` (default
`"topics"` if omitted). A subtotal row is inserted automatically wherever the
group changes, labeled from `meta.group_labels` (falling back to
`"<Group> total"` if you don't define one), followed by a `Program total` row
at the very end — all computed from each session's `hours`, never typed in
by hand. This is exactly what reproduces the original syllabus's "Topic
sessions total" / "Exam practice total" / "Program total" rows: sessions 1–12
default to `group: topics`, sessions 13–14 set `group: practice`.

### Session fields

| Field | Meaning |
|---|---|
| `number`, `title`, `hours` *(required)* | Row number, session title, duration in hours (decimals like `2.5` are fine) |
| `status` | Optional badge text (e.g. `"Completed"`), shown in green in both the table and that session's detail heading |
| `group` | Which subtotal group this session belongs to (default `"topics"`) |
| `description` *(required)* | The session's detail-page paragraph(s) |

---

## Customizing the look

- **Logo:** replace `assets/pi_logo.png`, set `logo:` in `defaults.yaml`, set
  `meta.logo` in a specific content file, or pass `--logo path/to/logo.png`
  for a one-off run. Keep it roughly square-to-portrait; it's placed at a
  fixed 2.1 cm width.
- **Colors / boxes:** edit `templates/picourse_style.tex`. The palette is a
  block of `xcolor` definitions at the top (`piblue`, `pired`, `pigold`,
  `pigreen`, plus the background/text pairs used by each box type) — change
  those and every banner, box, and rule updates together, across all three
  document types.
- **Question / T-F rendering:** edit the Jinja macros in
  `templates/macros.tex.j2` — shared by the homework and exam templates, so a
  change applies to both at once.
- **Syllabus table / session headings:** edit `templates/syllabus.tex.j2`
  directly, or the `\pchbar` / `\sessionhead` commands in
  `picourse_style.tex`.

## Repository structure

```
pi-course-templates/
├── generate.py                     # YAML -> PDF build script (all 3 doctypes)
├── defaults.yaml                   # brand defaults: program / instructor / logo
├── requirements.txt
├── templates/
│   ├── picourse_style.tex          # colors, fonts, header/footer, box styles
│   ├── macros.tex.j2               # shared question/T-F/MCQ rendering logic
│   ├── homework.tex.j2             # doctype: homework (student copy)
│   ├── solutions.tex.j2            # doctype: homework (solutions/grading key)
│   ├── exam.tex.j2                 # doctype: exam (student copy)
│   ├── exam_solutions.tex.j2       # doctype: exam (solutions/grading key)
│   └── syllabus.tex.j2             # doctype: syllabus (single document)
├── assets/
│   └── pi_logo.png                 # default logo
├── examples/
│   ├── shm_homework.yaml           (+ rendered .pdf pair)
│   ├── shm_mock_exam.yaml          (+ rendered .pdf pair)
│   └── vibrations_waves_syllabus.yaml (+ rendered .pdf)
└── output/                         # generated PDFs land here (git-ignored)
```

## How this works under the hood

`generate.py` loads the YAML, merges in `defaults.yaml`, computes point
subtotals/totals (or the syllabus's session-group subtotals), and renders the
matching Jinja2 template(s) into `.tex` files. Jinja2's delimiters are
remapped (`\VAR{ }`, `\BLOCK{ }`, `\#{ }`) so they don't collide with LaTeX's
own use of `{ }`, `%`, and `#` — the standard approach for mixing Jinja2 with
LaTeX. The resulting `.tex` files are compiled with `xelatex` (run twice, so
page-count references resolve), and the finished PDFs are copied into
`output/`.

## A note on writing LaTeX-flavored YAML

Every text field is inserted into the LaTeX source verbatim, so inline math
(`$x^2$`), `\textbf{}`, `\emph{}`, etc. all work directly. Two practical tips:

- Use YAML's literal block scalar (`|`) for any field with backslashes or
  math, e.g. `body: |` followed by an indented block. Plain (unquoted) YAML
  scalars also preserve backslashes literally, but block scalars are safest
  for anything longer than one line.
- Avoid YAML double-quoted strings (`"..."`) for LaTeX-heavy text — YAML
  interprets backslashes as escape sequences inside double quotes, which
  mangles things like `"$\omega$"`. Single-quoted, unquoted, or block scalars
  don't have this problem.

## Requirements

- Python 3.8+, `PyYAML`, `Jinja2` (see `requirements.txt`)
- A TeX distribution providing `xelatex` with: `fontspec`, `xcolor`,
  `colortbl`, `booktabs`, `tabularx`, `tcolorbox` (`skins`, `breakable`),
  `graphicx`, `enumitem`, `titlesec`, `fancyhdr`, `lastpage`, `needspace`,
  `amsmath`, `amssymb`, `parskip`, `ragged2e`, `hyperref` — all included in a
  full TeX Live install.
- The `Liberation Sans` font (widely available; swap `\setmainfont{}` in
  `picourse_style.tex` for something else if you'd rather).

## License

MIT — see `LICENSE`. Use this for your own course materials freely.
