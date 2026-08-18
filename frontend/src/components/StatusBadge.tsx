import { AlertTriangle, CheckCircle2, Clock, Loader2, MapPin, Send, ThumbsUp } from 'lucide-react'
import { ComplaintStatus, Priority } from '@/types'
import { PRIORITY_LABELS, STATUS_LABELS, classNames } from '@/utils/format'

const PRIORITY_STYLES: Record<Priority, string> = {
  [Priority.Critical]: 'bg-red-50 text-status-critical ring-1 ring-inset ring-red-200 dark:bg-red-950/40 dark:ring-red-900',
  [Priority.High]: 'bg-orange-50 text-status-high ring-1 ring-inset ring-orange-200 dark:bg-orange-950/40 dark:ring-orange-900',
  [Priority.Medium]: 'bg-amber-50 text-status-medium ring-1 ring-inset ring-amber-200 dark:bg-amber-950/40 dark:ring-amber-900',
  [Priority.Low]: 'bg-gray-100 text-status-low ring-1 ring-inset ring-gray-200 dark:bg-gray-800 dark:ring-gray-700',
}

export function PriorityBadge({ priority, className }: { priority: Priority; className?: string }) {
  return (
    <span className={classNames('badge', PRIORITY_STYLES[priority], className)}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {PRIORITY_LABELS[priority]}
    </span>
  )
}

const STATUS_STYLES: Record<ComplaintStatus, string> = {
  [ComplaintStatus.Reported]: 'bg-gray-100 text-gray-600 ring-1 ring-inset ring-gray-200 dark:bg-gray-800 dark:text-gray-300 dark:ring-gray-700',
  [ComplaintStatus.Assigned]: 'bg-blue-50 text-status-progress ring-1 ring-inset ring-blue-200 dark:bg-blue-950/40 dark:ring-blue-900',
  [ComplaintStatus.OfficerEnRoute]: 'bg-blue-50 text-status-progress ring-1 ring-inset ring-blue-200 dark:bg-blue-950/40 dark:ring-blue-900',
  [ComplaintStatus.InProgress]: 'bg-amber-50 text-status-medium ring-1 ring-inset ring-amber-200 dark:bg-amber-950/40 dark:ring-amber-900',
  [ComplaintStatus.Resolved]: 'bg-green-50 text-status-resolved ring-1 ring-inset ring-green-200 dark:bg-green-950/40 dark:ring-green-900',
  [ComplaintStatus.CitizenConfirmed]: 'bg-green-50 text-status-resolved ring-1 ring-inset ring-green-200 dark:bg-green-950/40 dark:ring-green-900',
  [ComplaintStatus.Reopened]: 'bg-red-50 text-status-critical ring-1 ring-inset ring-red-200 dark:bg-red-950/40 dark:ring-red-900',
}

const STATUS_ICONS: Record<ComplaintStatus, typeof Send> = {
  [ComplaintStatus.Reported]: Send,
  [ComplaintStatus.Assigned]: MapPin,
  [ComplaintStatus.OfficerEnRoute]: Loader2,
  [ComplaintStatus.InProgress]: Clock,
  [ComplaintStatus.Resolved]: CheckCircle2,
  [ComplaintStatus.CitizenConfirmed]: ThumbsUp,
  [ComplaintStatus.Reopened]: AlertTriangle,
}

export function StatusBadge({ status, className }: { status: ComplaintStatus; className?: string }) {
  const Icon = STATUS_ICONS[status]
  return (
    <span className={classNames('badge', STATUS_STYLES[status], className)}>
      <Icon className="h-3 w-3" />
      {STATUS_LABELS[status]}
    </span>
  )
}
