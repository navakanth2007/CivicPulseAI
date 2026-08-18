import { Link } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'

export default function NotAuthorized() {
  const { user } = useAuth()
  const homePath = user?.role === 'admin' ? '/admin' : user?.role === 'officer' ? '/officer' : '/citizen'

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-gray-50 dark:bg-white/5 px-4 text-center">
      <span className="dark:flex dark:h-16 dark:w-16 dark:items-center dark:justify-center dark:rounded-full dark:bg-gradient-to-br dark:from-red-950/40 dark:via-gray-900/60 dark:to-orange-950/20">
        <ShieldAlert className="h-10 w-10 text-status-critical" />
      </span>
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Not authorized</h1>
      <p className="max-w-sm text-sm text-gray-500 dark:text-gray-400">
        Your account doesn't have access to this area of CivicPulse AI.
      </p>
      <Link to={homePath} className="btn-primary">
        Back to my dashboard
      </Link>
    </div>
  )
}
