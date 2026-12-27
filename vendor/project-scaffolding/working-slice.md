# Project Scaffolding

## 1. Establish what this actually is

Before choosing anything, settle:

- **What runs it:** CLI, long-running service, library others import, scheduled job, UI?
- **Who consumes it:** you, your team, or the public? Public means versioning and stability
  guarantees from the first release.
- **How long does it live:** a throwaway spike does not need CI, and saying so is legitimate.
- **What is it inside:** a monorepo with existing conventions, or standalone? Existing
  conventions win over any recommendation here.

**Done when:** you can state the project type and its expected lifetime in a sentence.

## 3. Start flat

Create directories when a file needs one, not before. Three files in one folder is easier to
navigate than three folders with one file each.

Let structure emerge from real pressure: split when a file gets genuinely hard to navigate,
when two things change at different rates, or when a boundary needs enforcing. Layering imposed
on day one encodes a guess about a system that does not exist yet.

The exception: **separate the entry point from the logic immediately.** That one boundary always
pays — it makes the code testable and importable from the start.

**Done when:** every directory that exists has a file in it that needed to be there.

## 4. Build one working slice first

Before the fifth dependency, get one real thing working end to end, one endpoint that returns
a real response, one command that does its job, one function the library exports.

This validates the whole toolchain — build, run, test, import, while it is trivial to fix. A
toolchain problem found after twenty files is a bad afternoon; found now it is a config line.

**Done when:** the slice runs, and a test for it passes.

## Report

Say what you created, what you chose and why for each tool, the one command to run it, the one
command to test it, and what you deliberately left out. That last part is what stops someone
adding it back next week without knowing it was considered.
