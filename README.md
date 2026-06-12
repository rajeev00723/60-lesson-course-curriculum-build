# Course Build Kit — How to Use These Files

This is your starting kit for the 60-lesson course. Three things matter: a **fixed
lesson template** so every post has the same shape, a **per-day repo workflow** so code
ships alongside posts, and a **free-then-paid** release plan.

## Files in this kit

| File | What it is |
|---|---|
| `_LESSON_TEMPLATE.md` | The skeleton to copy for every one of the 60 lessons. Fill the `{{placeholders}}`. |
| `day-01-why-background-jobs.md` | A fully worked lesson — your reference for tone, depth, and pacing. |
| `day-05-anatomy-of-a-job-queue.md` | A diagram-heavy worked lesson — your reference for architectural lessons. |

## The per-lesson workflow (do this for each day)

1. `cp _LESSON_TEMPLATE.md day-NN-slug.md`
2. Write it as the **author**.
3. Switch hats: actually do the **Daily Coding Constraint** as a **learner**. If
   anything is unclear or doesn't run, the lesson is wrong — fix it.
4. Commit the working code to the repo and tag it `day-NN`.
5. Paste the Markdown into Substack, set access (free for Days 1–10, paid after),
   schedule, publish.

## Diagrams — important

**Substack does not render Mermaid (or any diagram code) — for any diagram type.**
It only renders standard Markdown plus images you upload. So every diagram must be an
image in the published post.

This kit handles that for you. Each diagram ships in three forms:

- `images/*.png` — **upload these to Substack.** High-resolution, ready to drop in.
- `svg/*.svg` — the editable vector source (scales crisply; good for the GitHub repo).
- The ` ```mermaid ` block kept inside each lesson `.md` — for the **GitHub repo only**,
  where it renders natively and stays editable. A comment above each block tells you
  which PNG to upload in its place on Substack.

In each lesson `.md`, every diagram now has an `![diagram](images/…png)` line marking
exactly where the image goes, directly above the Mermaid source. When pasting into
Substack: upload the named PNG at that spot and delete the Mermaid block.

To re-render a PNG after editing an SVG:
`python3 -c "import cairosvg; cairosvg.svg2png(url='svg/NAME.svg', write_to='images/NAME.png', output_width=1360, background_color='white')"`

## Release plan

- **Days 1–10 (Module 1): FREE.** This is your audience-builder and quality proof.
  Foundations are the natural free sample.
- **Days 11–60 (Modules 2–6): PAID.** Gate behind a Substack paid tier once Module 1
  has readers who've seen the quality.
- **Build a buffer:** draft all of Module 1 (10 lessons + 10 repo tags) *before*
  publishing Day 1, so a daily cadence doesn't break you.

## Companion repo structure

```
async-jobs/
├── README.md          # links back to the Substack; run instructions
├── main.py            # grows over the course
├── models.py
├── ...
└── (one git tag per day: day-01, day-02, …, day-60)
```

Readers clone once and `git checkout day-NN` to match any lesson.
