# Answer with exact published findings and full input dependencies

Status: accepted

The bounded knowledge assistant accepts free-form questions. But it lets one model select only exact published assertion, metric or interpretation IDs, plus words from a fixed uncertainty vocabulary. The application renders original governed values and dates as extractive findings. Arbitrary generated factual prose needs an entailment check, and the installed interface cannot establish that check. Citation membership alone cannot validate the meaning of the prose.

This narrower contract gives up fluent synthesis. In return, it keeps unsupported claims out of the saved answer, and it makes the actual relevance judgment explicit.

The answer owner keeps the pinned query and the identity of each support item in the model input. This includes the facts that the model did not select. The owner does not keep a second cache of source values. All those inputs influence the selection. Thus, if the current process or display permission or a derivation is lost, the system withholds the derived selection. This applies also when the selected citations still survive.

Shared admission rechecks the exact inputs under source locks up to its dispatch commit. I/O follows the commit, and finalization rechecks the inputs. No long database transaction spans the model call. A later withdrawal hides the result. Later publications support new questions, but they do not change the historical membership or the model context. Relevance that is valid against the schema is not semantic entailment, and it is not usefulness to a human.
