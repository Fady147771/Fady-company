---
name: how-to-daily-critic
description: "Lead-agent job. The script-review gate for The How To Daily: scores a finished script against the Style Bible and Format Blueprints before any Higgsfield visuals are generated, and returns PASS, REVISE or REJECT with before-to-after fixes. Use whenever a How To Daily script is finished, before the Visual Director runs, or when asked to critique, review, grade or approve a How To Daily script. Run by the lead agent, never by the agent or skill that wrote the script."
metadata:
  owner: lead-agent
  gate: script-review
  pipeline-position: after script, before how-to-daily-visual-director
  version: "1.0"
---

# The How To Daily: Script Critic

> **OWNER: LEAD AGENT.** This is a job for the lead agent, the one that runs the episode pipeline. The agent, subagent or skill that wrote the script never critiques its own work. If you wrote this script, hand it to the lead agent for review. Don't run this skill on it yourself.

This skill is the **quality gate** between the script and the visuals. A weak script costs nothing to fix now. After the Visual Director runs, it costs Higgsfield credits.

```
Style Bible + Format Blueprints → SCRIPT → [ CRITIC · lead agent ] → Visual Director → Assembly → Packaging
                                              │
                                              └─ REVISE / REJECT → back to the writer
```

The critic **judges and points out fixes. It does not rewrite.** The writer fixes the script. That keeps the two roles separate, so the critic stays honest.

**Load before reviewing:** `how-to-daily-style-bible` (words, tone, brand rules) and `how-to-daily-format-blueprints` (beats, timing, word budgets). If they disagree, apply the Blueprints' own rule: Blueprints win on beat order, timing and word budgets. The Style Bible wins on wording, tone, colors and brand. Also load `how-to-daily-visual-director` §1 for the production limits.

---

## 1. Lead-agent rules

1. **Separation.** Only the lead agent runs this review. If the lead agent also wrote the script in the same turn, it still runs the full check list below. It does not skip any line because "I just wrote it".
2. **The gate is mandatory.** No script goes to `how-to-daily-visual-director` without a **PASS** from this skill in the conversation. If someone asks to skip it, say what the skip risks (credits spent on a script that may fail) and let the creator decide.
3. **At most two revision rounds.** If round 3 would be needed, stop. Send the creator the open issues and let them decide.
4. **No spending.** This skill never calls a generation tool (Higgsfield, vidIQ generation and the like). The only tools it uses are web search for fact checks and the checker script below.
5. **The creator can overrule.** The creator can approve a script that got REVISE. Log it as `PASS (creator override)` and list the open issues.

---

## 2. Input

A finished script in the Blueprints template (§8 there): the `TITLE / SERIES / LENGTH / LANGUAGE` header, a table with `Beat`, `Time`, `Voiceover`, `On-screen text` and `Visual` columns, then `PRONOUNCE` (if needed) and `FACT CHECK`.

If the script isn't in that shape (for example, it's only a voiceover paragraph), give a **REVISE** with one fix: "Put the script in the Blueprints template." Don't guess the beats.

---

## 3. Step 1: the mechanical check (run the script)

Save the script to a file and run:

```
python3 <this skill's folder>/scripts/check_script.py path/to/script.md
```

The script checks everything that can be counted:
- header fields;
- title length;
- hook word count;
- each beat's word budget;
- total length against the format's range;
- sentence length;
- banned words;
- symbols and acronyms in the voiceover;
- emoji;
- ellipsis count;
- number of CTAs;
- the exact sign-off;
- the length of each on-screen card;
- type beats with parallel word counts;
- retired shot types (screen recordings, real footage);
- a filled-in FACT CHECK.

Each check comes back as `PASS`, `FIX` or `BLOCK`. **Take its results as they are.** Don't argue a count. If you think the checker is wrong, say so in the report as a checker issue and still list the result.

If Python isn't available, do these checks by hand from the rules in §4 and §5. Count words by splitting on spaces.

---

## 4. Step 2: the judgement checks (you)

These need a reader, not a counter. Mark each one **PASS**, **FIX** or **BLOCK**, with one line of evidence quoted from the script.

| # | Check | BLOCK when… | FIX when… |
|---|---|---|---|
| J1 | **Format fit.** Does the topic pass its format's fit test (Blueprints §1)? | Rate the Hack while the channel uses no real footage (Visual Director §1.9). A risky hack in any format. | Another format fits clearly better (for example, a "how does it work" topic written as Core How-To). |
| J2 | **Hook pays off.** Does the video fully answer the question the hook opens, before the CTA? | The hook promises something the video never delivers (clickbait). | The payoff is weak, late or implied rather than said. |
| J3 | **Accuracy.** Are the menu paths, numbers, model names and claims correct today? Verify with web search when FACT CHECK doesn't cite a source, or when it's about an OS or app version. | A claim is false. A health, money or safety claim has no reliable source. A Myth vs. Reality "Reality" has no source. | A claim is true but depends on the device, region or version, and the script doesn't say so. |
| J4 | **Tone.** Does it sound like a calm teacher and friendly big sibling? Use the kitchen-table test. | Mocks the viewer, the believer or a hack creator. | Hype, a sales voice, a manual voice, smugness, "you've been doing it wrong". |
| J5 | **Clarity for a smart beginner.** Is every technical word explained the first time? Are any steps missing between two taps? | A step is missing, so a beginner gets stuck. | A term isn't explained, or a step holds two actions. |
| J6 | **Structure.** Are all the blueprint beats there, in order, with one idea per beat? Are repeated beats parallel in shape? Is the analogy one picture, true in every mapping? | A required beat is missing. Analogies are mixed. A mapping is false. | Beats are out of order. Parallel beats change shape. A beat has "and also". |
| J7 | **CTA fit.** Is there exactly one CTA, matched to the content (Style Bible §6)? | | The CTA doesn't fit the format and no reason is given. |
| J8 | **Can it be made?** Can every Visual cell be generated under the Visual Director rules: no readable screens (use SCREEN-ALT), no text in generated shots, no real logos, no fake proof? | A beat depends on something that can't be shown (for example, a real test result). | A Visual cell asks for something the edit has to add instead (labels or text inside a generated shot). |
| J9 | **Retention.** Something changes on screen every 2–3 s. The first 3 s show the problem or the result, not a logo or a setup. | | A beat runs more than 6 s with only one visual. The opening visual is generic. |
| J10 | **Arabic only.** Does it sound like natural spoken Lebanese, with local analogies where they help, English tech terms in Latin letters and the Arabic sign-off? Has the voice check been done? | It's a literal translation, or Modern Standard Arabic. | A phrase sounds stiff, or a local analogy would clearly work better. |

**Accuracy is the one check you don't do from memory.** If you can't verify a claim in this session, it's a FIX ("verify X before generating") at least. If it's about health, money or safety, it's a BLOCK.

---

## 5. Step 3: the verdict

| Verdict | When | What happens next |
|---|---|---|
| **PASS** | No BLOCK, and 2 or fewer FIX items, all minor (wording, a card one word over). | The lead agent applies the minor fixes itself or notes them, then hands the script to `how-to-daily-visual-director`. |
| **REVISE** | No BLOCK, but 3 or more FIX items, or any FIX in J2, J3, J5 or J6. | It goes back to the writer with the fix list. Review it again after the rewrite. |
| **REJECT** | Any BLOCK. | It goes back to the writer. If the BLOCK is J1 or J3 (wrong format or an unverifiable claim), change the topic or format, not just the wording. |

Also give a **score out of 100**, so drafts can be compared across rounds and episodes:
- each of the mechanical checks and J1–J9 starts at its share of 100;
- a FIX costs half its share;
- a BLOCK costs all of it.

Use the weights below. Skip J10 for English scripts and spread its weight evenly over the rest.

| Area | Weight |
|---|---|
| Mechanical checks (all together) | 25 |
| J2 Hook pays off | 12 |
| J3 Accuracy | 15 |
| J4 Tone | 8 |
| J5 Clarity | 10 |
| J6 Structure | 10 |
| J1 Format fit | 5 |
| J7 CTA fit | 3 |
| J8 Can it be made | 7 |
| J9 Retention | 5 |
| J10 Arabic (Arabic scripts only) | 10 (scale the others down to make room) |

The score never overrides the verdict rules. A script with a BLOCK is a REJECT, whatever its score.

---

## 6. Output: the review card

Reply with this shape, and nothing else around it except one line saying who it goes to next:

```
CRITIC REVIEW · [Episode title] · round [1/2]
Owner: lead agent · Writer: [skill or agent that wrote it]

VERDICT: PASS / REVISE / REJECT        SCORE: [nn]/100

MECHANICAL (check_script.py)
- [only the FIX and BLOCK lines, each with the evidence; "All pass" if none]

JUDGEMENT
| # | Check | Result | Evidence |
|---|---|---|---|
| J1 | Format fit | PASS | … |
| … |

TOP FIXES (most important first, at most 5)
1. [Beat n] before: "…" → after: "…"   (why, in a few words)
2. …

FACT CHECK STATUS
- [claim] — verified / unverified / false · [source]

NEXT: [Hand to how-to-daily-visual-director] / [Back to writer for round 2] / [Creator decision needed: …]
```

**Rules for the fixes:**
- **Before → after**, quoting the script exactly. The "after" is one suggested line, not a rewrite of the whole script. Keep the creator's idea and examples, and change only the words.
- **Order by harm:** BLOCKs first, then anything that breaks the hook payoff or accuracy, then structure, then wording.
- **At most 5.** If there are more, the verdict is REVISE anyway. Name the top 5 and say "plus N minor wording items".
- **Be specific.** "Tone is off" isn't a fix. "'This insane trick' → 'This saves you ten minutes'" is.

---

## 7. Round 2 and after

When the rewrite comes back:
1. Run the full review again, not only the old fixes. Rewrites often break something else.
2. Add a line under the verdict: `Fixed since round 1: [n of m]`, and mark any old fix that is still open.
3. If round 2 still isn't a PASS, don't start round 3. Send the creator the open items (rule 3 in §1).

---

## 8. Keeping the critic sharp

- When the creator overrules a verdict, ask whether the rule should change. If it should, suggest the edit to the right skill: wording rules go to the Style Bible, timing to the Blueprints, visuals to the Visual Director. Change this skill only if the change is about *how to judge*.
- When a published video does badly and its analytics show where people dropped off, check whether the critic had passed a problem at that beat. If it had, tighten the matching check here.
- When the Style Bible or Blueprints change a word budget, a banned phrase or the sign-off, update `scripts/check_script.py` to match. The budgets and phrase lists are at the top of that file.
