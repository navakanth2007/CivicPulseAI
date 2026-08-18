import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, CheckCircle2, Clock3, FolderOpen, Gauge, Inbox } from 'lucide-react'
import { useAdminDashboard } from '@/hooks/useDashboard'
import { useComplaints } from '@/hooks/useComplaints'
import { StatCard } from '@/components/StatCard'
import { MapView } from '@/components/MapView'
import { LoadingState } from '@/components/QueryState'
import { CATEGORICAL, CHART_INK, STATUS } from '@/utils/chartColors'

// Dark-mode-aware chart ink: the shared CHART_INK palette in chartColors.ts is
// tuned for a light page background and goes nearly invisible (or overly
// glaring) against the dark-mode gray-950 page. Watch the `dark` class on
// <html> (toggled by ThemeContext) so charts stay legible in both themes.
const DARK_CHART_INK = {
  gridline: 'rgba(255,255,255,0.08)',
  axis: 'rgba(255,255,255,0.2)',
  muted: '#9ca3af',
  secondary: '#d1d5db',
}

function useIsDarkMode() {
  const [isDark, setIsDark] = useState(
    () => typeof document !== 'undefined' && document.documentElement.classList.contains('dark')
  )
  useEffect(() => {
    const root = document.documentElement
    const observer = new MutationObserver(() => setIsDark(root.classList.contains('dark')))
    observer.observe(root, { attributes: true, attributeFilter: ['class'] })
    return () => observer.disconnect()
  }, [])
  return isDark
}

export default function CommandCenter() {
  const { data: stats, isLoading } = useAdminDashboard()
  const { data: complaints } = useComplaints()
  const isDark = useIsDarkMode()
  const chartInk = isDark ? DARK_CHART_INK : CHART_INK
  const tooltipStyle = isDark
    ? { borderRadius: 12, border: '1px solid rgba(255,255,255,0.12)', fontSize: 12, backgroundColor: '#111827', color: '#f3f4f6' }
    : { borderRadius: 12, border: '1px solid #eee', fontSize: 12 }
  const tooltipLabelStyle = isDark ? { color: '#f3f4f6' } : undefined
  const tooltipCursor = isDark ? { fill: 'rgba(255,255,255,0.06)' } : { fill: 'rgba(0,0,0,0.03)' }

  const hotspotMarkers = (complaints ?? [])
    .filter((c) => c.location)
    .map((c) => ({
      id: c.id,
      lat: c.location!.lat,
      lng: c.location!.lng,
      popup: (
        <div className="text-xs">
          <p className="font-semibold">{c.title}</p>
          <p className="text-gray-500 dark:text-gray-400">{c.category}</p>
        </div>
      ),
    }))

  return (
    <div className="space-y-6">
      <div className="rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-5 dark:-mx-1">
        {/* Gradient text is used here instead of a plain dark:text-white pairing —
            bg-clip-text + text-transparent and a solid text color both target the
            `color` property, and combining them risks the solid color winning and
            silently hiding the gradient. The gradient itself is well-lit
            (brand-300 to teal-400) so contrast on the dark background stays high. */}
        <h1 className="text-2xl font-bold text-gray-900 dark:bg-gradient-to-r dark:from-brand-300 dark:to-teal-400 dark:bg-clip-text dark:text-transparent">
          Civic Intelligence
        </h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          A live command center for citizen reports across the city.
        </p>
      </div>

      {isLoading ? (
        <LoadingState label="Loading city-wide metrics…" />
      ) : (
        <div className="grid grid-cols-2 gap-3 rounded-2xl sm:grid-cols-3 lg:grid-cols-6 dark:bg-gradient-to-br dark:from-brand-950/30 dark:via-gray-900/40 dark:to-blue-950/20 dark:p-4">
          <StatCard label="Total" value={stats?.total ?? 0} icon={Inbox} tone="default" />
          <StatCard label="Open" value={stats?.open ?? 0} icon={FolderOpen} tone="brand" />
          <StatCard label="Critical" value={stats?.critical ?? 0} icon={AlertTriangle} tone="critical" />
          <StatCard label="In Progress" value={stats?.inProgress ?? 0} icon={Clock3} tone="medium" />
          <StatCard label="Resolved" value={stats?.resolved ?? 0} icon={CheckCircle2} tone="success" />
          <StatCard label="SLA Risk" value={stats?.slaRisk ?? 0} icon={Gauge} tone="high" />
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">Complaints by Category</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={stats?.byCategory ?? []} barCategoryGap="30%">
              <CartesianGrid vertical={false} stroke={chartInk.gridline} />
              <XAxis
                dataKey="category"
                tick={{ fontSize: 12, fill: chartInk.muted }}
                tickLine={false}
                axisLine={{ stroke: chartInk.axis }}
              />
              <YAxis tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={false} width={32} />
              <Tooltip
                contentStyle={tooltipStyle}
                labelStyle={tooltipLabelStyle}
                cursor={tooltipCursor}
              />
              <Bar dataKey="count" name="Complaints" fill={CATEGORICAL[0]} radius={[4, 4, 0, 0]} maxBarSize={40} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">Resolution Trend (7 days)</h2>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={stats?.resolutionTrend ?? []}>
              <CartesianGrid vertical={false} stroke={chartInk.gridline} />
              <XAxis dataKey="date" tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={{ stroke: chartInk.axis }} />
              <YAxis tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={false} width={32} />
              <Tooltip contentStyle={tooltipStyle} labelStyle={tooltipLabelStyle} />
              <Legend wrapperStyle={{ fontSize: 12, color: isDark ? '#d1d5db' : undefined }} />
              <Line type="monotone" dataKey="reported" name="Reported" stroke={CATEGORICAL[0]} strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="resolved" name="Resolved" stroke={STATUS.good} strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">Issue Hotspots</h2>
        <MapView center={[12.9583, 77.6013]} zoom={12} markers={hotspotMarkers} height={340} />
      </div>
    </div>
  )
}
