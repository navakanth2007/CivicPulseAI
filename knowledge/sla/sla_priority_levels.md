# Complaint Priority Levels & SLA Targets

Every complaint submitted to CivicPulse AI is assigned one of four priority
levels, either automatically by the AI triage assistant or manually by a
Department Manager. The priority level determines the Service Level
Agreement (SLA) resolution deadline.

## Priority levels and resolution targets

| Priority | Resolution target | Typical examples |
|----------|-------------------|-------------------|
| Critical | 4 hours  | Exposed live wires, sewage overflow onto a road, a tree fallen on power lines, a collapsed footpath |
| High     | 24 hours | Deep potholes on high-traffic roads, burst water pipes, multiple streetlights out, blocked drains causing waterlogging |
| Medium   | 72 hours | Single streetlight outage, missed garbage collection, minor pothole, drainage blockage without flooding |
| Low      | 7 days (168 hours) | Overgrown vegetation, faded road markings, minor park bench repair, cosmetic damage |

## How priority is determined

The AI triage assistant considers the complaint category, keywords in the
description, and any attached photos to suggest an initial priority. Signals
that raise priority include: mentions of injury risk, blocked access
(roads/footpaths fully obstructed), electrical or fire hazard language, and
health-hazard terms (contamination, sewage, disease vectors). A Department
Manager may override the AI-suggested priority based on field conditions.

## Escalation hours

Each priority level also has an escalation threshold, set at roughly 60% of
the resolution target, at which an unresolved complaint is flagged to the
Department Manager even before the SLA formally breaches:

- Critical: escalate at ~2 hours
- High: escalate at ~14 hours
- Medium: escalate at ~43 hours
- Low: escalate at ~101 hours

Complaints that pass the resolution deadline without being marked resolved
are automatically flagged as **breached** and surfaced on the Government
Administrator dashboard.
