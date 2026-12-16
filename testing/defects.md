# Development test notes

| Observation | Cause | Change and retest |
| --- | --- | --- |
| Staff sign-in succeeded but the register showed a field error. | The search query omitted the fee column used by the eligibility warning. | Included the fee field. The register loaded all 16 seeded rows and the officer workflow passed. |
| The account heading wrapped part of the role onto another line at 390 pixels. | The sign-out button occupied the full available width. | Limited the mobile button width and checked the management register at 390 pixels. |
| The browser test sometimes waited for a final outcome without submitting the rationale. | The script could fill the previous stage's optional remarks before the final screen appeared. | Wait for the required rationale field. The complete browser suite passed on a fresh temporary database. |
| A mobile test occasionally counted all rows after clicking Apply filters. | The sample name was already visible in the unfiltered results. The assertion ran before the new results appeared. | Wait for exactly one row and check that row contains the sample name. |
