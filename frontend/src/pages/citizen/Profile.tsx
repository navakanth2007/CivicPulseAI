import { useNavigate } from 'react-router-dom'
import { Bell, LogOut, MapPin, Mail } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'
import { useNotifications } from '@/hooks/useNotifications'
import { formatRelativeTime } from '@/utils/format'

export default function Profile() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { data: notifications } = useNotifications()

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div className="card flex items-center gap-4 dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-brand-100 text-xl font-bold text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
          {user?.name?.[0] ?? 'C'}
        </div>
        <div className="min-w-0">
          <p className="truncate text-base font-semibold text-gray-900 dark:text-white">{user?.name}</p>
          <p className="flex items-center gap-1 truncate text-sm text-gray-500 dark:text-gray-300">
            <Mail className="h-3.5 w-3.5" /> {user?.email}
          </p>
          {user?.wardId && (
            <p className="mt-0.5 flex items-center gap-1 text-xs text-gray-400 dark:text-gray-500">
              <MapPin className="h-3 w-3" /> Ward: {user.wardId}
            </p>
          )}
        </div>
      </div>

      <section>
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-gray-800 dark:text-gray-100">
          <Bell className="h-4 w-4 text-brand-600" /> Notifications
        </h2>
        <div className="space-y-2">
          {(notifications ?? []).map((n) => (
            <div key={n.id} className="card flex items-start gap-3">
              <span
                className={`mt-1 h-2 w-2 shrink-0 rounded-full ${n.read ? 'bg-gray-200 dark:bg-gray-700' : 'bg-brand-500'}`}
              />
              <div className="min-w-0">
                <p className="text-sm font-medium text-gray-900 dark:text-white">{n.title}</p>
                <p className="text-sm text-gray-500 dark:text-gray-300">{n.body}</p>
                <p className="mt-0.5 text-xs text-gray-400 dark:text-gray-500">{formatRelativeTime(n.createdAt)}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <button
        onClick={() => {
          logout()
          navigate('/login')
        }}
        className="btn-secondary w-full text-status-critical hover:bg-red-50 dark:hover:bg-red-950/30"
      >
        <LogOut className="h-4 w-4" /> Log out
      </button>
    </div>
  )
}
