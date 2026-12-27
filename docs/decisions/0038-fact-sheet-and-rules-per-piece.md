---
status: proposed
date: 2026-12-27
---

# 0038: Join the sources in a fact sheet, and pick the rules for an order by the listener's values

## Context

Pieces are written by the listener's private guide ([0037](0037-pieces-written-by-a-private-guide.md)). Two things were missing. The claims of a story reached the plan as a loose list: the same fact several times, and a contradiction between sources, which the research had already found, not at all. And the guide brought finished texts per kind of piece, so a rule that holds only for some values of the listener had to be written into several of them, and a change had to be made in each.

## Options

For the sources:

- **A: Leave the joining to the plan.** No extra call. But then one call has to sort, choose and arrange, and nobody can see what it joined.
- **B: Let the program join similar claims without AI.** Free. But similar wording is not the same fact, and the same fact is often worded differently.
- **C: One call per story sorts the claims, the program checks the result.**

For the rules:

- **D: One finished text per combination.** Simple program, but the texts multiply with every scale.
- **E: The guide holds a list of rules, each with its steps and the choices it holds for. The program picks.**
- **F: Let the AI pick the rules that fit.** Not repeatable, and it costs.

## Decision

C and E.

**Fact sheet.** Before the plan, one call says which claims of the story say the same, what they contradict each other on, who or what everyone named in them is, and what is missing. The AI only gives numbers of claims; the program looks up the sources. It puts back the claims themselves if a joined fact is empty, has other figures than its claims or joins two that contradict each other. It adds every claim and every contradiction the research found that the answer forgot. Who someone is counts only if the answer names a claim for it. Otherwise it is listed as missing. The plan is made from the sheet. The checks still compare plan and text with the claims themselves, so a mistake in the sheet does not vouch for itself.

**Rules.** The guide has a part `regeln`. The recipe asks for `[[rules step]]`, and the program puts in, in the order of the guide, every rule that has a wording for this step and holds for the listener's values. The same values always give the same order. The recipe can have a separate order `check_plan`, since a plan is checked for other things than a text.

**Corrected plan.** It is checked again, as a corrected text already is, and plan and text are each corrected at most twice. What is open after that is shown with the piece.

First each was corrected only once. In the test runs of 2026-12-27 the second check found things the first had missed. The plan then went to the writer with a mistake the program knew of, and the check of the text let it pass, because it compares with the material on its own and was not told. So the check of the text now also gets what the checks of the plan objected to, where the recipe asks for it (`[[field objected ?]]`). Rejected: correcting until nothing is found, which has no upper cost; giving the findings to the writer, since naming a claim invites it back.

## Consequences

- The program compares figures and numbers of claims, not meaning. That a joined fact says the same as its claims is the AI's word. A wrong one can still be found when plan and text are compared with the claims, a lost detail cannot.
- One more call per piece, one more if the plan was corrected, and two for every second correction. See [costs](../costs.md).
- Checks judge unevenly: the same sentence passed one check and failed the next. More rounds catch more, not everything.
- Contradictions and gaps are shown under each piece.
- The sheet names what is missing, but does not start another search. The research has its own round for gaps, before the stories are chosen.
- The program cannot see that two publishers took a report from the same agency unless a claim says so.
- A rule can change in one place, in the private guide, without a change here. The tests use made-up rules.
- We decide again if the sheet joins too much or too little in the first real episodes.
