import { useQuery } from '@tanstack/react-query'
import { complaintsApi } from '@/api'
import type { ComplaintListParams } from '@/api/complaints'
import { mockComplaints, mockTimeline } from '@/utils/mockData'
import { getLocalComplaints } from '@/utils/localComplaints'

/**
 * Fetches the complaint list from the live API and falls back to local mock
 * fixtures if the backend is unreachable (e.g. during demos / before the
 * backend is wired up). This keeps every page navigable without a server.
 * Reports submitted locally this session (see ReportIssue.tsx) are merged in
 * so the demo flow feels continuous even offline.
 */
export function useComplaints(params: ComplaintListParams = {}) {
  return useQuery({
    queryKey: ['complaints', params],
    queryFn: async () => {
      try {
        const remote = await complaintsApi.listComplaints(params)
        return [...getLocalComplaints(), ...remote]
      } catch (err) {
        console.warn('[useComplaints] API unavailable, using mock data', err)
        return [...getLocalComplaints(), ...mockComplaints]
      }
    },
  })
}

export function useComplaint(id: string | undefined) {
  return useQuery({
    queryKey: ['complaint', id],
    enabled: Boolean(id),
    queryFn: async () => {
      try {
        return await complaintsApi.getComplaint(id!)
      } catch (err) {
        console.warn('[useComplaint] API unavailable, using mock data', err)
        const found =
          getLocalComplaints().find((c) => c.id === id) ??
          mockComplaints.find((c) => c.id === id)
        if (!found) throw new Error('Complaint not found')
        return found
      }
    },
  })
}

export function useComplaintTimeline(id: string | undefined) {
  return useQuery({
    queryKey: ['complaint-timeline', id],
    enabled: Boolean(id),
    queryFn: async () => {
      try {
        return await complaintsApi.getComplaintTimeline(id!)
      } catch (err) {
        console.warn('[useComplaintTimeline] API unavailable, using mock data', err)
        return mockTimeline[id!] ?? []
      }
    },
  })
}
