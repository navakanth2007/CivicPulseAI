import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import type { Role, User } from '@/types'
import { getAuthToken, setAuthToken } from '@/api/client'

const USER_STORAGE_KEY = 'civicpulse_user'

interface AuthContextValue {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (user: User, token: string) => void
  logout: () => void
  /** Demo-mode helper: signs in as a mock user for a given role without a live backend. */
  loginAsDemo: (role: Role) => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

const DEMO_USERS: Record<Role, User> = {
  citizen: {
    id: 'demo-citizen',
    name: 'Asha Rao',
    email: 'asha.rao@example.com',
    role: 'citizen',
    wardId: 'ward-1',
    createdAt: new Date().toISOString(),
  },
  officer: {
    id: 'demo-officer',
    name: 'R. Patel',
    email: 'r.patel@civicpulse.gov',
    role: 'officer',
    departmentId: 'dept-roads',
    createdAt: new Date().toISOString(),
  },
  admin: {
    id: 'demo-admin',
    name: 'City Admin',
    email: 'admin@civicpulse.gov',
    role: 'admin',
    createdAt: new Date().toISOString(),
  },
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const storedToken = getAuthToken()
    const storedUser = localStorage.getItem(USER_STORAGE_KEY)
    if (storedToken && storedUser) {
      try {
        setUser(JSON.parse(storedUser))
        setToken(storedToken)
      } catch {
        // ignore malformed cache
      }
    }
    setIsLoading(false)
  }, [])

  const login = useCallback((nextUser: User, nextToken: string) => {
    setAuthToken(nextToken)
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(nextUser))
    setUser(nextUser)
    setToken(nextToken)
  }, [])

  const logout = useCallback(() => {
    setAuthToken(null)
    localStorage.removeItem(USER_STORAGE_KEY)
    setUser(null)
    setToken(null)
  }, [])

  const loginAsDemo = useCallback(
    (role: Role) => {
      login(DEMO_USERS[role], `demo-token-${role}`)
    },
    [login]
  )

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(user && token),
      isLoading,
      login,
      logout,
      loginAsDemo,
    }),
    [user, token, isLoading, login, logout, loginAsDemo]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider')
  return ctx
}

export function ProtectedRoute({
  children,
  roles,
}: {
  children: ReactNode
  roles?: Role[]
}) {
  const { isAuthenticated, isLoading, user } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center text-gray-400">
        Loading…
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (roles && user && !roles.includes(user.role)) {
    return <Navigate to="/not-authorized" replace />
  }

  return <>{children}</>
}
