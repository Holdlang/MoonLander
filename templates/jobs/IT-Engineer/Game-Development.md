---
id: game-development
category: IT-Engineer
name: Game Development
description: Plan and build a game with a chosen engine, platform and testing depth.
triggers: [game, gameplay, level, player, sprite, physics, godot, unity, unreal]
requires_research: false
questions:
  - id: engine
    prompt: Which game engine?
    type: choice
    choices: [godot, unity, unreal, custom, other]
    default: godot
  - id: target_platform
    prompt: Target platform?
    type: choice
    choices: [windows, web, linux, mobile, console]
    default: windows
  - id: testing
    prompt: How much testing do you need?
    type: choice
    choices: [none, smoke, unit, thorough]
    default: smoke
  - id: git_target
    prompt: Add to local or remote git repository?
    type: choice
    choices: [local, remote, none]
    default: local
  - id: remote_url
    prompt: Remote git repository URL?
    type: text
    default: ""
    when: "git_target=remote"
---
# Game Development — {{project_name}}

## Steps
1. Define the core loop, player verbs and win/lose conditions for {{project_name}}.
2. Set up the `engine` project for `target_platform` (see Project Answers).
3. Block out one playable vertical slice: input, movement, one interaction, one goal.
4. Build content and systems in small iterations; keep scenes/scripts organized by feature.
5. Test at the requested `testing` level: smoke playthrough script for `smoke`; scripted logic tests for `unit`/`thorough`.
6. Git: initialize locally or add `remote_url` per `git_target`.
7. Verify the build runs on the target platform and report exact steps taken.
