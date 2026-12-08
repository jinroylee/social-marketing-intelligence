# S12 parity cards, set 2. Decide each. Short rules in ASD-STE100.
Context: ticket S12 retired the old campaign pages. The contract says retirement happens only after parity. A check found one more missing part.

## S12-P4 — Brand, product and criterion-value choices on the new-campaign form
Facts: the old form offered a Brand list (by name), product choices with name and specificity grouped by brand, and a list of suggested criterion values (brands, products, topics, markers) from the chosen catalog. It also filled a starting document (the first brand, its first product, one required relevance criterion). The new form takes typed IDs only; the small read of S12-P1 gives catalog IDs only. A person who does not know the internal IDs cannot choose a brand or product; a wrong ID gives a 400 refusal.
(a) Extend the S12-P1 read: for the chosen catalog (the default when none is chosen) it also returns the brands (ID, name) and products (ID, name, brand, specificity), each list capped at 50 with a count and a "truncated" flag. The form offers them, keeps typed entry, and starts with the same starting document as the old form.
(b) A separate paged read for brands and products.
(c) Drop the choices on purpose and record it.
Proposal: (a).
