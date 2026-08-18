import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { CheckCircle2, Navigation, PenSquare, UserCheck } from 'lucide-react'
import { useOfficerComplaints } from '@/hooks/useOfficerComplaints'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { PriorityBadge, StatusBadge } from '@/components/StatusBadge'
import { ComplaintStatus } from '@/types'
import { formatSLACountdown } from '@/utils/format'

export default function AssignedIssues() {
  const { data: complaints, isLoading, isError, refetch } = useOfficerComplaints()
  const [busyId, setBusyId] = useState<string | null>(null)

  const sorted = useMemo(() => {
    return [...(complaints ?? [])].sort((a, b) => {
      if (!a.slaDueAt) return 1
      if (!b.slaDueAt) return -1
      return new Date(a.slaDueAt).getTime() - new Date(b.slaDueAt).getTime()
    })
  }, [complaints])

  async function handleAction(id: string, action: string) {
    setBusyId(id)
    await new Promise((r) => setTimeout(r, 500))
    setBusyId(null)
    // In production this calls PATCH /officer/complaints/{id}/status or /resolve.
    console.info(`[demo] ${action} triggered for ${id}`)
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-gray-900 dark:text-white">Assigned Issues</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">Sorted by SLA urgency — most urgent first.</p>
      </div>

      {isLoading && <LoadingState label="Loading your queue…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}
      {sorted.length === 0 && complaints && <EmptyState title="Your queue is empty" description="Nice work — nothing pending right now." />}

      <div className="space-y-3">
        {sorted.map((c) => {
          const sla = c.slaDueAt ? formatSLACountdown(c.slaDueAt) : null
          const isBusy = busyId === c.id
          return (
            <div key={c.id} className="card">
              <div className="flex items-start justify-between gap-3">
                <Link to={`/officer/issues/${c.id}`} className="min-w-0">
                  <p className="line-clamp-2 text-sm font-semibold text-gray-900 hover:text-brand-700 dark:text-white">{c.title}</p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-2">
                    <PriorityBadge priority={c.priority} />
                    <StatusBadge status={c.status} />
                    {typeof c.distanceMeters === 'number' && (
                      <span className="text-xs text-gray-400 dark:text-gray-400">
                        {(c.distanceMeters / 1000).toFixed(1)} km away
                      </span>
                    )}
                  </div>
                </Link>
                {sla && (
                  <span
                    className={`shrink-0 whitespace-nowrap text-xs font-semibold ${sla.isOverdue ? 'text-status-critical' : sla.urgent ? 'text-status-high' : 'text-gray-400 dark:text-gray-400'}`}
                  >
                    {sla.label}
                  </span>
                )}
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  disabled={isBusy}
                  onClick={() => handleAction(c.id, 'navigate')}
                  className="btn-ghost gap-1.5 bg-gray-100 dark:bg-white/10 text-xs"
                >
                  <Navigation className="h-3.5 w-3.5" /> Navigate
                </button>
                {c.status === ComplaintStatus.Assigned && (
                  <button
                    disabled={isBusy}
                    onClick={() => handleAction(c.id, 'accept')}
                    className="btn-ghost gap-1.5 bg-blue-50 dark:bg-blue-950/30 text-xs text-status-progress"
                  >
                    <UserCheck className="h-3.5 w-3.5" /> Accept
                  </button>
                )}
                <Link
                  to={`/officer/issues/${c.id}`}
                  className="btn-ghost gap-1.5 bg-amber-50 dark:bg-amber-950/30 text-xs text-status-medium"
                >
                  <PenSquare className="h-3.5 w-3.5" /> Update
                </Link>
                {c.status !== ComplaintStatus.Resolved && (
                  <button
                    disabled={isBusy}
                    onClick={() => handleAction(c.id, 'resolve')}
                    className="btn-ghost gap-1.5 bg-green-50 dark:bg-green-950/30 text-xs text-status-resolved"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Resolve
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
