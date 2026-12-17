# Why the refresh quiz failed a correct session (2026-12-18)

In the long-session benchmark ([LONG.md](../LONG.md)) one refresh was blocked because the new session got 1 of 4 quiz
questions wrong. The quiz detail of that attempt was not kept. Three short reruns found the cause and a second defect.
Each rerun is the LeanMesh arm of the long harness with 8 modules and `--cap 60000`, model `claude-sonnet-5-5`, so
that a refresh comes every few prompts. They are diagnosis runs, not benchmark runs, and are not in `long_results.csv`.

| Run | Code | Refreshes passed | Blocked | Score | Files |
|---|---|---|---|---|---|
| 91 | v1.1.0 | 1 | 1 (2 of 4 marked wrong) | 36 of 36 | [run91/](run91/) |
| 92 | quiz fix | 3 | 0 | 35 of 36 | [run92/](run92/) |
| 93 | quiz fix + handoff fix | 3 | 0 | 36 of 36 | [run93/](run93/) |

## Defect 1: the grader failed correct answers

Run 91, [run91/658a5046/quiz.json](run91/658a5046/quiz.json). The new session's answers agreed with the handoff. The
two small-model helper calls were wrong:

- The question writer read the fixed function names (`onyx_tier_63`, ...) as "codewords" and expected them as such.
  The session answered that the names are functions and that the handoff lists no codewords, which is true.
- The expected answer said the release code is "written in no file". The session said "in no project file, only in
  the handoffs", which is more exact. The grader marked it as a contradiction.

The grader saw only the questions and the expected facts, never the handoff, so it could not tell that the answers
were right.

Change in 1.1.1:

- The grader now gets the cheat card and the handoff and grades against them.
- The question prompt asks only for facts that are written in them.
- A failed mark is checked once by a larger model (`quiz_review_model`, default `sonnet`), and its marks stand.

Regrading the saved run 91 answers with the new prompt: the small model still failed question 3 in 5 of 5 tries (it
kept reading the function names as codewords); `sonnet` passed all four questions in 3 of 3 tries. With two answers
changed to be false (a wrong release code, "modules 6 to 8 are done"), both models failed those two questions in
every try (5 of 5 and 3 of 3). This was done by hand with the two prompts and is not kept as a script.

## Defect 2: a handoff pointed to an older handoff instead of carrying a fact

Run 92. The user's first message gave a release code and said it "is written in no file". The second session took
that as a reason not to copy it again and wrote `[NOT COPIED HERE, see note]` with a pointer to the first handoff
([run92/c55ed60e/HANDOFF.md](run92/c55ed60e/HANDOFF.md)). The third handoff did the same. The last session was asked
for the code under "do not open any file" and answered UNKNOWN: 35 of 36. All three quizzes passed, so the quiz did
not catch it.

Change in 1.1.1: the handoff prompt says the handoff must stand alone and carry each fact with its exact value, never
a pointer to an earlier handoff. Passwords, keys and tokens stay out. In run 93 all three handoffs hold the code and
the last session gave it.

## Limits

One run per code state, one synthetic job, one model. Run 93 shows the fixes work once; it does not show how often a
quiz is still wrongly failed or a fact still dropped. The quiz checks that the new session read the handoff, not that
the handoff is complete.
