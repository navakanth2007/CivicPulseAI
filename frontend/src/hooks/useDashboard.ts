import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { dashboardApi, officersApi } from '@/api'
import type { CreateOfficerPayload } from '@/api/officers'
import type { CreateDepartmentPayload } from '@/api/dashboard'
import {
  mockDashboardAdmin,
  mockDashboardCitizen,
  mockDashboardOfficer,
  mockDepartments,
  mockWards,
} from '@/utils/mockData'

export function useCitizenDashboard() {
  return useQuery({
    queryKey: ['dashboard', 'citizen'],
    queryFn: async () => {
      try {
        return await dashboardApi.getCitizenDashboard()
      } catch (err) {
        console.warn('[useCitizenDashboard] API unavailable, using mock data', err)
        return mockDashboardCitizen
      }
    },
  })
}

export function useOfficerDashboard() {
  return useQuery({
    queryKey: ['dashboard', 'officer'],
    queryFn: async () => {
      try {
        return await dashboardApi.getOfficerDashboard()
      } catch (err) {
        console.warn('[useOfficerDashboard] API unavailable, using mock data', err)
        return mockDashboardOfficer
      }
    },
  })
}

export function useAdminDashboard() {
  return useQuery({
    queryKey: ['dashboard', 'admin'],
    queryFn: async () => {
      try {
        return await dashboardApi.getAdminDashboard()
      } catch (err) {
        console.warn('[useAdminDashboard] API unavailable, using mock data', err)
        return mockDashboardAdmin
      }
    },
  })
}

export function useDepartments() {
  return useQuery({
    queryKey: ['departments'],
    queryFn: async () => {
      try {
        return await dashboardApi.listDepartments()
      } catch (err) {
        console.warn('[useDepartments] API unavailable, using mock data', err)
        return mockDepartments
      }
    },
  })
}

// Like useCreateOfficer, this is a real admin-managed record -- failures
// must surface to the admin instead of silently substituting mock data.
export function useCreateDepartment() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateDepartmentPayload) => dashboardApi.createDepartment(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['departments'] })
    },
  })
}

export function useWards() {
  return useQuery({
    queryKey: ['wards'],
    queryFn: async () => {
      try {
        return await dashboardApi.listWards()
      } catch (err) {
        console.warn('[useWards] API unavailable, using mock data', err)
        return mockWards
      }
    },
  })
}

// Officers are real admin-managed records -- unlike the read-only stats
// above, silently substituting mock data here would misrepresent whether
// an officer was actually created, so failures surface instead of
// falling back.
export function useOfficers(departmentId?: string) {
  return useQuery({
    queryKey: ['officers', departmentId ?? 'all'],
    queryFn: () => officersApi.listOfficers(departmentId),
  })
}

export function useCreateOfficer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CreateOfficerPayload) => officersApi.createOfficer(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['officers'] })
    },
  })
}
