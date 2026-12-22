---
id: lean-testing
kind: extension
name: Lean Testing
description: Add Lean 4 formal verification to a software project.
triggers: [lean, formal, verification, theorem, proof]
requires_research: false
answers:
  formal_verification: yes
---
# Lean Testing — {{project_name}}

## Steps
1. Pin the Lean 4 toolchain and create a Lake project layout for the verification module.
2. Keep proofs in a dedicated module and run `lake build` as part of the check loop.
3. List any remaining `sorry` or unproven obligations explicitly in the final report.
