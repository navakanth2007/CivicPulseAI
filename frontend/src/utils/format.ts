import { Priority, ComplaintStatus } from '@/types'

export function formatRelativeTime(iso: string): string {
  const date = new Date(iso)
  const diffMs = date.getTime() - Date.now()
  const diffMin = Math.round(diffMs / 60000)
  const abs = Math.abs(diffMin)

  if (abs < 1) return 'just now'
  if (abs < 60) return rtf(diffMin, 'minute')
  const diffHr = Math.round(diffMin / 60)
  if (Math.abs(diffHr) < 24) return rtf(diffHr, 'hour')
  const diffDay = Math.round(diffHr / 24)
  return rtf(diffDay, 'day')
}

function rtf(value: number, unit: Intl.RelativeTimeFormatUnit): string {
  const formatter = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })
  return formatter.format(value, unit)
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export function formatSLACountdown(dueAtIso: string): {
  label: string
  isOverdue: boolean
  urgent: boolean
} {
  const due = new Date(dueAtIso).getTime()
  const now = Date.now()
  const diffMs = due - now
  const isOverdue = diffMs <= 0
  const absMs = Math.abs(diffMs)
  const hours = Math.floor(absMs / 3_600_000)
  const minutes = Math.floor((absMs % 3_600_000) / 60_000)

  let label: string
  if (hours >= 24) {
    const days = Math.floor(hours / 24)
    label = `${days}d ${hours % 24}h`
  } else {
    label = `${hours}h ${minutes}m`
  }

  return {
    label: isOverdue ? `Overdue by ${label}` : `${label} left`,
    isOverdue,
    urgent: !isOverdue && diffMs < 3 * 3_600_000,
  }
}

export const PRIORITY_LABELS: Record<Priority, string> = {
  [Priority.Critical]: 'Critical',
  [Priority.High]: 'High',
  [Priority.Medium]: 'Medium',
  [Priority.Low]: 'Low',
}

export const STATUS_LABELS: Record<ComplaintStatus, string> = {
  [ComplaintStatus.Reported]: 'Reported',
  [ComplaintStatus.Assigned]: 'Assigned',
  [ComplaintStatus.OfficerEnRoute]: 'Officer on the way',
  [ComplaintStatus.InProgress]: 'In Progress',
  [ComplaintStatus.Resolved]: 'Resolved',
  [ComplaintStatus.CitizenConfirmed]: 'Confirmed',
  [ComplaintStatus.Reopened]: 'Reopened',
}

export function classNames(...values: Array<string | false | null | undefined>) {
  return values.filter(Boolean).join(' ')
}
