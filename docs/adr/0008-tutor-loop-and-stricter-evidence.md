---
status: accepted
---

# A tutor loop in chat, and stricter evidence for `practiced`

Quiz answers stay in the browser (`localStorage`), so the skill could not see them. One correct answer moved a section to `practiced`, often right after the lesson showed the answer. A new course had no evidence at all, so every concept started as New. Two sources showed a better method: the Jane Street `socratic-tutor` skill (MIT licence, https://github.com/janestreet/agent_skills, read on 2026-12-19) and an article on a tutor set up like the Harvard physics study (https://x.com/Zephyr_hg/status/2125992238836793399, read on 2026-12-13). The skill copies no text from them.

The skill now has:

- **C1. A diagnostic before lesson 0001** ([FIRST-SESSION.md](../../cowork/teach-from-source/FIRST-SESSION.md)): 3 to 5 questions in chat, one at a time. A correct answer writes a learning record, so the concept is Known.
- **C2. A tutor loop in chat** after each lesson: one question per message, a narrower question after a wrong answer, an explanation only after 2 or 3 tries, and "just tell me" to skip one question.
- **C3. `practiced` needs 2 correct checks**, one of them in a later session. The outline row records the dates.
- **C4. A 3-line lesson note** (Right, Wrong, Next) in `NOTES.md`.
- **C5. A mixed test with no hints** after each 3 lessons, and a final mixed test at the end of each mission part.

## Considered Options

- **Levels 0 to 5 for each concept** (Jane Street): rejected. The coverage table and the 2-check rule do most of this job, and a second scale adds work to each lesson.
- **3 recall questions at the start of each session** (the article): rejected for now. C2, C3 and C5 already add review. The one recall question stays.
- **The 3-line note as a learning record**: rejected. Learning records are not a journal (LEARNING-RECORD-FORMAT.md).

## Consequences

- Each lesson takes longer and uses more tokens in the chat. In return the skill gets evidence that it can read.
- Sections move to `practiced` more slowly.
- The mission rules stay: the user confirms each new chapter, and the user answers an interview question first.
- No asset changes, so `course_check.py` and `components.css` keep their versions and no upgrade sweep starts.
