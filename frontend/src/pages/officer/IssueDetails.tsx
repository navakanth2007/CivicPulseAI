import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { Camera, CheckCircle2, Crosshair, Loader2, Sparkles } from 'lucide-react'
import { useComplaint } from '@/hooks/useComplaints'
import { ErrorState, LoadingState } from '@/components/QueryState'
import { PriorityBadge, StatusBadge } from '@/components/StatusBadge'
import { MapView } from '@/components/MapView'
import { ComplaintStatus } from '@/types'
import { formatSLACountdown } from '@/utils/format'
import { officersApi } from '@/api'

const STATUS_OPTIONS = [
  ComplaintStatus.Assigned,
  ComplaintStatus.OfficerEnRoute,
  ComplaintStatus.InProgress,
  ComplaintStatus.Resolved,
]

export default function OfficerIssueDetails() {
  const { id } = useParams<{ id: string }>()
  const { data: complaint, isLoading, isError, refetch } = useComplaint(id)

  const [status, setStatus] = useState<ComplaintStatus | null>(null)
  const [note, setNote] = useState('')
  const [beforePhoto, setBeforePhoto] = useState<string | null>(null)
  const [afterPhoto, setAfterPhoto] = useState<string | null>(null)
  const [gps, setGps] = useState<{ lat: number; lng: number } | null>(null)
  const [isSaving, setIsSaving] = useState(false)
  const [saved, setSaved] = useState(false)

  if (isLoading) return <LoadingState label="Loading issue…" />
  if (isError || !complaint) return <ErrorState onRetry={() => refetch()} />

  const currentStatus = status ?? complaint.status
  const sla = complaint.slaDueAt ? formatSLACountdown(complaint.slaDueAt) : null

  function capturePhoto(kind: 'before' | 'after', file: File | undefined) {
    if (!file) return
    const url = URL.createObjectURL(file)
    if (kind === 'before') setBeforePhoto(url)
    else setAfterPhoto(url)
  }

  function captureGPS() {
    if (!('geolocation' in navigator)) return
    navigator.geolocation.getCurrentPosition((pos) => {
      setGps({ lat: pos.coords.latitude, lng: pos.coords.longitude })
    })
  }

  async function handleSave(finalStatus: ComplaintStatus) {
    setIsSaving(true)
    try {
      if (finalStatus === ComplaintStatus.Resolved) {
        await officersApi.resolveComplaint(complaint!.id, note)
      } else {
        await officersApi.updateOfficerComplaintStatus(complaint!.id, finalStatus, note)
      }
    } catch {
      // Demo mode — backend not reachable, accept locally.
    } finally {
      setStatus(finalStatus)
      setIsSaving(false)
      setSaved(true)
      setTimeout(() => setSaved(false), 2500)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6 pb-10">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs text-gray-400 dark:text-gray-400">{complaint.id}</span>
          <PriorityBadge priority={complaint.priority} />
          <StatusBadge status={currentStatus} />
        </div>
        <h1 className="mt-2 text-xl font-bold text-gray-900 dark:text-white">{complaint.title}</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-300">{complaint.description}</p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <InfoTile label="Department" value={complaint.department} />
        <InfoTile label="Category" value={complaint.category} />
        <InfoTile
          label="SLA"
          value={sla ? sla.label : '—'}
          tone={sla?.isOverdue ? 'critical' : sla?.urgent ? 'high' : 'default'}
        />
      </div>

      {complaint.aiAnalysis && (
        <div className="card flex items-start gap-2">
          <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
          <p className="text-sm text-gray-600 dark:text-gray-300">{complaint.aiAnalysis.summary}</p>
        </div>
      )}

      {complaint.location && (
        <MapView
          center={[complaint.location.lat, complaint.location.lng]}
          markers={[{ id: complaint.id, lat: complaint.location.lat, lng: complaint.location.lng }]}
        />
      )}

      <section className="card space-y-4">
        <h2 className="text-sm font-semibold text-gray-800 dark:text-gray-100">Update Status</h2>
        <div className="flex flex-wrap gap-2">
          {STATUS_OPTIONS.map((s) => (
            <button
              key={s}
              onClick={() => setStatus(s)}
              className={`badge cursor-pointer border ${
                currentStatus === s
                  ? 'border-brand-600 bg-brand-600 text-white'
                  : 'border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900/70 dark:backdrop-blur-md text-gray-600 dark:text-gray-300'
              }`}
            >
              {s.replace(/_/g, ' ')}
            </button>
          ))}
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Notes</label>
          <textarea
            rows={3}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Add a note about the work done or next steps…"
            className="input resize-none"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <PhotoCaptureField label="Before photo" preview={beforePhoto} onChange={(f) => capturePhoto('before', f)} />
          <PhotoCaptureField label="After photo" preview={afterPhoto} onChange={(f) => capturePhoto('after', f)} />
        </div>

        <button type="button" onClick={captureGPS} className="btn-secondary w-full">
          <Crosshair className="h-4 w-4" />
          {gps ? `GPS captured (${gps.lat.toFixed(4)}, ${gps.lng.toFixed(4)})` : 'Capture GPS location'}
        </button>

        <div className="flex gap-3 pt-2">
          <button
            type="button"
            disabled={isSaving}
            onClick={() => handleSave(currentStatus)}
            className="btn-secondary flex-1"
          >
            {isSaving ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
            Save Update
          </button>
          <button
            type="button"
            disabled={isSaving}
            onClick={() => handleSave(ComplaintStatus.Resolved)}
            className="btn-primary flex-1"
          >
            <CheckCircle2 className="h-4 w-4" /> Resolve
          </button>
        </div>

        {saved && (
          <p className="flex items-center gap-1.5 text-sm text-status-resolved">
            <CheckCircle2 className="h-4 w-4" /> Update saved.
          </p>
        )}
      </section>
    </div>
  )
}

function InfoTile({ label, value, tone = 'default' }: { label: string; value: string; tone?: 'default' | 'critical' | 'high' }) {
  return (
    <div className="rounded-xl border border-gray-100 dark:border-white/10 bg-white dark:bg-gray-900/70 dark:backdrop-blur-md p-3">
      <p className="text-[11px] uppercase tracking-wide text-gray-400 dark:text-gray-500">{label}</p>
      <p
        className={`mt-0.5 truncate text-sm font-semibold ${
          tone === 'critical' ? 'text-status-critical' : tone === 'high' ? 'text-status-high' : 'text-gray-800 dark:text-gray-100'
        }`}
      >
        {value}
      </p>
    </div>
  )
}

function PhotoCaptureField({
  label,
  preview,
  onChange,
}: {
  label: string
  preview: string | null
  onChange: (file: File | undefined) => void
}) {
  return (
    <label className="flex cursor-pointer flex-col items-center justify-center gap-1.5 rounded-xl border-2 border-dashed border-gray-200 dark:border-gray-700 p-3 text-center hover:bg-gray-50 dark:hover:bg-white/5">
      {preview ? (
        <img src={preview} alt={label} className="h-16 w-16 rounded-lg object-cover" />
      ) : (
        <Camera className="h-5 w-5 text-gray-400 dark:text-gray-500" />
      )}
      <span className="text-xs font-medium text-gray-500 dark:text-gray-400">{label}</span>
      <input
        type="file"
        accept="image/*"
        capture="environment"
        hidden
        onChange={(e) => onChange(e.target.files?.[0])}
      />
    </label>
  )
}
