import { useState } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import {
  CheckCircle2,
  Loader2,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  User,
} from 'lucide-react'
import { useComplaint, useComplaintTimeline } from '@/hooks/useComplaints'
import { ErrorState, LoadingState } from '@/components/QueryState'
import { PriorityBadge, StatusBadge } from '@/components/StatusBadge'
import { MapView } from '@/components/MapView'
import { ComplaintStatus } from '@/types'
import { classNames, formatDateTime, formatSLACountdown } from '@/utils/format'
import { complaintsApi } from '@/api'

const TIMELINE_STEPS: { status: ComplaintStatus; label: string }[] = [
  { status: ComplaintStatus.Reported, label: 'Reported' },
  { status: ComplaintStatus.Assigned, label: 'Assigned' },
  { status: ComplaintStatus.OfficerEnRoute, label: 'Officer on the way' },
  { status: ComplaintStatus.InProgress, label: 'In Progress' },
  { status: ComplaintStatus.Resolved, label: 'Resolved' },
  { status: ComplaintStatus.CitizenConfirmed, label: 'Citizen Confirmation' },
]

export default function ComplaintDetails() {
  const { id } = useParams<{ id: string }>()
  const routerLocation = useLocation()
  const justSubmitted = Boolean((routerLocation.state as { justSubmitted?: boolean })?.justSubmitted)

  const { data: complaint, isLoading, isError, refetch } = useComplaint(id)
  const { data: timeline } = useComplaintTimeline(id)

  if (isLoading) return <LoadingState label="Loading report…" />
  if (isError || !complaint) return <ErrorState onRetry={() => refetch()} message="We couldn't find that report." />

  const currentIndex = TIMELINE_STEPS.findIndex((s) => s.status === complaint.status)
  const sla = complaint.slaDueAt ? formatSLACountdown(complaint.slaDueAt) : null

  return (
    <div className="mx-auto max-w-2xl space-y-6 pb-10">
      {justSubmitted && (
        <div className="flex items-center gap-2 rounded-xl2 border border-green-200 bg-green-50 p-3 text-sm text-status-resolved dark:border-green-900 dark:bg-green-950/30">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          Your report was submitted successfully. We'll keep you updated here.
        </div>
      )}

      <div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs text-gray-400 dark:text-gray-500">{complaint.id}</span>
          <PriorityBadge priority={complaint.priority} />
          <StatusBadge status={complaint.status} />
        </div>
        <h1 className="mt-2 text-xl font-bold text-gray-900 dark:text-white">{complaint.title}</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-300">{complaint.description}</p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <InfoTile label="Department" value={complaint.department} />
        <InfoTile label="Officer" value={complaint.officerName ?? 'Unassigned'} />
        <InfoTile label="Reported" value={formatDateTime(complaint.createdAt)} />
        <InfoTile
          label="SLA"
          value={sla ? sla.label : '—'}
          tone={sla?.isOverdue ? 'critical' : sla?.urgent ? 'high' : 'default'}
        />
      </div>

      {complaint.location && (
        <MapView
          center={[complaint.location.lat, complaint.location.lng]}
          markers={[{ id: complaint.id, lat: complaint.location.lat, lng: complaint.location.lng }]}
        />
      )}

      {/* Status timeline */}
      <section className="card">
        <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">Status Timeline</h2>
        <ol className="space-y-0">
          {TIMELINE_STEPS.map((step, i) => {
            const done = currentIndex >= 0 && i <= currentIndex
            const event = timeline?.find((t) => t.status === step.status)
            return (
              <li key={step.status} className="relative flex gap-3 pb-6 last:pb-0">
                {i < TIMELINE_STEPS.length - 1 && (
                  <span
                    className={classNames(
                      'absolute left-[11px] top-6 h-full w-0.5',
                      done ? 'bg-brand-500' : 'bg-gray-200 dark:bg-gray-700'
                    )}
                  />
                )}
                <span
                  className={classNames(
                    'z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full',
                    done ? 'bg-brand-600 text-white' : 'bg-gray-200 text-gray-400 dark:bg-gray-700 dark:text-gray-300'
                  )}
                >
                  {done ? <CheckCircle2 className="h-3.5 w-3.5" /> : <span className="h-1.5 w-1.5 rounded-full bg-current" />}
                </span>
                <div className="min-w-0 pt-0.5">
                  <p className={classNames('text-sm font-medium', done ? 'text-gray-900 dark:text-white' : 'text-gray-400 dark:text-gray-500')}>
                    {step.label}
                  </p>
                  {event && (
                    <p className="mt-0.5 text-xs text-gray-400 dark:text-gray-500">
                      {formatDateTime(event.timestamp)} {event.actor && `· ${event.actor}`}
                      {event.note && ` — ${event.note}`}
                    </p>
                  )}
                </div>
              </li>
            )
          })}
        </ol>
      </section>

      {complaint.aiAnalysis && (
        <section className="card dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-brand-600" />
            <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">AI Analysis Summary</h2>
            {complaint.aiAnalysis.isDemo && (
              <span className="badge bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-200 dark:bg-brand-950/40 dark:text-brand-300">
                DEMO AI
              </span>
            )}
          </div>
          <p className="mt-2 text-sm text-gray-600 dark:text-gray-300">{complaint.aiAnalysis.summary}</p>
        </section>
      )}

      {complaint.photos.length > 0 && (
        <section>
          <h2 className="mb-2 text-sm font-semibold text-gray-800 dark:text-gray-100">Evidence Photos</h2>
          <div className="flex flex-wrap gap-2">
            {complaint.photos.map((src) => (
              <img key={src} src={src} alt="Evidence" className="h-24 w-24 rounded-lg object-cover" />
            ))}
          </div>
        </section>
      )}

      {(complaint.status === ComplaintStatus.Resolved || complaint.status === ComplaintStatus.CitizenConfirmed) && (
        <FeedbackCard complaintId={complaint.id} />
      )}
    </div>
  )
}

function InfoTile({
  label,
  value,
  tone = 'default',
}: {
  label: string
  value: string
  tone?: 'default' | 'critical' | 'high'
}) {
  return (
    <div className="rounded-xl border border-gray-100 bg-white p-3 dark:border-white/10 dark:bg-gray-900/70 dark:backdrop-blur-md">
      <p className="text-[11px] uppercase tracking-wide text-gray-400 dark:text-gray-500">{label}</p>
      <p
        className={classNames(
          'mt-0.5 truncate text-sm font-semibold',
          tone === 'critical' ? 'text-status-critical' : tone === 'high' ? 'text-status-high' : 'text-gray-800 dark:text-gray-100'
        )}
      >
        {value}
      </p>
    </div>
  )
}

function FeedbackCard({ complaintId }: { complaintId: string }) {
  const [submitted, setSubmitted] = useState<null | boolean>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleFeedback(isFixed: boolean) {
    setIsSubmitting(true)
    try {
      await complaintsApi.submitComplaintFeedback(complaintId, { complaintId, isFixed })
    } catch {
      // Demo mode — accept locally even if the backend isn't reachable.
    } finally {
      setSubmitted(isFixed)
      setIsSubmitting(false)
    }
  }

  if (submitted !== null) {
    return (
      <div className="card flex items-center gap-2 border-green-100 bg-green-50 text-status-resolved dark:border-green-900 dark:bg-green-950/30">
        <CheckCircle2 className="h-4 w-4" />
        <p className="text-sm font-medium">
          Thanks for confirming! {submitted ? 'Glad it’s fixed.' : "We've reopened this for another look."}
        </p>
      </div>
    )
  }

  return (
    <div className="card">
      <p className="flex items-center gap-2 text-sm font-semibold text-gray-800 dark:text-gray-100">
        <User className="h-4 w-4 text-brand-600" /> Is this issue actually fixed?
      </p>
      <div className="mt-3 flex gap-3">
        <button
          onClick={() => handleFeedback(true)}
          disabled={isSubmitting}
          className="btn-secondary flex-1 hover:border-status-resolved hover:text-status-resolved"
        >
          {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <ThumbsUp className="h-4 w-4" />}
          Yes
        </button>
        <button
          onClick={() => handleFeedback(false)}
          disabled={isSubmitting}
          className="btn-secondary flex-1 hover:border-status-critical hover:text-status-critical"
        >
          {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <ThumbsDown className="h-4 w-4" />}
          No
        </button>
      </div>
    </div>
  )
}
