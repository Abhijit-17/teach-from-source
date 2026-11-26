---
status: accepted
---

# Read the references the author relies on, one level deep

A source often hands part of its argument to another page: "details in my guide", "built on this repo", "the paper shows". The skill mapped only the source it was given. The lessons then repeated a claim that the source did not prove, and nothing in the lesson showed that a reference was never opened. In the content-triage runs of 2026-11, items such as an X post with a linked article, or a post with a linked paper, reached the courses with the link marked "not read".

The skill now has a reference check between the completeness check and Map ([INGESTION.md](../../cowork/teach-from-source/INGESTION.md)). `assets/source_check.py refs` lists every link with the sentence around it and a guess (`relied-on`, `context`, `ignore`). The agent chooses the references that the author relies on, shows the list to the user, and reads only the approved ones, each with the completeness check. The result is written as `References:` in `OUTLINE.md` and `SOURCES.md`. A claim that comes from a reference that was not read is marked so in the lesson.

## Considered Options

- **Follow every link**: rejected. Share links, profiles and "further reading" lists are noise, and a deep crawl is slow and open-ended.
- **Follow links to any depth**: rejected. One level covers what the author relies on. A reference of a reference is a new source, and the Gap rule already governs new sources.
- **Fetch the references with no approval**: rejected. The Gap rule says that the skill fetches no new source without the user's approval.
- **Let the script decide**: rejected. A script cannot tell "built on this repo" from "my other repo". The script lists and guesses. The agent decides, and the user approves.

## Consequences

- `SKILL.md` gets one more quick check in Returning Sessions. The procedure lives in `INGESTION.md` (ADR 0005).
- A reference that is gated, paywalled or not reachable is marked `unreachable`. The skill does not route around it.
- `source_check.py refs` always exits 0. Its guess is a help, not a verdict.
