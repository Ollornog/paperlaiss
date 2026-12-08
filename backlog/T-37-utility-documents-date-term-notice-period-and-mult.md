---
type: Task
title: 'Utility documents: date, term, notice period and multi-scan invoices'
status: erledigt
id: T-37
milestone: M-1
points: 8
created: '2026-12-08'
---
# T-37 — Utility documents: date, term, notice period and multi-scan invoices

Findings from one batch of energy supplier letters: (1) date taken from 'Stand: Mai 2026' instead of the dispatch date; (2) price guarantee 'bis 30.06.2028' read as contract end on an open-ended contract; (3) notice period '2 Wochen' stored as 2 months; (4) an invoice scanned as two files (same invoice number, second file 'Blatt 2') not recognised as one document, the second got the end of the billing period as date; (5) contract-account number put into the contract-number field; (6) 0.00 EUR invoice got payment status 'open' and a private household invoice the tax category 'business expense'; (7) energy tag on a pure telecom invoice; (8) amount: open remainder after instalments chosen instead of the invoice total without saying so. Tests per rule, measure against the whole stock before changing.

**Done, per point:**

1. Date from "Stand: Mai 2026" — code: `monat_belegt` takes no month right after a version label (Stand, Fassung,
   Version, Druckstand); prompt: `DATUM_ANWEISUNG` names the version date and the end of a billing period.
2. Price guarantee as contract end — code: `versorger_feld_grund` drops a contract end that the text names only
   right after a price guarantee; prompt rule. Limit: the case document's own terms also say "befristet bis" that
   date, so it would not be caught there (T-38).
3. "2 Wochen" as 2 months — code: a field counted in months whose number the text gives in weeks only is dropped.
4. Invoice in two scans — code: new finding `folgeteil` (same labelled invoice number, one part with salutation,
   same correspondent, at most two numbers, no reminder); the date of the detail sheet follows from merging, no
   separate date rule (a statement's date is the end of its period on purpose).
5. Contract account as contract number — code: dropped when labelled "Vertragskonto" and nowhere as contract number.
6. 0.00 EUR "open" — code: `null_betrag_offen`. Private household as business expense — prompt only (T-38).
7. Energy tag on a telecom invoice — prompt only; a tag exclusion per installation is the config lever (T-38).
8. Open remainder as amount — prompt: explain remainder and total in the summary; which one the field holds is an
   owner decision (T-38).

Measured read-only on 802 documents of one installation: no stored value of the corrected documents rejected, no
document date loses its evidence, 0 invoices marked as second scan (13 share an invoice number), one contract
number that the letter prints as "Vertragskontonummer" — the same mistake as in the case. The real pair, cut from
the merged document, is marked both ways; the old values of the case documents are rejected (date, notice period,
contract account, zero amount), except the contract end (see 2).
