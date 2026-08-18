import { Link } from 'react-router-dom'
import { AlertTriangle, CheckCircle2, Clock3, MapPinned, MessageCircleMore, Plus, Search } from 'lucide-react'
import { useAuth } from '@/contexts/AuthContext'
import { useCitizenDashboard } from '@/hooks/useDashboard'
import { StatCard } from '@/components/StatCard'
import { LoadingState } from '@/components/QueryState'

export default function Home() {
  const { user } = useAuth()
  const { data: stats, isLoading } = useCitizenDashboard()
  const firstName = user?.name?.split(' ')[0] ?? 'there'

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:bg-gradient-to-r dark:from-brand-300 dark:to-teal-400 dark:bg-clip-text dark:text-transparent">Good morning, {firstName} 👋</h1>
        <p className="mt-1 text-gray-500 dark:text-gray-300">How can we improve your community?</p>
      </div>

      {/* Primary CTA styled like a search bar */}
      <Link
        to="/citizen/report"
        className="group flex items-center gap-3 rounded-xl2 border border-brand-100 bg-gradient-to-r from-brand-600 to-brand-500 px-5 py-4 text-white shadow-card transition-transform active:scale-[0.99]"
      >
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/15">
          <Plus className="h-5 w-5" />
        </span>
        <span className="flex-1 text-left">
          <span className="block text-sm font-semibold">Report an Issue</span>
          <span className="block text-xs text-brand-50/90">
            Describe the problem — our AI handles the rest
          </span>
        </span>
        <Search className="h-4 w-4 shrink-0 text-white/70 transition-transform group-hover:translate-x-0.5" />
      </Link>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <Link to="/citizen/my-reports" className="card flex items-center gap-3 transition-shadow hover:shadow-card">
          <Clock3 className="h-5 w-5 text-brand-600" />
          <span className="text-sm font-medium text-gray-700 dark:text-gray-200">My Reports</span>
        </Link>
        <Link to="/citizen/nearby" className="card flex items-center gap-3 transition-shadow hover:shadow-card">
          <MapPinned className="h-5 w-5 text-brand-600" />
          <span className="text-sm font-medium text-gray-700 dark:text-gray-200">Nearby Issues</span>
        </Link>
        <Link to="/citizen/civicai" className="card flex items-center gap-3 transition-shadow hover:shadow-card">
          <MessageCircleMore className="h-5 w-5 text-brand-600" />
          <span className="text-sm font-medium text-gray-700 dark:text-gray-200">Ask CivicAI</span>
        </Link>
      </div>

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-400 dark:text-gray-500">
            Your neighborhood right now
          </h2>
        </div>

        {isLoading ? (
          <LoadingState label="Loading neighborhood stats…" />
        ) : (
          <>
            <p className="mb-3 text-sm text-gray-500 dark:text-gray-300">
              <span className="font-semibold text-gray-900 dark:text-white">{stats?.nearbyCount} issues</span> near you
              — {stats?.critical} Critical / {stats?.inProgress} In Progress / {stats?.resolved} Resolved
            </p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <StatCard label="Critical" value={stats?.critical ?? 0} icon={AlertTriangle} tone="critical" />
              <StatCard label="In Progress" value={stats?.inProgress ?? 0} icon={Clock3} tone="medium" />
              <StatCard label="Resolved" value={stats?.resolved ?? 0} icon={CheckCircle2} tone="success" />
            </div>
          </>
        )}
      </section>
    </div>
  )
}
