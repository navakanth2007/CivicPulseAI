import { apiClient } from './client'
import { ComplaintStatus } from '@/types'
import type {
  Complaint,
  ComplaintFeedback,
  DuplicateMatch,
  Priority,
  SLAInstance,
  TimelineEvent,
} from '@/types'

export interface CreateComplaintPayload {
  title: string
  description: string
  wardId?: string
  categoryId?: string
  locationLat?: number
  locationLng?: number
  locationAddress?: string
}

export interface CreateComplaintResult {
  complaint: Complaint
  aiAnalysisApplied: boolean
  duplicateWarning: boolean
  duplicateCount: number
  autoAssigned: boolean
}

export interface ComplaintListParams {
  status?: string
  priority?: string
  departmentId?: string
  wardId?: string
  categoryId?: string
  // Citizens/officers/managers/admins are already scoped server-side by
  // role (see build_visible_complaints_query) -- this flag exists only so
  // call sites can document intent; it isn't forwarded as a query param.
  mine?: boolean
  page?: number
  pageSize?: number
}

interface BackendComplaint {
  id: string
  complaint_number: string
  citizen_id: string
  category_id?: string | null
  category_name?: string | null
  department_id?: string | null
  department_name?: string | null
  ward_id?: string | null
  title: string
  description: string
  status: string
  priority: string
  location_lat?: number | null
  location_lng?: number | null
  location_address?: string | null
  language: string
  source: string
  created_at: string
  updated_at: string
  resolved_at?: string | null
}

// Backend statuses (submitted/ai_analyzed/assigned/in_progress/resolved/
// verified/closed/reopened) don't line up 1:1 with the citizen-facing
// ComplaintStatus enum -- map them so StatusBadge et al. always get a
// recognized value instead of `undefined` (which crashes the icon lookup).
const STATUS_MAP: Record<string, ComplaintStatus> = {
  submitted: ComplaintStatus.Reported,
  ai_analyzed: ComplaintStatus.Reported,
  assigned: ComplaintStatus.Assigned,
  in_progress: ComplaintStatus.InProgress,
  resolved: ComplaintStatus.Resolved,
  verified: ComplaintStatus.Resolved,
  closed: ComplaintStatus.CitizenConfirmed,
  reopened: ComplaintStatus.Reopened,
}

function toComplaintStatus(status: string): ComplaintStatus {
  return STATUS_MAP[status] ?? ComplaintStatus.Reported
}

function toComplaint(c: BackendComplaint): Complaint {
  return {
    id: c.id,
    title: c.title,
    description: c.description,
    status: toComplaintStatus(c.status),
    priority: c.priority as Priority,
    category: c.category_name ?? '',
    department: c.department_name ?? '',
    wardId: c.ward_id ?? undefined,
    citizenId: c.citizen_id,
    location:
      c.location_lat != null && c.location_lng != null
        ? { lat: c.location_lat, lng: c.location_lng, address: c.location_address ?? undefined }
        : undefined,
    photos: [],
    createdAt: c.created_at,
    updatedAt: c.updated_at,
  }
}

export async function createComplaint(
  payload: CreateComplaintPayload
): Promise<CreateComplaintResult> {
  const { data } = await apiClient.post('/complaints', {
    title: payload.title,
    description: payload.description,
    ward_id: payload.wardId || undefined,
    category_id: payload.categoryId || undefined,
    location_lat: payload.locationLat,
    location_lng: payload.locationLng,
    location_address: payload.locationAddress,
  })
  return {
    complaint: toComplaint(data.complaint),
    aiAnalysisApplied: data.ai_analysis_applied,
    duplicateWarning: data.duplicate_warning,
    duplicateCount: data.duplicate_count,
    autoAssigned: data.auto_assigned,
  }
}

export async function listComplaints(
  params: ComplaintListParams = {}
): Promise<Complaint[]> {
  const { data } = await apiClient.get('/complaints', {
    params: {
      status: params.status,
      priority: params.priority,
      department_id: params.departmentId,
      ward_id: params.wardId,
      category_id: params.categoryId,
      page: params.page,
      page_size: params.pageSize,
    },
  })
  const items: BackendComplaint[] = data.items ?? []
  return items.map(toComplaint)
}

export async function getComplaint(id: string): Promise<Complaint> {
  const { data } = await apiClient.get<BackendComplaint>(`/complaints/${id}`)
  return toComplaint(data)
}

interface BackendStatusHistory {
  id: string
  old_status?: string | null
  new_status: string
  changed_by?: string | null
  notes?: string | null
  created_at: string
}

export async function getComplaintTimeline(id: string): Promise<TimelineEvent[]> {
  const { data } = await apiClient.get<{ complaint_id: string; history: BackendStatusHistory[] }>(
    `/complaints/${id}/timeline`
  )
  return (data.history ?? []).map((h) => ({
    id: h.id,
    status: toComplaintStatus(h.new_status),
    label: h.new_status,
    timestamp: h.created_at,
    note: h.notes ?? undefined,
  }))
}

export async function uploadComplaintAttachment(
  id: string,
  file: File
): Promise<{ fileUrl: string }> {
  const form = new FormData()
  form.append('file', file)
  const { data } = await apiClient.post<{ file_url: string }>(
    `/complaints/${id}/attachments`,
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  )
  return { fileUrl: data.file_url }
}

export async function submitComplaintFeedback(
  id: string,
  feedback: ComplaintFeedback
): Promise<void> {
  await apiClient.post(`/complaints/${id}/feedback`, {
    rating: feedback.isFixed ? 5 : 1,
    comment: feedback.comment,
  })
}

export async function getComplaintAIAnalysis(id: string) {
  const { data } = await apiClient.get(`/complaints/${id}/ai-analysis`)
  return data
}

export async function getComplaintDuplicates(id: string): Promise<DuplicateMatch[]> {
  const { data } = await apiClient.get(`/complaints/${id}/duplicates`)
  return data
}

export async function assignComplaint(id: string, officerId: string) {
  const { data } = await apiClient.post(`/complaints/${id}/assign`, { officer_id: officerId })
  return data
}

export async function getComplaintSLA(id: string): Promise<SLAInstance> {
  const { data } = await apiClient.get(`/complaints/${id}/sla`)
  return data
}
