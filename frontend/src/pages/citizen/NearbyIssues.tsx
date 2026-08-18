import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { List, Map as MapIcon, MapPin } from 'lucide-react'
import { useComplaints } from '@/hooks/useComplaints'
import { MapView } from '@/components/MapView'
import { Chip } from '@/components/Chip'
import { PriorityBadge, StatusBadge } from '@/components/StatusBadge'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { Priority } from '@/types'
import { classNames } from '@/utils/format'

const CATEGORY_FILTERS = ['All', 'Pothole', 'Garbage Collection', 'Water Leakage', 'Street Lighting', 'Park Maintenance']
const SEVERITY_FILTERS: Array<'All' | Priority> = ['All', Priority.Critical, Priority.High, Priority.Medium, Priority.Low]
const DEFAULT_CENTER: [number, number] = [12.9716, 77.5946]

export default function NearbyIssues() {
  const { data: complaints, isLoading, isError, refetch } = useComplaints()
  const [view, setView] = useState<'map' | 'list'>('map')
  const [category, setCategory] = useState('All')
  const [severity, setSeverity] = useState<'All' | Priority>('All')

  const filtered = useMemo(() => {
    return (complaints ?? []).filter((c) => {
      const catMatch = category === 'All' || c.category === category
      const sevMatch = severity === 'All' || c.priority === severity
      return catMatch && sevMatch
    })
  }, [complaints, category, severity])

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900 dark:text-white">Nearby Issues</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-300">See what's happening around you.</p>
        </div>
        <div className="flex rounded-xl border border-gray-200 bg-white p-1 dark:border-gray-700 dark:bg-gray-900/70 dark:backdrop-blur-md">
          <button
            onClick={() => setView('map')}
            className={classNames('rounded-lg p-2', view === 'map' ? 'bg-brand-600 text-white' : 'text-gray-500 dark:text-gray-300')}
            aria-label="Map view"
          >
            <MapIcon className="h-4 w-4" />
          </button>
          <button
            onClick={() => setView('list')}
            className={classNames('rounded-lg p-2', view === 'list' ? 'bg-brand-600 text-white' : 'text-gray-500 dark:text-gray-300')}
            aria-label="List view"
          >
            <List className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-1">
        {CATEGORY_FILTERS.map((c) => (
          <Chip key={c} active={category === c} onClick={() => setCategory(c)}>
            {c}
          </Chip>
        ))}
      </div>
      <div className="flex gap-2 overflow-x-auto pb-1">
        {SEVERITY_FILTERS.map((s) => (
          <Chip key={s} active={severity === s} onClick={() => setSeverity(s)}>
            {s === 'All' ? 'All Severities' : s[0].toUpperCase() + s.slice(1)}
          </Chip>
        ))}
      </div>

      {isLoading && <LoadingState label="Loading nearby issues…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {filtered.length === 0 && complaints && (
        <EmptyState title="No issues match your filters" description="Try widening your filters." />
      )}

      {view === 'map' && filtered.length > 0 && (
        <MapView
          center={filtered[0]?.location ? [filtered[0].location.lat, filtered[0].location.lng] : DEFAULT_CENTER}
          height={380}
          markers={filtered
            .filter((c) => c.location)
            .map((c) => ({
              id: c.id,
              lat: c.location!.lat,
              lng: c.location!.lng,
              popup: (
                <div className="text-xs">
                  <p className="font-semibold">{c.title}</p>
                  <p className="text-gray-500 dark:text-gray-400">{c.category}</p>
                </div>
              ),
            }))}
        />
      )}

      {view === 'list' && filtered.length > 0 && (
        <div className="space-y-3">
          {filtered.map((c) => (
            <Link
              key={c.id}
              to={`/citizen/reports/${c.id}`}
              className="card flex items-center gap-3 transition-shadow hover:shadow-card"
            >
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand-50 text-brand-600 dark:bg-brand-950/40 dark:text-brand-400">
                <MapPin className="h-4 w-4" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-gray-900 dark:text-white">{c.title}</p>
                <p className="text-xs text-gray-500 dark:text-gray-300">{c.category} · {c.department}</p>
              </div>
              <div className="flex shrink-0 flex-col items-end gap-1">
                <PriorityBadge priority={c.priority} />
                <StatusBadge status={c.status} />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
