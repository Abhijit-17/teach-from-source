---
status: accepted
---

# Check that a remote source is whole before you map it

A remote snapshot can stop early: an article page that loads in part, an X Article that is cut at a section, a video transcript that ends before the video does. The map and the lessons then cover only the part that the skill holds, and nothing in the lesson says so. This happened in the content-triage runs of 2026-11 (transcripts and X Articles that stopped near the end), and the proposals that came from them carried a note "read in part". The skill did not read that note, and it had no step that compares a snapshot with the size of the source.

The skill now has a completeness check between Acquire and Map ([INGESTION.md](../../cowork/teach-from-source/INGESTION.md)). The expected size comes from the source (video length, word count, page or section count), and `assets/source_check.py` compares the snapshot with it (transcripts: the end of the last cue and gaps inside; text: a cut sentence, a cut marker, the share of the expected words). The result is written as `Completeness:` in `OUTLINE.md` and `SOURCES.md`. A mark from an earlier reading ("read in part") is not a result: the skill acquires the source again and checks it. A partial source is never mapped as a whole.

## Considered Options

- **Instruction only, no script**: rejected. "Check that it is whole" is a rule that the agent can skip in silence, and it cannot be tested. A script gives a verdict that a test can fail.
- **Read the proposal's `part_read` flag**: rejected. The flag belongs to another tool and describes its reading, not this snapshot. The skill must not depend on it.
- **Check every source in every session**: rejected. A returning session checks only the source of the next lesson, because the workspace files exist so that a session starts warm.

## Consequences

- `SKILL.md` gets one more quick check in Returning Sessions. The procedure lives in `INGESTION.md` (ADR 0005).
- A check with no expected size gives `unverified`. The skill says so and does not claim that the source is whole.
- `source_check.py` runs from `$SKILL_DIR/assets/`, so an old workspace gets the check with no upgrade sweep.
