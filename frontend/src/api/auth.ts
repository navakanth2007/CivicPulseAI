import { apiClient } from './client'
import type { Role, User } from '@/types'

export interface MagicLinkRequestPayload {
  email: string
}

export interface MagicLinkRequestResponse {
  email: string
  expires_in_minutes: number
  code?: string | null // only ever populated when the backend has no SMTP configured
}

export interface MagicLinkVerifyPayload {
  email: string
  code: string
}

// Raw shape returned by the backend (UserOut) -- distinct from the
// frontend's own `User` type, which uses different field names/shape
// (name vs full_name, a single role vs a roles[] array).
interface BackendUser {
  id: string
  email: string
  full_name: string
  phone?: string | null
  roles: string[]
  created_at: string
}

interface BackendTokenOut {
  access_token: string
  token_type: string
  user: BackendUser
}

export interface MagicLinkVerifyResponse {
  token: string
  user: User
}

// Backend roles are super_admin/government_admin/department_manager/field_officer/citizen;
// collapse to the frontend's 3-way Role, highest privilege first.
const BACKEND_ROLE_TO_FRONTEND: Record<string, Role> = {
  super_admin: 'admin',
  government_admin: 'admin',
  department_manager: 'officer',
  field_officer: 'officer',
  citizen: 'citizen',
}
const ROLE_RANK: Record<Role, number> = { admin: 2, officer: 1, citizen: 0 }

function toFrontendUser(backendUser: BackendUser): User {
  const roles = backendUser.roles ?? []
  const role: Role = roles
    .map((backendRole) => BACKEND_ROLE_TO_FRONTEND[backendRole] ?? 'citizen')
    .reduce((best, current) => (ROLE_RANK[current] > ROLE_RANK[best] ? current : best), 'citizen' as Role)

  return {
    id: backendUser.id,
    name: backendUser.full_name,
    email: backendUser.email,
    role,
    phone: backendUser.phone ?? undefined,
    createdAt: backendUser.created_at,
  }
}

function toFrontendToken(data: BackendTokenOut): MagicLinkVerifyResponse {
  return { token: data.access_token, user: toFrontendUser(data.user) }
}

export async function requestMagicLink(
  payload: MagicLinkRequestPayload
): Promise<MagicLinkRequestResponse> {
  const { data } = await apiClient.post('/auth/magic-link/request', payload)
  return data
}

export async function verifyMagicLink(
  payload: MagicLinkVerifyPayload
): Promise<MagicLinkVerifyResponse> {
  const { data } = await apiClient.post<BackendTokenOut>('/auth/magic-link/verify', payload)
  return toFrontendToken(data)
}

export function getOAuthStartUrl(provider: 'google' | 'microsoft'): string {
  return `/auth/oauth/${provider}/start`
}

export async function getOAuthCallback(
  provider: 'google' | 'microsoft',
  params: Record<string, string>
): Promise<MagicLinkVerifyResponse> {
  const { data } = await apiClient.get<BackendTokenOut>(`/auth/oauth/${provider}/callback`, {
    params,
  })
  return toFrontendToken(data)
}

export async function getCurrentUser(): Promise<User> {
  const { data } = await apiClient.get<BackendUser>('/auth/me')
  return toFrontendUser(data)
}

export async function logout(): Promise<void> {
  await apiClient.post('/auth/logout')
}
