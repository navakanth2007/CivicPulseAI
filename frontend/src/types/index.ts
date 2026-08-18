// Core domain types mirroring the CivicPulse AI backend API contracts.

export type Role = 'citizen' | 'officer' | 'admin'

export interface User {
  id: string
  name: string
  email: string
  role: Role
  avatarUrl?: string
  phone?: string
  wardId?: string
  departmentId?: string
  createdAt: string
}

export enum ComplaintStatus {
  Reported = 'reported',
  Assigned = 'assigned',
  OfficerEnRoute = 'officer_en_route',
  InProgress = 'in_progress',
  Resolved = 'resolved',
  CitizenConfirmed = 'citizen_confirmed',
  Reopened = 'reopened',
}

export enum Priority {
  Critical = 'critical',
  High = 'high',
  Medium = 'medium',
  Low = 'low',
}

export interface Department {
  id: string
  name: string
  code?: string
  description?: string
  defaultSlaHours?: number
  openCount?: number
  avgResolutionHours?: number
  slaPerformancePct?: number
}

export interface Ward {
  id: string
  name: string
  zone?: string
}

export interface Category {
  id: string
  name: string
  departmentId?: string
  icon?: string
}

export interface Officer {
  id: string
  name: string
  departmentId: string
  phone?: string
  avatarUrl?: string
  activeComplaints?: number
  rating?: number
}

export interface AIAnalysis {
  category: string
  priority: Priority
  department: string
  summary: string
  confidence?: number
  isDemo?: boolean
}

export interface DuplicateMatch {
  complaintId: string
  title: string
  distanceMeters: number
  similarity: number
}

export interface SLAInstance {
  complaintId: string
  policyName: string
  dueAt: string
  breached: boolean
  remainingSeconds: number
}

export interface TimelineEvent {
  id: string
  status: ComplaintStatus
  label: string
  timestamp: string
  actor?: string
  note?: string
}

export interface Attachment {
  id: string
  url: string
  type: 'before' | 'after' | 'evidence'
  uploadedAt: string
}

export interface Complaint {
  id: string
  title: string
  description: string
  status: ComplaintStatus
  priority: Priority
  category: string
  department: string
  wardId?: string
  wardName?: string
  citizenId?: string
  officerId?: string
  officerName?: string
  location?: {
    lat: number
    lng: number
    address?: string
  }
  photos: string[]
  aiAnalysis?: AIAnalysis
  slaDueAt?: string
  slaBreached?: boolean
  createdAt: string
  updatedAt: string
  distanceMeters?: number
}

export interface ComplaintFeedback {
  complaintId: string
  isFixed: boolean
  comment?: string
}

export interface CivicAISource {
  title: string
  snippet: string
  url?: string
}

export interface CivicAIAnswer {
  answer: string
  sources?: CivicAISource[]
  generatedFromKnowledgeBase?: boolean
}

export interface DashboardStatsCitizen {
  nearbyCount: number
  critical: number
  inProgress: number
  resolved: number
}

export interface DashboardStatsOfficer {
  criticalToday: number
  dueSoon: number
  nearby: number
  total: number
}

export interface DashboardStatsAdmin {
  total: number
  open: number
  critical: number
  inProgress: number
  resolved: number
  slaRisk: number
  byCategory: { category: string; count: number }[]
  resolutionTrend: { date: string; resolved: number; reported: number }[]
  slaTrend: { date: string; onTime: number; breached: number }[]
  departmentComparison: { department: string; avgHours: number; slaPct: number }[]
}

export interface AIInsight {
  id: string
  title: string
  recommendation: string
  severity: Priority
  ward?: string
  createdAt: string
}

export interface Notification {
  id: string
  title: string
  body: string
  read: boolean
  createdAt: string
  complaintId?: string
}

export interface ApiErrorShape {
  success: false
  message: string
  error_code?: string
  trace_id?: string
}
