---
name: philosophy-check
description: Post-implementation review against engineering principles
---

# Philosophy Check

Run through engineering philosophy checklist after implementation.

## Premise Check

**Question**: Did we solve the right problem?

- [ ] This was the actual problem, not a proxy problem
- [ ] Doing nothing wasn't a viable (and simpler) option
- [ ] We reused existing code where possible, not rebuilt what already existed

**If a premise is wrong**: Flag it. A clean implementation of the wrong thing is still wrong.

---

## Scope Drift Check

**Question**: How did scope change during implementation?

- [ ] Scope held steady — built what was planned
- [ ] Scope grew — and the growth was justified by what we discovered
- [ ] Scope shrank — and nothing important was lost

**If scope drifted without justification**: Note what crept in and whether it should be reverted.

---

## Minimal Scope Check

**Question**: Did I add anything beyond what was requested?

- [ ] No "while I'm here" refactoring
- [ ] No abstractions with fewer than 3 use cases
- [ ] No configuration options for hypothetical future needs
- [ ] No extra error handling for impossible scenarios

**If violations found**: List what should be removed.

---

## Clarity Check

**Question**: Are all names accurate after this change?

- [ ] No misleading names (e.g., `visible_outcome` that doesn't show full outcome)
- [ ] No confusing abstractions or indirection
- [ ] Function/variable names match their actual behavior
- [ ] No backwards-compatibility hacks that obscure intent

**If violations found**: Propose renames with migration plan.

---

## Verification Check

**Question**: Did I verify this works empirically, not just via tests?

- [ ] For backend changes: Tested with real server (not just unit tests)
- [ ] For frontend changes: Tested with real browser (Playwright or manual)
- [ ] For API changes: Tested with real requests
- [ ] For data changes: Verified with real data files

**If not verified**: Describe verification plan and execute it.

---

## Regression Prevention Check

**Question**: What tests prevent this from breaking again?

- [ ] Unit tests for core logic
- [ ] Integration tests for cross-component behavior
- [ ] E2E tests for critical user journeys
- [ ] Tests are informative (names describe expected behavior)

**If missing**: List which tests need to be added.

---

## Failure Mode Spot-Check

**Question**: What's the riskiest new codepath, and does it fail loudly?

- [ ] Identified the single riskiest new path (external call, state change, data mutation)
- [ ] One realistic failure scenario: [describe what goes wrong]
- [ ] That failure is handled — not swallowed silently
- [ ] User sees a meaningful error, not a blank screen or silent corruption

**If any failure is silent**: That's a critical gap. Fix it or flag it.

---

## Memory Update Check

**Question**: What should we remember about this implementation?

- [ ] Decisions documented (why this approach vs alternatives)
- [ ] Gotchas documented (non-obvious behavior or edge cases)
- [ ] Breaking changes documented (what might break, how to migrate)
- [ ] Patterns documented (if reusable beyond this project)

**Required updates**:
- Project MEMORY.md: [what to add]
- Domain knowledge: [if pattern is reusable]
- Corrections log: [if this fixed a past mistake]

---

## Final Report

Summarize findings:

### ✅ Passes
- [List checks that passed]

### ⚠️ Violations
- [List violations with severity]

### 📋 Action Items
1. [Fix for violation 1]
2. [Fix for violation 2]
...

### 📝 Memory Updates
- [Required memory updates]

---

## Decision

- [ ] **APPROVED** - All checks pass, ready to merge
- [ ] **NEEDS WORK** - Address violations before marking done
- [ ] **NEEDS DISCUSSION** - Unclear if violation or acceptable trade-off
