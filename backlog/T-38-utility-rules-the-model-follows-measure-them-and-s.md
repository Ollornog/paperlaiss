---
type: Task
title: 'Utility rules the model follows: measure them and settle the amount field'
status: erledigt
id: T-38
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-38 — Utility rules the model follows: measure them and settle the amount field

Follow-up of T-37. Three prompt rules have no code check and were not measured, because tests and development make no model calls: an amount that is only the open remainder is explained in the summary with the total; 'Betriebsausgabe' only on invoices to a business; topic tags by the content and not by the sender's trade (an energy supplier's internet invoice got the energy tag). Measure them on recorded answers of real utility letters before and after. Open decision for the owner: should the amount field of an invoice hold the invoice total or the amount still to pay after instalments (the corrected documents kept the remainder)? Not solved by T-37 either: a product sheet whose terms say the contract is fixed-term until the end of the price guarantee, while the contract letter of the same envelope says open-ended — one document alone does not tell; a topic tag exclusion per installation (telecom excludes energy unless kWh/electricity/gas is in the text) is the config-side lever.

**Decision (owner, 2026-12-08):** the amount field of an invoice gets the invoice total (gross), not the remainder
after instalments; the remainder goes into the summary.

**Done:** prompt rule changed accordingly, and a code rule where the text decides (`gesamt_statt_rest`): a remainder
on a line labelled as the amount due becomes the labelled gross total when a line of paid instalments makes
total − paid = remainder to the cent; the payment status still follows the remainder. Measured read-only on one
installation (259 documents with an amount, 28 with instalments, credit or advance payments): one stored amount
would change (a final electricity invoice that kept the remainder), the rule fires on no other labelled amount than
the two real cases of that kind. Prompt-only rules counted on 54 utility documents: 14 invoices addressed to a
private person carry "Betriebsausgabe" (all classified before T-37), no energy tag left on a telecom document.
Not measured: the model's answers before and after the prompt change (needs model calls; tests make none). Still
open from the body: the fixed-term product sheet next to an open-ended contract letter, and a topic tag exclusion
per installation (config side).

