import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useAdminDashboard } from '@/hooks/useDashboard'
import { LoadingState } from '@/components/QueryState'
import { CATEGORICAL, CHART_INK, STATUS } from '@/utils/chartColors'

// Dark-mode-aware chart ink: CHART_INK in chartColors.ts is tuned for a light
// page background and reads poorly against the dark-mode gray-950 page.
// Watch the `dark` class on <html> (toggled by ThemeContext) to switch it.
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

export default function Analytics() {
  const { data: stats, isLoading } = useAdminDashboard()
  const isDark = useIsDarkMode()
  const chartInk = isDark ? DARK_CHART_INK : CHART_INK
  const tooltipStyle = isDark
    ? { borderRadius: 12, border: '1px solid rgba(255,255,255,0.12)', fontSize: 12, backgroundColor: '#111827', color: '#f3f4f6' }
    : { borderRadius: 12, border: '1px solid #eee', fontSize: 12 }
  const tooltipLabelStyle = isDark ? { color: '#f3f4f6' } : undefined
  const tooltipCursor = isDark ? { fill: 'rgba(255,255,255,0.06)' } : { fill: 'rgba(0,0,0,0.03)' }

  if (isLoading) return <LoadingState label="Loading analytics…" />

  return (
    <div className="space-y-6">
      <div className="rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-5 dark:-mx-1">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Analytics</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">Deeper trends across SLA performance and departments.</p>
      </div>

      <div className="card">
        <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">SLA Performance Trend</h2>
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={stats?.slaTrend ?? []}>
            <CartesianGrid vertical={false} stroke={chartInk.gridline} />
            <XAxis dataKey="date" tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={{ stroke: chartInk.axis }} />
            <YAxis
              tick={{ fontSize: 12, fill: chartInk.muted }}
              tickLine={false}
              axisLine={false}
              width={36}
              unit="%"
            />
            <Tooltip contentStyle={tooltipStyle} labelStyle={tooltipLabelStyle} />
            <Legend wrapperStyle={{ fontSize: 12, color: isDark ? '#d1d5db' : undefined }} />
            <Line type="monotone" dataKey="onTime" name="On-Time %" stroke={STATUS.good} strokeWidth={2} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="breached" name="Breached %" stroke={STATUS.critical} strokeWidth={2} dot={{ r: 3 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">Department Comparison — Avg. Resolution (hrs)</h2>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={stats?.departmentComparison ?? []} barCategoryGap="30%">
            <CartesianGrid vertical={false} stroke={chartInk.gridline} />
            <XAxis dataKey="department" tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={{ stroke: chartInk.axis }} />
            <YAxis tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={false} width={32} />
            <Tooltip
              contentStyle={tooltipStyle}
              labelStyle={tooltipLabelStyle}
              cursor={tooltipCursor}
            />
            <Bar dataKey="avgHours" name="Avg. Hours" radius={[4, 4, 0, 0]} maxBarSize={40}>
              {(stats?.departmentComparison ?? []).map((_, i) => (
                <Cell key={i} fill={CATEGORICAL[i % CATEGORICAL.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <h2 className="mb-4 text-sm font-semibold text-gray-800 dark:text-gray-100">Department Comparison — SLA %</h2>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={stats?.departmentComparison ?? []} barCategoryGap="30%">
            <CartesianGrid vertical={false} stroke={chartInk.gridline} />
            <XAxis dataKey="department" tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={{ stroke: chartInk.axis }} />
            <YAxis tick={{ fontSize: 12, fill: chartInk.muted }} tickLine={false} axisLine={false} width={32} unit="%" />
            <Tooltip
              contentStyle={tooltipStyle}
              labelStyle={tooltipLabelStyle}
              cursor={tooltipCursor}
            />
            <Bar dataKey="slaPct" name="SLA %" fill={CATEGORICAL[2]} radius={[4, 4, 0, 0]} maxBarSize={40} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
