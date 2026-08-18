import { useQuery } from '@tanstack/react-query'
import { notificationsApi } from '@/api'
import { mockNotifications } from '@/utils/mockData'

export function useNotifications() {
  return useQuery({
    queryKey: ['notifications'],
    queryFn: async () => {
      try {
        return await notificationsApi.listNotifications()
      } catch (err) {
        console.warn('[useNotifications] API unavailable, using mock data', err)
        return mockNotifications
      }
    },
  })
}
