# SLA Escalation Policy

CivicPulse AI tracks an SLA instance for every complaint from the moment it
is submitted, based on its assigned priority and department. This document
describes what happens as a complaint approaches or passes its deadline.

## SLA status states

Each complaint's SLA instance carries one of four statuses:

- **on_track** — within the normal resolution window
- **at_risk** — past the escalation threshold but before the due date
- **breached** — past the resolution deadline without being resolved
- **met** — resolved within the SLA window (recorded after resolution)

## Escalation triggers

1. **Escalation threshold reached** (~60% of the resolution window elapsed):
   the assigned officer and Department Manager receive a notification that
   the complaint is now `at_risk`.
2. **Resolution deadline passed** without a status of `resolved` or later:
   the complaint is marked `breached`, and the Department Manager must
   either reassign it or provide a justification note.
3. **Second breach window** (an additional full SLA period past the original
   deadline): the complaint is surfaced to the Government Administrator
   dashboard for cross-department visibility and possible reprioritization.
4. **Citizen reopens a resolved complaint**: the SLA clock restarts using the
   same priority level, and the new due date is calculated from the reopen
   timestamp.

## Manager responsibilities

Department Managers are expected to review `at_risk` complaints daily and
reassign officers who are overloaded (an officer nearing their
`max_active_complaints` limit should not receive new assignments). Repeated
breaches tied to the same officer or ward are reviewed during weekly
department performance checks.

## Reporting

SLA compliance (percentage of complaints marked `met` vs `breached`) is
tracked per department and per ward, and is the primary operational metric
reviewed by the Government Administrator.
