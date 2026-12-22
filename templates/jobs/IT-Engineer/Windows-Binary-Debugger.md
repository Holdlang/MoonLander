---
id: windows-binary-debugger
category: IT-Engineer
name: Windows Binary Debugger
description: Analyze, debug or reverse-engineer a Windows binary with a chosen debugger.
triggers: [debug, reverse, binary, crash, disassemble, exe, dll]
requires_research: false
questions:
  - id: binary_path
    prompt: Path to the target binary?
    type: text
    default: ""
    required: true
  - id: debugger
    prompt: Which debugger/tool?
    type: choice
    choices: [x64dbg, windbg, ghidra, radare2, other]
    default: ghidra
  - id: goal
    prompt: What is the goal?
    type: choice
    choices: [crash-analysis, reverse-engineer, patch, understand-behavior]
    default: reverse-engineer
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
# Windows Binary Debugger — {{project_name}}

## Steps
1. Record the target (`binary_path`) hash, architecture and protections (packer, ASLR, CFG).
2. Load the binary in the chosen `debugger` and map entry points, imports and interesting strings.
3. Reproduce or locate the behavior for the goal (`crash-analysis`, `reverse-engineer`, `patch`, `understand-behavior`).
4. Document findings as you go: addresses, call graph, pseudocode, hypotheses vs confirmed facts.
5. For `patch`: keep the original untouched, produce a copy or patch script, and verify the patched binary.
6. Git: keep notes/scripts in the repo per `git_target`.
7. Summarize findings with exact addresses/offsets and mark anything unverified.
