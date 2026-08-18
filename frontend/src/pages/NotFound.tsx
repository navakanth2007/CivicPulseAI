import { Link } from 'react-router-dom'
import { Compass } from 'lucide-react'

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-gray-50 dark:bg-white/5 px-4 text-center">
      <span className="dark:flex dark:h-16 dark:w-16 dark:items-center dark:justify-center dark:rounded-full dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30">
        <Compass className="h-10 w-10 text-brand-300" />
      </span>
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Page not found</h1>
      <p className="max-w-sm text-sm text-gray-500 dark:text-gray-400">
        The page you're looking for doesn't exist or may have moved.
      </p>
      <Link to="/" className="btn-primary">
        Back to home
      </Link>
    </div>
  )
}
