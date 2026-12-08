---
type: Task
title: 'Utility rules the model follows: measure them and settle the amount field'
status: offen
id: T-38
milestone: M-1
points: 3
created: '2026-12-08'
---
# T-38 — Utility rules the model follows: measure them and settle the amount field

Follow-up of T-37. Three prompt rules have no code check and were not measured, because tests and development make no model calls: an amount that is only the open remainder is explained in the summary with the total; 'Betriebsausgabe' only on invoices to a business; topic tags by the content and not by the sender's trade (an energy supplier's internet invoice got the energy tag). Measure them on recorded answers of real utility letters before and after. Open decision for the owner: should the amount field of an invoice hold the invoice total or the amount still to pay after instalments (the corrected documents kept the remainder)? Not solved by T-37 either: a product sheet whose terms say the contract is fixed-term until the end of the price guarantee, while the contract letter of the same envelope says open-ended — one document alone does not tell; a topic tag exclusion per installation (telecom excludes energy unless kWh/electricity/gas is in the text) is the config-side lever.
