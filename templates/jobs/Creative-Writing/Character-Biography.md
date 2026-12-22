---
id: character-biography
category: Creative-Writing
name: Character Biography
description: Create a character profile with background, motivations, relationships and timeline.
triggers: [character, biography, profile, backstory, cast, persona]
requires_research: false
questions:
  - id: genre
    prompt: Genre or setting type?
    type: text
    default: general
  - id: role
    prompt: Character role?
    type: choice
    choices: [protagonist, antagonist, supporting, ensemble]
    default: protagonist
  - id: setting
    prompt: Era, place, or world (optional)?
    type: text
    default: ""
  - id: depth
    prompt: Biography depth?
    type: choice
    choices: [short, standard, detailed]
    default: standard
  - id: length_words
    prompt: Target length in words?
    type: int
    default: 800
  - id: include_relationships
    prompt: Include relationships and conflicts?
    type: bool
    default: yes
  - id: include_timeline
    prompt: Include a formative-events timeline?
    type: bool
    default: yes
  - id: include_secrets
    prompt: Include secrets and hidden motivations?
    type: bool
    default: yes
---
# Character Biography — {{project_name}}

## Steps
1. Clarify the character's `role`, `genre`, `setting`, story constraints, and what the biography will be used for.
2. Define identity, appearance, voice, mannerisms, background, goals, motivations, flaws, fears, and core contradiction.
3. When `include_timeline` is `yes`, build a concise timeline of formative events and turning points.
4. When `include_relationships` is `yes`, map key relationships, allies, rivals, dependencies, and conflicts.
5. When `include_secrets` is `yes`, note secrets, hidden motives, and information the character protects.
6. Check consistency with the world and other characters; flag contradictions or open questions instead of inventing contradictions.
7. Write `character-biography.md` sized for `length_words`, with a quick-reference profile followed by the narrative biography.
