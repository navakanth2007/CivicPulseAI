import { apiClient } from './client'
import type { AIInsight, CivicAIAnswer } from '@/types'

export interface AskCivicAIPayload {
  question: string
  complaintId?: string
}

export async function askCivicAI(payload: AskCivicAIPayload): Promise<CivicAIAnswer> {
  const { data } = await apiClient.post('/civicai/ask', payload)
  return data
}

export async function getInsights(): Promise<AIInsight[]> {
  const { data } = await apiClient.get('/insights')
  return data
}
