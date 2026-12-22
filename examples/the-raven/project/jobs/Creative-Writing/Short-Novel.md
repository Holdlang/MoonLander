---
id: short-novel
category: Creative-Writing
name: Short Novel
description: "Plan and draft a short novel with a chosen genre, length, POV and tone."
triggers: [novel, story, fiction, write, chapter, plot, character]
requires_research: false
questions:
  - id: genre
    prompt: Genre?
    type: text
    default: general
  - id: length_words
    prompt: Target length in words?
    type: int
    default: 5000
  - id: pov
    prompt: Point of view?
    type: choice
    choices: [first, third-limited, third-omniscient]
    default: third-limited
  - id: tone
    prompt: Tone (optional)?
    type: text
---
# Short Novel — The Raven Example

## Steps
1. Define premise, protagonist, conflict and stakes for The Raven Example.
2. Outline the arc in beats (hook, rising action, turn, climax, resolution) sized for `length_words` words.
3. Sketch the main characters and the `pov` conventions.
4. Draft scene by scene in the chosen `genre` and `tone`, keeping the word budget in mind.
5. Revise for continuity, pacing and voice; cut filler.
6. Deliver the finished draft plus a short synopsis and any open threads.

## Project Answers

- **genre** — Genre?: `horror`
- **length_words** — Target length in words?: `500`
- **pov** — Point of view?: `third-omniscient`
- **tone** — Tone (optional)?: `Lovecraftian gothic horror`
