DONE
role: answerer
generation: (not given in the ticket)
dispatch_id: (not given in the ticket)
Cards decided: 3 (S10-M1 own rule, S10-M2 a, S10-M3 a)
Answer file: /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/answers/S10-r0d-ans-decisions.md
Differs from the proposal: S10-M1 is not plain (a). The index cuts text at 500 characters (the worst-case-safe value from option b); the detail and inspector reads cut at 2,000 characters (option a). Flag shape and the residual too-large error are as in (a).
Known limit that stays after S10-M1: a detail or inspector read can still be over 1 MiB (for example 100 members with long captions, or detail lists with no count limit) and then gives the existing 500. S10-G13 does not fully remove that case; the rule asks for it to be documented. If the owner wants it removed, the detail lists need count limits or the inspector cut must be smaller.
Note on S10-G12: cutting human brief text with a flag does not revise S10-G12. "Exact" there means the brief's own criteria and not generated ones.
Note: the ticket S10-r0d-ans.txt has no `generation:` or `dispatch_id:` line, so I did not invent values.
