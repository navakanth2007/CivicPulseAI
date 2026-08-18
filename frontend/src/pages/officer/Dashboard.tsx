import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, Clock3, ListChecks, MapPin } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'
import { useOfficerDashboard } from '@/hooks/useDashboard'
import { useOfficerComplaints } from '@/hooks/useOfficerComplaints'
import { StatCard } from '@/components/StatCard'
import { LoadingState } from '@/components/QueryState'
import { PriorityBadge, StatusBadge } from '@/components/StatusBadge'
import { formatSLACountdown } from '@/utils/format'

export default function OfficerDashboard() {
  const { user } = useAuth()
  const { data: stats, isLoading } = useOfficerDashboard()
  const { data: complaints } = useOfficerComplaints()

  const urgent = (complaints ?? [])
    .filter((c) => c.slaDueAt)
    .sort((a, b) => new Date(a.slaDueAt!).getTime() - new Date(b.slaDueAt!).getTime())
    .slice(0, 3)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900 dark:text-white">Welcome back, {user?.name?.split(' ')[0]}</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">Here's what's on your plate today.</p>
      </div>

      {isLoading ? (
        <LoadingState label="Loading today's stats…" />
      ) : (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 dark:rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-4">
          <StatCard label="Critical" value={stats?.criticalToday ?? 0} icon={AlertTriangle} tone="critical" />
          <StatCard label="Due Soon" value={stats?.dueSoon ?? 0} icon={Clock3} tone="high" />
          <StatCard label="Nearby" value={stats?.nearby ?? 0} icon={MapPin} tone="brand" />
          <StatCard label="Total Assigned" value={stats?.total ?? 0} icon={ListChecks} tone="default" />
        </div>
      )}

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-400 dark:text-gray-500">Most urgent</h2>
          <Link to="/officer/assigned" className="flex items-center gap-1 text-sm font-medium text-brand-600">
            View all <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="space-y-3">
          {urgent.map((c) => {
            const sla = c.slaDueAt ? formatSLACountdown(c.slaDueAt) : null
            return (
              <Link
                key={c.id}
                to={`/officer/issues/${c.id}`}
                className="card flex items-center justify-between gap-3 transition-shadow hover:shadow-card"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-gray-900 dark:text-white">{c.title}</p>
                  <div className="mt-1 flex flex-wrap items-center gap-2">
                    <PriorityBadge priority={c.priority} />
                    <StatusBadge status={c.status} />
                  </div>
                </div>
                {sla && (
                  <span
                    className={`shrink-0 text-xs font-semibold ${sla.isOverdue ? 'text-status-critical' : sla.urgent ? 'text-status-high' : 'text-gray-400 dark:text-gray-400'}`}
                  >
                    {sla.label}
                  </span>
                )}
              </Link>
            )
          })}
        </div>
      </section>
    </div>
  )
}
