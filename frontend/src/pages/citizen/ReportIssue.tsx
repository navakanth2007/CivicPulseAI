import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Camera,
  CheckCircle2,
  ImagePlus,
  Loader2,
  Mic,
  Navigation,
  Sparkles,
  X,
} from 'lucide-react'
import { ComplaintStatus, Priority } from '@/types'
import type { AIAnalysis, Complaint } from '@/types'
import { MapView } from '@/components/MapView'
import { mockAIAnalysisFor } from '@/utils/mockData'
import { addLocalComplaint } from '@/utils/localComplaints'
import { complaintsApi, ApiError } from '@/api'
import { classNames } from '@/utils/format'

type Step = 'describe' | 'analyzing' | 'confirm' | 'submitting'

interface LocationState {
  lat: number
  lng: number
  address?: string
}

export default function ReportIssue() {
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [step, setStep] = useState<Step>('describe')
  const [description, setDescription] = useState('')
  const [photos, setPhotos] = useState<File[]>([])
  const [photoPreviews, setPhotoPreviews] = useState<string[]>([])
  const [location, setLocation] = useState<LocationState | null>(null)
  const [locationError, setLocationError] = useState<string | null>(null)
  const [isLocating, setIsLocating] = useState(false)
  const [analysis, setAnalysis] = useState<AIAnalysis | null>(null)
  const [dragOver, setDragOver] = useState(false)
  const [submitError, setSubmitError] = useState<string | null>(null)

  function handleFiles(files: FileList | null) {
    if (!files) return
    const list = Array.from(files).slice(0, 4 - photos.length)
    if (list.length === 0) return
    setPhotos((prev) => [...prev, ...list])
    setPhotoPreviews((prev) => [...prev, ...list.map((f) => URL.createObjectURL(f))])
  }

  function removePhoto(index: number) {
    setPhotos((prev) => prev.filter((_, i) => i !== index))
    setPhotoPreviews((prev) => prev.filter((_, i) => i !== index))
  }

  function handleUseLocation() {
    setLocationError(null)
    if (!('geolocation' in navigator)) {
      setLocationError('Location services are not available on this device.')
      return
    }
    setIsLocating(true)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocation({ lat: pos.coords.latitude, lng: pos.coords.longitude })
        setIsLocating(false)
      },
      () => {
        setLocationError('Location access was denied. You can still submit without it.')
        setIsLocating(false)
      },
      { enableHighAccuracy: true, timeout: 8000 }
    )
  }

  async function handleAnalyze() {
    if (!description.trim()) return
    setStep('analyzing')
    // Simulated AI classification step (client-side demo). In production this
    // calls the backend's analysis pipeline as part of complaint creation.
    await new Promise((r) => setTimeout(r, 900))
    const mock = mockAIAnalysisFor(description)
    setAnalysis({ ...mock, isDemo: true })
    setStep('confirm')
  }

  async function handleSubmit() {
    if (!analysis) return
    setStep('submitting')
    setSubmitError(null)

    const payload = {
      title: description.slice(0, 80),
      description,
      locationLat: location?.lat,
      locationLng: location?.lng,
      locationAddress: location?.address,
    }

    try {
      const created = await complaintsApi.createComplaint(payload)

      // Best-effort photo upload -- a failed photo attachment must never
      // block navigation to the (already successfully created) report.
      await Promise.all(
        photos.map((file) =>
          complaintsApi.uploadComplaintAttachment(created.complaint.id, file).catch((err) => {
            console.warn('[ReportIssue] Photo upload failed, continuing without it', err)
          })
        )
      )

      navigate(`/citizen/reports/${created.complaint.id}`, { state: { justSubmitted: true } })
    } catch (err) {
      // Only fall back to a local demo complaint when the backend itself is
      // unreachable (no `status` on the error) -- a real validation/auth/
      // server error should surface so the citizen can fix it and retry,
      // matching the pattern already used for magic-link login.
      const status = err instanceof ApiError ? err.status : undefined
      if (status !== undefined) {
        setSubmitError(err instanceof Error ? err.message : 'Failed to submit your report. Please try again.')
        setStep('confirm')
        return
      }

      const id = `CP-${Math.floor(10000 + Math.random() * 89999)}`
      const now = new Date().toISOString()
      const localComplaint: Complaint = {
        id,
        title: payload.title,
        description,
        status: ComplaintStatus.Reported,
        priority: analysis.priority,
        category: analysis.category,
        department: analysis.department,
        location: location ? { ...location } : undefined,
        photos: photoPreviews,
        aiAnalysis: analysis,
        createdAt: now,
        updatedAt: now,
      }
      addLocalComplaint(localComplaint)
      navigate(`/citizen/reports/${id}`, { state: { justSubmitted: true } })
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6 pb-10">
      <div>
        <h1 className="text-xl font-bold text-gray-900 dark:text-white">Report an Issue</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-300">
          Tell us what's wrong — CivicPulse AI will classify and route it automatically.
        </p>
      </div>

      <Stepper step={step} />

      {(step === 'describe' || step === 'analyzing') && (
        <div className="space-y-5">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">
              Describe the problem
            </label>
            <div className="relative">
              <textarea
                rows={5}
                placeholder="Describe the problem..."
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="input resize-none pr-12"
              />
              <button
                type="button"
                title="Voice reporting coming soon"
                disabled
                className="absolute bottom-3 right-3 flex h-9 w-9 items-center justify-center rounded-full bg-gray-100 text-gray-400 disabled:cursor-not-allowed dark:bg-white/10"
              >
                <Mic className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Add photos</label>
            <div
              onDragOver={(e) => {
                e.preventDefault()
                setDragOver(true)
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault()
                setDragOver(false)
                handleFiles(e.dataTransfer.files)
              }}
              onClick={() => fileInputRef.current?.click()}
              className={classNames(
                'flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl2 border-2 border-dashed px-4 py-8 text-center transition-colors',
                dragOver ? 'border-brand-400 bg-brand-50 dark:bg-brand-950/40' : 'border-gray-200 bg-white hover:bg-gray-50 dark:border-gray-700 dark:bg-gray-900/70 dark:backdrop-blur-md dark:hover:bg-white/5'
              )}
            >
              <ImagePlus className="h-6 w-6 text-gray-400" />
              <p className="text-sm text-gray-500 dark:text-gray-300">
                <span className="font-medium text-brand-600">Tap to upload</span> or drag photos here
              </p>
              <p className="text-xs text-gray-400 dark:text-gray-500">Up to 4 photos</p>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                multiple
                hidden
                onChange={(e) => handleFiles(e.target.files)}
              />
            </div>
            {photoPreviews.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2">
                {photoPreviews.map((src, i) => (
                  <div key={src} className="relative h-16 w-16 overflow-hidden rounded-lg border border-gray-200 dark:border-gray-700">
                    <img src={src} alt="Upload preview" className="h-full w-full object-cover" />
                    <button
                      type="button"
                      onClick={() => removePhoto(i)}
                      className="absolute right-0.5 top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-black/60 text-white"
                      aria-label="Remove photo"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Location</label>
            <button
              type="button"
              onClick={handleUseLocation}
              disabled={isLocating}
              className="btn-secondary w-full"
            >
              {isLocating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Navigation className="h-4 w-4" />
              )}
              {location ? 'Location captured' : 'Use my location'}
            </button>
            {locationError && <p className="mt-2 text-xs text-status-high">{locationError}</p>}
            {location && (
              <div className="mt-3">
                <MapView
                  center={[location.lat, location.lng]}
                  markers={[{ id: 'pin', lat: location.lat, lng: location.lng }]}
                  height={160}
                  zoom={16}
                />
              </div>
            )}
          </div>

          <button
            type="button"
            disabled={!description.trim() || step === 'analyzing'}
            onClick={handleAnalyze}
            className="btn-primary w-full"
          >
            {step === 'analyzing' ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Analyzing with AI…
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" /> Analyze with AI
              </>
            )}
          </button>
        </div>
      )}

      {(step === 'confirm' || step === 'submitting') && analysis && (
        <ConfirmAnalysis
          analysis={analysis}
          onChange={setAnalysis}
          onBack={() => setStep('describe')}
          onSubmit={handleSubmit}
          isSubmitting={step === 'submitting'}
          error={submitError}
        />
      )}
    </div>
  )
}

function Stepper({ step }: { step: Step }) {
  const isConfirmPhase = step === 'confirm' || step === 'submitting'
  return (
    <div className="flex items-center gap-2 text-xs font-medium text-gray-400 dark:text-gray-500">
      <span className={classNames('flex items-center gap-1.5', !isConfirmPhase && 'text-brand-700 dark:text-brand-400')}>
        <span
          className={classNames(
            'flex h-5 w-5 items-center justify-center rounded-full text-[11px]',
            !isConfirmPhase ? 'bg-brand-600 text-white' : 'bg-green-100 text-status-resolved'
          )}
        >
          {isConfirmPhase ? <CheckCircle2 className="h-3.5 w-3.5" /> : '1'}
        </span>
        Describe
      </span>
      <span className="h-px flex-1 bg-gray-200 dark:bg-gray-700" />
      <span className={classNames('flex items-center gap-1.5', isConfirmPhase && 'text-brand-700 dark:text-brand-400')}>
        <span
          className={classNames(
            'flex h-5 w-5 items-center justify-center rounded-full text-[11px]',
            isConfirmPhase ? 'bg-brand-600 text-white' : 'bg-gray-200 text-gray-500 dark:bg-gray-700 dark:text-gray-400'
          )}
        >
          2
        </span>
        Confirm AI Analysis
      </span>
    </div>
  )
}

function ConfirmAnalysis({
  analysis,
  onChange,
  onBack,
  onSubmit,
  isSubmitting,
  error,
}: {
  analysis: AIAnalysis
  onChange: (a: AIAnalysis) => void
  onBack: () => void
  onSubmit: () => void
  isSubmitting: boolean
  error?: string | null
}) {
  return (
    <div className="space-y-5">
      <div className="flex items-start gap-3 rounded-xl2 border border-brand-100 bg-brand-50 p-4 dark:border-brand-800/60 dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30">
        <Sparkles className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" />
        <div>
          <div className="flex items-center gap-2">
            <p className="text-sm font-semibold text-brand-800 dark:text-brand-200">AI analysis complete</p>
            {analysis.isDemo && (
              <span className="badge bg-white text-brand-700 ring-1 ring-inset ring-brand-200 dark:bg-gray-900/70 dark:text-brand-300 dark:backdrop-blur-md">
                DEMO AI
              </span>
            )}
          </div>
          <p className="mt-1 text-sm text-brand-700 dark:text-brand-300">
            Review and adjust the details below before submitting.
          </p>
        </div>
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Category</label>
        <input
          className="input"
          value={analysis.category}
          onChange={(e) => onChange({ ...analysis, category: e.target.value })}
        />
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Priority</label>
        <select
          className="input"
          value={analysis.priority}
          onChange={(e) => onChange({ ...analysis, priority: e.target.value as Priority })}
        >
          {Object.values(Priority).map((p) => (
            <option key={p} value={p}>
              {p[0].toUpperCase() + p.slice(1)}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Department</label>
        <input
          className="input"
          value={analysis.department}
          onChange={(e) => onChange({ ...analysis, department: e.target.value })}
        />
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">AI summary</label>
        <textarea
          rows={3}
          className="input resize-none"
          value={analysis.summary}
          onChange={(e) => onChange({ ...analysis, summary: e.target.value })}
        />
      </div>

      {error && (
        <p className="rounded-xl2 border border-status-critical/20 bg-red-50 p-3 text-sm text-status-critical dark:bg-red-950/30">
          {error}
        </p>
      )}

      <div className="flex gap-3">
        <button type="button" onClick={onBack} className="btn-secondary flex-1" disabled={isSubmitting}>
          Back
        </button>
        <button type="button" onClick={onSubmit} className="btn-primary flex-1" disabled={isSubmitting}>
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" /> Submitting…
            </>
          ) : (
            <>
              <Camera className="h-4 w-4" /> Submit Report
            </>
          )}
        </button>
      </div>
    </div>
  )
}
