# Civic Complaint Handling Policy

This policy describes the standard lifecycle every complaint submitted to
CivicPulse AI follows, from submission through closure.

## Lifecycle stages

1. **Submitted** — a citizen files a complaint via the web app or a voice
   channel, with a description, location, and optional photos.
2. **AI Analyzed** — the AI triage assistant suggests a category, department,
   priority, and sentiment, and checks for likely duplicates against recent
   nearby complaints.
3. **Assigned** — a Department Manager (or the auto-assignment logic)
   assigns the complaint to a Field Officer in the relevant ward.
4. **In Progress** — the officer has accepted the assignment and is actively
   working the issue.
5. **Resolved** — the officer marks the issue fixed and uploads evidence
   (see the Resolution Guidelines documents for evidence standards).
6. **Verified** — resolution evidence is checked (by AI vision comparison or
   manual review) to confirm the reported issue is actually addressed.
7. **Closed** — the complaint is finalized; the citizen may optionally leave
   feedback and a rating.
8. **Reopened** — if the citizen disputes the resolution, the complaint
   returns to an active state and is reassigned.

## Duplicate handling

Complaints describing the same underlying issue, in the same area and
timeframe, are flagged as likely duplicates by the AI assistant using
similarity scoring. A duplicate is not deleted — it remains visible in the
citizen's history — but its resolution is tracked jointly with the original
so that fixing one closes both.

## Multi-department issues

Some complaints affect more than one department's jurisdiction (for example,
a fallen tree resting on a live power line). In these cases the primary
department triages the complaint but coordinates directly with the secondary
department; the complaint record notes both departments in its history.

## Citizen communication

Citizens receive a notification at each major status change (assigned,
in_progress, resolved) and can view full status history at any time via
their complaint's tracking page.
