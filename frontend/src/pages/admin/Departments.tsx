import { useState, type FormEvent } from 'react'
import { Building2, Clock3, FolderPlus, Gauge, Plus, X } from 'lucide-react'
import { useCreateDepartment, useDepartments } from '@/hooks/useDashboard'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { ApiError } from '@/api'
import { classNames } from '@/utils/format'

const emptyForm = {
  name: '',
  code: '',
  description: '',
  defaultSlaHours: '72',
}

export default function Departments() {
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [formError, setFormError] = useState<string | null>(null)

  const { data: departments, isLoading, isError, refetch } = useDepartments()
  const createDepartment = useCreateDepartment()

  function updateField<K extends keyof typeof emptyForm>(key: K, value: (typeof emptyForm)[K]) {
    setForm((f) => ({ ...f, [key]: value }))
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setFormError(null)
    if (!form.name.trim() || !form.code.trim()) {
      setFormError('Name and code are required.')
      return
    }
    try {
      await createDepartment.mutateAsync({
        name: form.name.trim(),
        code: form.code.trim(),
        description: form.description.trim() || undefined,
        defaultSlaHours: Number(form.defaultSlaHours) || 72,
      })
      setForm(emptyForm)
      setShowForm(false)
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'Failed to add department. Please try again.')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-5 dark:-mx-1">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Departments</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Manage departments and view departmental performance.
          </p>
        </div>
        <button
          type="button"
          className="btn-primary"
          onClick={() => {
            setFormError(null)
            setShowForm((v) => !v)
          }}
        >
          {showForm ? <X className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
          {showForm ? 'Cancel' : 'Add Department'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="card space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Department name</label>
              <input
                className="input"
                required
                value={form.name}
                onChange={(e) => updateField('name', e.target.value)}
                placeholder="Roads & Infrastructure"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Code</label>
              <input
                className="input"
                required
                value={form.code}
                onChange={(e) => updateField('code', e.target.value.toUpperCase())}
                placeholder="ROADS"
                maxLength={30}
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">
                Description (optional)
              </label>
              <textarea
                rows={2}
                className="input resize-none"
                value={form.description}
                onChange={(e) => updateField('description', e.target.value)}
                placeholder="What this department is responsible for"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">
                Default SLA (hours)
              </label>
              <input
                type="number"
                min={1}
                className="input"
                value={form.defaultSlaHours}
                onChange={(e) => updateField('defaultSlaHours', e.target.value)}
              />
            </div>
          </div>

          {formError && <p className="text-sm text-status-critical">{formError}</p>}

          <button type="submit" disabled={createDepartment.isPending} className="btn-primary">
            <FolderPlus className="h-4 w-4" />
            {createDepartment.isPending ? 'Adding…' : 'Add Department'}
          </button>
        </form>
      )}

      {isLoading && <LoadingState label="Loading departments…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}
      {departments && departments.length === 0 && (
        <EmptyState title="No departments configured" description="Add your first department to start routing complaints." />
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {(departments ?? []).map((d) => {
          const slaTone =
            (d.slaPerformancePct ?? 0) >= 85 ? 'text-status-resolved' : (d.slaPerformancePct ?? 0) >= 70 ? 'text-status-medium' : 'text-status-critical'
          return (
            <div key={d.id} className="card">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-950/40 dark:text-brand-300">
                  <Building2 className="h-5 w-5" />
                </span>
                <div>
                  <p className="text-sm font-semibold text-gray-900 dark:text-white">{d.name}</p>
                  {d.code && <p className="text-xs text-gray-400 dark:text-gray-500">{d.code}</p>}
                </div>
              </div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div>
                  <p className="flex items-center gap-1 text-xs text-gray-400 dark:text-gray-500">
                    <Gauge className="h-3 w-3" /> Open
                  </p>
                  <p className="mt-0.5 text-lg font-bold text-gray-900 dark:text-white">{d.openCount ?? '—'}</p>
                </div>
                <div>
                  <p className="flex items-center gap-1 text-xs text-gray-400 dark:text-gray-500">
                    <Clock3 className="h-3 w-3" /> Avg. Resolution
                  </p>
                  <p className="mt-0.5 text-lg font-bold text-gray-900 dark:text-white">{d.avgResolutionHours ?? '—'}h</p>
                </div>
              </div>
              <div className="mt-4">
                <div className="flex items-center justify-between text-xs text-gray-400 dark:text-gray-500">
                  <span>SLA Performance</span>
                  <span className={classNames('font-semibold', slaTone)}>{d.slaPerformancePct ?? 0}%</span>
                </div>
                <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-gray-100 dark:bg-white/10">
                  <div
                    className={classNames(
                      'h-full rounded-full',
                      (d.slaPerformancePct ?? 0) >= 85 ? 'bg-status-resolved' : (d.slaPerformancePct ?? 0) >= 70 ? 'bg-status-medium' : 'bg-status-critical'
                    )}
                    style={{ width: `${d.slaPerformancePct ?? 0}%` }}
                  />
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
