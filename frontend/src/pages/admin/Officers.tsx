import { useState, type FormEvent } from 'react'
import { Plus, ShieldCheck, UserPlus, X } from 'lucide-react'
import { useCreateOfficer, useDepartments, useOfficers, useWards } from '@/hooks/useDashboard'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { ApiError } from '@/api'

const emptyForm = {
  fullName: '',
  email: '',
  phone: '',
  departmentId: '',
  wardId: '',
  designation: '',
  maxActiveComplaints: '15',
}

export default function Officers() {
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [formError, setFormError] = useState<string | null>(null)

  const { data: officers, isLoading, isError, refetch } = useOfficers()
  const { data: departments } = useDepartments()
  const { data: wards } = useWards()
  const createOfficer = useCreateOfficer()

  function updateField<K extends keyof typeof emptyForm>(key: K, value: (typeof emptyForm)[K]) {
    setForm((f) => ({ ...f, [key]: value }))
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setFormError(null)
    if (!form.fullName.trim() || !form.email.trim() || !form.departmentId) {
      setFormError('Name, email, and department are required.')
      return
    }
    try {
      await createOfficer.mutateAsync({
        fullName: form.fullName.trim(),
        email: form.email.trim(),
        phone: form.phone.trim() || undefined,
        departmentId: form.departmentId,
        wardId: form.wardId || undefined,
        designation: form.designation.trim() || undefined,
        maxActiveComplaints: Number(form.maxActiveComplaints) || 15,
      })
      setForm(emptyForm)
      setShowForm(false)
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : 'Failed to add officer. Please try again.')
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-5 dark:-mx-1">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Officers</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Field officers available for complaint assignment, by department and ward.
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
          {showForm ? 'Cancel' : 'Add Officer'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="card space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Full name</label>
              <input
                className="input"
                required
                value={form.fullName}
                onChange={(e) => updateField('fullName', e.target.value)}
                placeholder="Jane Doe"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Email</label>
              <input
                type="email"
                className="input"
                required
                value={form.email}
                onChange={(e) => updateField('email', e.target.value)}
                placeholder="jane.doe@civicpulse.gov"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Phone (optional)</label>
              <input
                className="input"
                value={form.phone}
                onChange={(e) => updateField('phone', e.target.value)}
                placeholder="555-0100"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Designation (optional)</label>
              <input
                className="input"
                value={form.designation}
                onChange={(e) => updateField('designation', e.target.value)}
                placeholder="Field Technician"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Department</label>
              <select
                className="input"
                required
                value={form.departmentId}
                onChange={(e) => updateField('departmentId', e.target.value)}
              >
                <option value="" disabled>
                  Select a department
                </option>
                {(departments ?? []).map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">Ward (optional)</label>
              <select className="input" value={form.wardId} onChange={(e) => updateField('wardId', e.target.value)}>
                <option value="">Any ward</option>
                {(wards ?? []).map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">
                Max active complaints
              </label>
              <input
                type="number"
                min={1}
                className="input"
                value={form.maxActiveComplaints}
                onChange={(e) => updateField('maxActiveComplaints', e.target.value)}
              />
            </div>
          </div>

          {formError && <p className="text-sm text-status-critical">{formError}</p>}

          <button type="submit" disabled={createOfficer.isPending} className="btn-primary">
            <UserPlus className="h-4 w-4" />
            {createOfficer.isPending ? 'Adding…' : 'Add Officer'}
          </button>
        </form>
      )}

      {isLoading && <LoadingState label="Loading officers…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}
      {officers && officers.length === 0 && (
        <EmptyState title="No officers yet" description="Add your first officer to start assigning complaints." />
      )}

      {officers && officers.length > 0 && (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100 text-left text-xs uppercase tracking-wide text-gray-400 dark:border-white/10 dark:text-gray-500">
                <th className="px-5 py-3 font-medium">Name</th>
                <th className="px-5 py-3 font-medium">Department</th>
                <th className="px-5 py-3 font-medium">Ward</th>
                <th className="px-5 py-3 font-medium">Designation</th>
                <th className="px-5 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {officers.map((o) => (
                <tr key={o.id} className="border-b border-gray-50 last:border-0 dark:border-white/5">
                  <td className="px-5 py-3">
                    <p className="font-medium text-gray-900 dark:text-white">{o.name}</p>
                    <p className="text-xs text-gray-400 dark:text-gray-500">{o.email}</p>
                  </td>
                  <td className="px-5 py-3 text-gray-600 dark:text-gray-300">{o.departmentName ?? '—'}</td>
                  <td className="px-5 py-3 text-gray-600 dark:text-gray-300">{o.wardName ?? 'Any ward'}</td>
                  <td className="px-5 py-3 text-gray-600 dark:text-gray-300">{o.designation ?? '—'}</td>
                  <td className="px-5 py-3">
                    <span
                      className={
                        o.isAvailable
                          ? 'inline-flex items-center gap-1 text-xs font-medium text-status-resolved'
                          : 'inline-flex items-center gap-1 text-xs font-medium text-gray-400'
                      }
                    >
                      <ShieldCheck className="h-3.5 w-3.5" />
                      {o.isAvailable ? 'Available' : 'Unavailable'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
