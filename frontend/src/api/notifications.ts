import { apiClient } from './client'
import type { Notification } from '@/types'

export async function listNotifications(): Promise<Notification[]> {
  const { data } = await apiClient.get('/notifications')
  return data
}

export async function markNotificationRead(id: string): Promise<void> {
  await apiClient.patch(`/notifications/${id}/read`)
}
