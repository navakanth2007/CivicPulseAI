# Department-Level SLA Targets & Performance Measurement

While the four priority levels (Critical/High/Medium/Low) set the baseline
resolution windows city-wide, each department may define its own SLA policy
per priority level and, optionally, per complaint category, to reflect
realistic operating capacity.

## How department SLA policies work

A department's SLA policy record specifies, for a given priority (and
optionally a specific complaint category), the `resolution_hours` and
`escalation_hours` that apply. If no category-specific policy exists, the
department-wide policy for that priority applies. This allows, for example,
the Water Supply & Drainage Department to apply a stricter SLA to "sewage
overflow" than to "low water pressure," even though both might otherwise be
Medium priority.

## Default resolution hours by priority

- Critical: 4 hours
- High: 24 hours
- Medium: 72 hours
- Low: 168 hours (7 days)

Departments may tighten these defaults for categories with higher public
safety impact, but may not loosen them below the city-wide default without
Government Administrator sign-off.

## Measuring performance

Each department's SLA compliance rate is calculated monthly as:

`met complaints / (met complaints + breached complaints)`

Complaints still `on_track` or `at_risk` at the time of reporting are
excluded from that month's compliance calculation until they resolve.
Departments with a compliance rate below 80% over a rolling 30-day window
are flagged for a resourcing review by the Government Administrator,
covering officer staffing levels per ward and equipment availability.
