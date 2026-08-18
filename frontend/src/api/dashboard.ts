import { apiClient } from './client'
import type {
  DashboardStatsAdmin,
  DashboardStatsCitizen,
  DashboardStatsOfficer,
  Department,
  Ward,
  Category,
} from '@/types'

export async function getCitizenDashboard(): Promise<DashboardStatsCitizen> {
  const { data } = await apiClient.get('/dashboard/citizen')
  return data
}

export async function getOfficerDashboard(): Promise<DashboardStatsOfficer> {
  const { data } = await apiClient.get('/dashboard/officer')
  return data
}

export async function getAdminDashboard(): Promise<DashboardStatsAdmin> {
  const { data } = await apiClient.get('/dashboard/admin')
  return data
}

export async function listDepartments(): Promise<Department[]> {
  const { data } = await apiClient.get('/departments')
  return data
}

export interface CreateDepartmentPayload {
  name: string
  code: string
  description?: string
  keywords?: string[]
  defaultSlaHours?: number
}

interface BackendDepartment {
  id: string
  name: string
  code: string
  description?: string | null
  keywords: string[]
  default_sla_hours: number
}

function toDepartment(d: BackendDepartment): Department {
  return {
    id: d.id,
    name: d.name,
    code: d.code,
    description: d.description ?? undefined,
    defaultSlaHours: d.default_sla_hours,
  }
}

export async function createDepartment(payload: CreateDepartmentPayload): Promise<Department> {
  const { data } = await apiClient.post<BackendDepartment>('/departments', {
    name: payload.name,
    code: payload.code,
    description: payload.description || undefined,
    keywords: payload.keywords ?? [],
    default_sla_hours: payload.defaultSlaHours ?? 72,
  })
  return toDepartment(data)
}

export async function listWards(): Promise<Ward[]> {
  const { data } = await apiClient.get('/wards')
  return data
}

export async function listCategories(): Promise<Category[]> {
  const { data } = await apiClient.get('/categories')
  return data
}

export interface SLAPolicy {
  id: string
  category: string
  priority: string
  responseHours: number
  resolutionHours: number
}

export async function listSLAPolicies(): Promise<SLAPolicy[]> {
  const { data } = await apiClient.get('/sla/policies')
  return data
}

export async function listAtRiskSLA(): Promise<{ complaintId: string; title: string; remainingSeconds: number }[]> {
  const { data } = await apiClient.get('/sla/at-risk')
  return data
}
