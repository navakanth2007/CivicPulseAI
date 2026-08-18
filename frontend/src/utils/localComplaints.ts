import type { Complaint } from '@/types'

const KEY = 'civicpulse_local_complaints'

export function getLocalComplaints(): Complaint[] {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? (JSON.parse(raw) as Complaint[]) : []
  } catch {
    return []
  }
}

export function addLocalComplaint(complaint: Complaint) {
  const existing = getLocalComplaints()
  localStorage.setItem(KEY, JSON.stringify([complaint, ...existing]))
}

export function getLocalComplaint(id: string): Complaint | undefined {
  return getLocalComplaints().find((c) => c.id === id)
}
