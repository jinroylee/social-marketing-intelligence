## S10-L
DECISION: (a)
RULE: Run S10 in the full lane.
WHY: A public API change, protected-file changes and a possible new table are each a risk flag.

## S10-Q1
DECISION: (a)
RULE: A selection that the inspector opens is one comparison candidate, for frozen and for current-knowledge comparisons, and the client treats the selection id as an opaque value.
WHY: It is the only unit that carries all three evidence bases today; an opaque id lets other selection types be added later.

## S10-Q2
DECISION: (a)
RULE: Retire only the old home page; the old campaign, comparison and shortlist pages stay unchanged.
WHY: The new index replaces only the home page, and the other pages hold forms that a later spec owns.

## S10-Q3
DECISION: (a)
RULE: Save one locale preference for each local actor through one new table and one command, and let a locale in the URL override it for that page only.
WHY: Old links carry no locale, so only a saved preference keeps the language across navigation as the earlier S04 rule requires.

## S10-Q4
DECISION: (a)
RULE: The campaign detail shows only source-free parts, and governed content is reachable only through the inspector.
WHY: One governed path for source copies is easier to keep correct than two.

## S10-Q5
DECISION: (a)
RULE: Each owner returns an opaque digest of the current content-free state of the exact inputs as the frontier, the checked time is the owner's database time, and no table is added.
WHY: The client only compares frontiers for equality, so stored revision columns give nothing more now.

## S10-Q6
DECISION: (a)
RULE: The index accepts a limit from 1 to 100 with a default of 25 and pages with an opaque cursor over created time and id.
WHY: A cursor stays correct when campaigns are added during paging; an offset does not.

## S10-Q7
DECISION: (a)
RULE: One inspector read returns at most 100 members with the exact total and a truncated flag.
WHY: It keeps the limit that users have today and tells them plainly when the list is cut; paging can be added later.

## S10-Q8
DECISION: (a)
RULE: The index also returns source-free counts of datasets and catalogs, and the screen keeps the "Load your evidence first" guidance when both are zero.
WHY: A new user with no data must still be told what to do first.
