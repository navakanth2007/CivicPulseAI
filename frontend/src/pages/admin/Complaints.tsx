import { useMemo, useState } from 'react'
import { MapPin } from 'lucide-react'
import { useComplaints } from '@/hooks/useComplaints'
import { useDepartments } from '@/hooks/useDashboard'
import { Chip } from '@/components/Chip'
import { PriorityBadge, StatusBadge } from '@/components/StatusBadge'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { ComplaintStatus, Priority } from '@/types'
import { STATUS_LABELS, formatDateTime } from '@/utils/format'

const STATUS_FILTERS: Array<'All' | ComplaintStatus> = ['All', ...Object.values(ComplaintStatus)]
const PRIORITY_FILTERS: Array<'All' | Priority> = ['All', ...Object.values(Priority)]

export default function AdminComplaints() {
  const { data: complaints, isLoading, isError, refetch } = useComplaints()
  const { data: departments } = useDepartments()

  const [status, setStatus] = useState<'All' | ComplaintStatus>('All')
  const [priority, setPriority] = useState<'All' | Priority>('All')
  const [department, setDepartment] = useState('All')

  const filtered = useMemo(() => {
    return (complaints ?? []).filter((c) => {
      return (
        (status === 'All' || c.status === status) &&
        (priority === 'All' || c.priority === priority) &&
        (department === 'All' || c.department === department)
      )
    })
  }, [complaints, status, priority, department])

  return (
    <div className="space-y-5">
      <div className="rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-5 dark:-mx-1">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Complaints</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">{filtered.length} matching complaints</p>
      </div>

      <div className="space-y-2">
        <div className="flex gap-2 overflow-x-auto pb-1">
          {STATUS_FILTERS.map((s) => (
            <Chip key={s} active={status === s} onClick={() => setStatus(s)}>
              {s === 'All' ? 'All Statuses' : STATUS_LABELS[s]}
            </Chip>
          ))}
        </div>
        <div className="flex gap-2 overflow-x-auto pb-1">
          {PRIORITY_FILTERS.map((p) => (
            <Chip key={p} active={priority === p} onClick={() => setPriority(p)}>
              {p === 'All' ? 'All Priorities' : p[0].toUpperCase() + p.slice(1)}
            </Chip>
          ))}
        </div>
        <div className="flex gap-2 overflow-x-auto pb-1">
          <Chip active={department === 'All'} onClick={() => setDepartment('All')}>
            All Departments
          </Chip>
          {(departments ?? []).map((d) => (
            <Chip key={d.id} active={department === d.name} onClick={() => setDepartment(d.name)}>
              {d.name}
            </Chip>
          ))}
        </div>
      </div>

      {isLoading && <LoadingState label="Loading complaints…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}
      {filtered.length === 0 && complaints && <EmptyState title="No complaints match your filters" />}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {filtered.map((c) => (
          <div key={c.id} className="card transition-shadow hover:shadow-card">
            <div className="flex items-center justify-between gap-2">
              <span className="font-mono text-xs text-gray-400 dark:text-gray-500">{c.id}</span>
              <PriorityBadge priority={c.priority} />
            </div>
            <p className="mt-2 line-clamp-2 text-sm font-semibold text-gray-900 dark:text-white">{c.title}</p>
            <p className="mt-1 flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
              <MapPin className="h-3 w-3" /> {c.department} {c.wardName ? `· ${c.wardName}` : ''}
            </p>
            <div className="mt-3 flex items-center justify-between">
              <StatusBadge status={c.status} />
              <span className="text-xs text-gray-400 dark:text-gray-500">{formatDateTime(c.createdAt)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
