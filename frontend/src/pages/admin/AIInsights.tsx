import { Lightbulb, MapPin, Sparkles } from 'lucide-react'
import { useInsights } from '@/hooks/useCivicAI'
import { EmptyState, ErrorState, LoadingState } from '@/components/QueryState'
import { PriorityBadge } from '@/components/StatusBadge'
import { formatRelativeTime } from '@/utils/format'

export default function AIInsights() {
  const { data: insights, isLoading, isError, refetch } = useInsights()

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">AI Insights</h1>
          <span className="badge bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-200 dark:bg-brand-950/40 dark:text-brand-300 dark:ring-brand-900">
            <Sparkles className="h-3 w-3" /> Beta
          </span>
        </div>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Patterns and recommendations surfaced automatically from citizen reports. This feed
          will be powered live by <code className="rounded bg-gray-100 px-1 py-0.5 text-xs dark:bg-white/10">GET /insights</code> once connected.
        </p>
      </div>

      {isLoading && <LoadingState label="Generating insights…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}
      {insights && insights.length === 0 && <EmptyState title="No insights yet" description="Check back once more reports come in." />}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {(insights ?? []).map((insight) => (
          <div
            key={insight.id}
            className="card dark:border-l-2 dark:border-l-brand-500/50"
          >
            <div className="flex items-start justify-between gap-3">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-950/40 dark:text-brand-300">
                <Lightbulb className="h-[18px] w-[18px]" />
              </span>
              <PriorityBadge priority={insight.severity} />
            </div>
            <p className="mt-3 text-sm font-semibold leading-snug text-gray-900 dark:text-white">{insight.title}</p>
            <p className="mt-2 rounded-lg bg-gray-50 p-3 text-sm text-gray-600 dark:bg-white/5 dark:text-gray-300">
              <span className="font-semibold text-gray-700 dark:text-gray-200">Recommendation: </span>
              {insight.recommendation}
            </p>
            <div className="mt-3 flex items-center justify-between text-xs text-gray-400 dark:text-gray-500">
              {insight.ward && (
                <span className="flex items-center gap-1">
                  <MapPin className="h-3 w-3" /> {insight.ward}
                </span>
              )}
              <span>{formatRelativeTime(insight.createdAt)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
