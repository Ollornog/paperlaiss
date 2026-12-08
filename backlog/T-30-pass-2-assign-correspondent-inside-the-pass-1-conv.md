---
type: Task
title: Pass 2 (assign correspondent) inside the pass 1 conversation
status: erledigt
id: T-30
milestone: M-1
points: 5
sprint: SA
created: '2026-11-22'
---
# T-30 — Pass 2 (assign correspondent) inside the pass 1 conversation

Open question to the owner: put pass 2 into the pass 1 conversation so the model sees the document (today only the name)? Recommendation: yes; pass 0 stays standalone. Migrated from the old central backlog page (status 2026-10-14).

**Decision (owner, 2026-12-08):** go; measure against the reference list before and after (hits, cost); if anything gets worse, keep it behind a switch that defaults to off.

**Done — already since 2026-09-27 (#63, `655c3af`):** pass 2 has been a further message in the pass 1 conversation
since then (classify.py, trace `correspondent.pass2.im_gespraech: true`); the migrated entry (status 2026-10-14) was
stale. Pass 0 was dropped the same day. A before/after measurement is not possible without rebuilding the removed
standalone variant, which would add nothing. Counted read-only in the latest traces of 802 documents of one owner:
pass 2 asked 7 times (4 matches, 3 none), skipped 20 times because no similar correspondent passed the name rule;
the other 775 runs matched exactly, by alias or created no pass 2 at all.
