import type { LucideIcon } from 'lucide-react'
import { classNames } from '@/utils/format'

interface StatCardProps {
  label: string
  value: string | number
  icon?: LucideIcon
  tone?: 'default' | 'critical' | 'high' | 'medium' | 'success' | 'brand'
  className?: string
}

const TONE_STYLES: Record<NonNullable<StatCardProps['tone']>, string> = {
  default: 'bg-gray-50 text-gray-700 dark:bg-gray-800 dark:text-gray-300',
  critical: 'bg-red-50 text-status-critical dark:bg-red-950/40',
  high: 'bg-orange-50 text-status-high dark:bg-orange-950/40',
  medium: 'bg-amber-50 text-status-medium dark:bg-amber-950/40',
  success: 'bg-green-50 text-status-resolved dark:bg-green-950/40',
  brand: 'bg-brand-50 text-brand-700 dark:bg-brand-950/50 dark:text-brand-300',
}

export function StatCard({ label, value, icon: Icon, tone = 'default', className }: StatCardProps) {
  return (
    <div className={classNames('card flex items-center gap-4', className)}>
      {Icon && (
        <div className={classNames('flex h-11 w-11 shrink-0 items-center justify-center rounded-xl', TONE_STYLES[tone])}>
          <Icon className="h-5 w-5" />
        </div>
      )}
      <div className="min-w-0">
        <p className="text-2xl font-bold leading-none text-gray-900 dark:text-white">{value}</p>
        <p className="mt-1 truncate text-sm text-gray-500 dark:text-gray-400">{label}</p>
      </div>
    </div>
  )
}
