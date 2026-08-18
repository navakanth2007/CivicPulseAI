import { Link } from 'react-router-dom'
import { Clock, ImageOff, MapPin } from 'lucide-react'
import { useComplaints } from '@/hooks/useComplaints'
import { StatusBadge } from '@/components/StatusBadge'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { formatSLACountdown } from '@/utils/format'
import { ComplaintStatus } from '@/types'

export default function MyReports() {
  const { data: complaints, isLoading, isError, refetch } = useComplaints({ mine: true })

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-gray-900 dark:text-white">My Reports</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-300">Track every issue you've reported.</p>
      </div>

      {isLoading && <LoadingState label="Loading your reports…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {complaints && complaints.length === 0 && (
        <EmptyState
          title="No reports yet"
          description="Issues you report will show up here with live status updates."
          action={
            <Link to="/citizen/report" className="btn-primary">
              Report your first issue
            </Link>
          }
        />
      )}

      {complaints && complaints.length > 0 && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {complaints.map((c) => (
            <Link
              key={c.id}
              to={`/citizen/reports/${c.id}`}
              className="card flex gap-3 transition-shadow hover:shadow-card"
            >
              <div className="h-16 w-16 shrink-0 overflow-hidden rounded-lg bg-gray-100 dark:bg-white/10">
                {c.photos[0] ? (
                  <img src={c.photos[0]} alt="" className="h-full w-full object-cover" />
                ) : (
                  <div className="flex h-full w-full items-center justify-center text-gray-300">
                    <ImageOff className="h-5 w-5" />
                  </div>
                )}
              </div>
              <div className="min-w-0 flex-1">
                <p className="line-clamp-2 text-sm font-semibold text-gray-900 dark:text-white">{c.title}</p>
                <p className="mt-0.5 flex items-center gap-1 text-xs text-gray-500 dark:text-gray-300">
                  <MapPin className="h-3 w-3" /> {c.department}
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <StatusBadge status={c.status} />
                  {c.slaDueAt && c.status !== ComplaintStatus.Resolved && (
                    <span className="flex items-center gap-1 text-xs text-gray-400 dark:text-gray-500">
                      <Clock className="h-3 w-3" />
                      {formatSLACountdown(c.slaDueAt).label}
                    </span>
                  )}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
