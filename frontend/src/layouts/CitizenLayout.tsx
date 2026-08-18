import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Home, ListChecks, MessageCircleMore, Plus, User, LogOut } from 'lucide-react'
import { Logo } from '@/components/Logo'
import { ThemeToggle } from '@/components/ThemeToggle'
import { useAuth } from '@/contexts/AuthContext'
import { classNames } from '@/utils/format'

const NAV_ITEMS = [
  { to: '/citizen', label: 'Home', icon: Home, end: true },
  { to: '/citizen/my-reports', label: 'My Reports', icon: ListChecks },
  { to: '/citizen/civicai', label: 'CivicAI', icon: MessageCircleMore },
]

export function CitizenLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-gray-50 pb-20 dark:bg-gray-950 md:pb-0">
      {/* Desktop top nav */}
      <header className="sticky top-0 z-20 hidden border-b border-gray-100 bg-white/90 backdrop-blur dark:border-white/10 dark:bg-gray-900/70 dark:backdrop-blur-md md:block">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
          <Logo />
          <nav className="flex items-center gap-1">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  classNames(
                    'rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-brand-50 text-brand-700 dark:bg-brand-950/50 dark:text-brand-300'
                      : 'text-gray-600 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800'
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
            <NavLink to="/citizen/report" className="btn-primary ml-2 !py-2">
              <Plus className="h-4 w-4" /> Report an Issue
            </NavLink>
          </nav>
          <div className="flex items-center gap-1">
            <span className="mr-2 text-sm text-gray-500 dark:text-gray-400">{user?.name}</span>
            <ThemeToggle />
            <button
              onClick={() => {
                logout()
                navigate('/login')
              }}
              className="btn-ghost gap-1.5"
              aria-label="Log out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Mobile top bar */}
      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-gray-100 bg-white/90 px-4 py-3 backdrop-blur dark:border-white/10 dark:bg-gray-900/70 dark:backdrop-blur-md md:hidden">
        <Logo size="sm" />
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <NavLink to="/citizen/profile" aria-label="Profile">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-100 text-sm font-semibold text-brand-700 dark:bg-brand-950/50 dark:text-brand-300">
              {user?.name?.[0] ?? 'C'}
            </div>
          </NavLink>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-5 md:px-6 md:py-8">
        <Outlet />
      </main>

      {/* Mobile bottom nav */}
      <nav
        className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-around border-t border-gray-100 bg-white/95 px-2 pb-[env(safe-area-inset-bottom)] pt-1.5 backdrop-blur dark:border-white/10 dark:bg-gray-900/80 dark:backdrop-blur-md md:hidden"
        aria-label="Primary"
      >
        <BottomNavLink to="/citizen" end icon={Home} label="Home" />
        <BottomNavLink to="/citizen/my-reports" icon={ListChecks} label="My Reports" />
        <NavLink
          to="/citizen/report"
          className="flex flex-col items-center gap-1 rounded-full"
          aria-label="Report an issue"
        >
          <span className="-mt-6 flex h-14 w-14 items-center justify-center rounded-full bg-brand-600 text-white shadow-card ring-4 ring-white transition-transform active:scale-95 dark:ring-gray-950">
            <Plus className="h-6 w-6" />
          </span>
          <span className="text-[11px] font-medium text-brand-700 dark:text-brand-400">Report</span>
        </NavLink>
        <BottomNavLink to="/citizen/civicai" icon={MessageCircleMore} label="CivicAI" />
        <BottomNavLink to="/citizen/profile" icon={User} label="Profile" />
      </nav>
    </div>
  )
}

function BottomNavLink({
  to,
  icon: Icon,
  label,
  end,
}: {
  to: string
  icon: typeof Home
  label: string
  end?: boolean
}) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        classNames(
          'flex min-w-[56px] flex-col items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-medium transition-colors',
          isActive ? 'text-brand-700 dark:text-brand-400' : 'text-gray-500 dark:text-gray-400'
        )
      }
    >
      {({ isActive }) => (
        <>
          <Icon className={classNames('h-5 w-5', isActive && 'fill-brand-100')} />
          {label}
        </>
      )}
    </NavLink>
  )
}
