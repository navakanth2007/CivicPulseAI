import { useQuery } from '@tanstack/react-query'
import { officersApi } from '@/api'
import type { OfficerComplaintListParams } from '@/api/officers'
import { mockComplaints } from '@/utils/mockData'

export function useOfficerComplaints(params: OfficerComplaintListParams = {}) {
  return useQuery({
    queryKey: ['officer-complaints', params],
    queryFn: async () => {
      try {
        return await officersApi.listOfficerComplaints(params)
      } catch (err) {
        console.warn('[useOfficerComplaints] API unavailable, using mock data', err)
        return mockComplaints
      }
    },
  })
}
