import { apiClient } from './client'
import type { Complaint, ComplaintStatus } from '@/types'

export interface OfficerRecord {
  id: string
  userId: string
  departmentId: string
  wardId?: string
  designation?: string
  isAvailable: boolean
  maxActiveComplaints: number
  name: string
  email: string
  departmentName?: string
  wardName?: string
}

interface BackendOfficer {
  id: string
  user_id: string
  department_id: string
  ward_id?: string | null
  designation?: string | null
  is_available: boolean
  max_active_complaints: number
  full_name: string
  email: string
  department_name?: string | null
  ward_name?: string | null
}

function toOfficerRecord(o: BackendOfficer): OfficerRecord {
  return {
    id: o.id,
    userId: o.user_id,
    departmentId: o.department_id,
    wardId: o.ward_id ?? undefined,
    designation: o.designation ?? undefined,
    isAvailable: o.is_available,
    maxActiveComplaints: o.max_active_complaints,
    name: o.full_name,
    email: o.email,
    departmentName: o.department_name ?? undefined,
    wardName: o.ward_name ?? undefined,
  }
}

export interface CreateOfficerPayload {
  email: string
  fullName: string
  phone?: string
  departmentId: string
  wardId?: string
  designation?: string
  maxActiveComplaints?: number
}

export async function listOfficers(departmentId?: string): Promise<OfficerRecord[]> {
  const { data } = await apiClient.get<BackendOfficer[]>('/officers', {
    params: departmentId ? { department_id: departmentId } : undefined,
  })
  return data.map(toOfficerRecord)
}

export async function createOfficer(payload: CreateOfficerPayload): Promise<OfficerRecord> {
  const { data } = await apiClient.post<BackendOfficer>('/officers', {
    email: payload.email,
    full_name: payload.fullName,
    phone: payload.phone || undefined,
    department_id: payload.departmentId,
    ward_id: payload.wardId || undefined,
    designation: payload.designation || undefined,
    max_active_complaints: payload.maxActiveComplaints ?? 15,
  })
  return toOfficerRecord(data)
}

export interface OfficerComplaintListParams {
  status?: string
  page?: number
  pageSize?: number
}

export async function listOfficerComplaints(
  params: OfficerComplaintListParams = {}
): Promise<Complaint[]> {
  const { data } = await apiClient.get('/officer/complaints', { params })
  return data
}

export async function updateOfficerComplaintStatus(
  id: string,
  status: ComplaintStatus,
  note?: string
): Promise<Complaint> {
  const { data } = await apiClient.patch(`/officer/complaints/${id}/status`, {
    status,
    note,
  })
  return data
}

export async function uploadResolutionEvidence(
  id: string,
  file: File,
  kind: 'before' | 'after'
): Promise<{ url: string }> {
  const form = new FormData()
  form.append('file', file)
  form.append('kind', kind)
  const { data } = await apiClient.post(
    `/officer/complaints/${id}/resolution-evidence`,
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  )
  return data
}

export async function resolveComplaint(
  id: string,
  note?: string
): Promise<Complaint> {
  const { data } = await apiClient.post(`/officer/complaints/${id}/resolve`, { note })
  return data
}
