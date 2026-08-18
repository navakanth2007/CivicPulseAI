import type { ReactNode } from 'react'
import { Logo } from '@/components/Logo'
import { ThemeToggle } from '@/components/ThemeToggle'

export function AuthLayout({
  title,
  subtitle,
  children,
}: {
  title: string
  subtitle?: string
  children: ReactNode
}) {
  return (
    <div className="relative flex min-h-screen flex-col bg-gradient-to-b from-brand-50 via-white to-white dark:from-gray-950 dark:via-gray-950 dark:to-gray-950">
      <ThemeToggle className="absolute right-4 top-4" />
      <div className="flex flex-1 flex-col items-center justify-center px-4 py-10">
        <div className="mb-8">
          <Logo size="lg" />
        </div>
        <div className="w-full max-w-sm animate-fade-up rounded-xl2 border border-gray-100 bg-white p-7 shadow-card dark:border-white/10 dark:bg-gray-900/70 dark:backdrop-blur-md sm:p-8">
          <h1 className="text-center text-xl font-bold text-gray-900 dark:text-white">{title}</h1>
          {subtitle && (
            <p className="mt-2 text-center text-sm leading-relaxed text-gray-500 dark:text-gray-400">{subtitle}</p>
          )}
          <div className="mt-6">{children}</div>
        </div>
        <p className="mt-8 max-w-xs text-center text-xs text-gray-400 dark:text-gray-600">
          By continuing you agree to CivicPulse AI's civic-use terms. Report responsibly.
        </p>
      </div>
    </div>
  )
}
