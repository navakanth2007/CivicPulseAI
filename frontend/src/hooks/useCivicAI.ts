import { useMutation, useQuery } from '@tanstack/react-query'
import { civicaiApi } from '@/api'
import type { AskCivicAIPayload } from '@/api/civicai'
import { mockInsights } from '@/utils/mockData'

const FALLBACK_RESPONSES: Array<{ match: RegExp; answer: string }> = [
  {
    match: /pothole/i,
    answer:
      'To report a pothole, tap "Report an Issue" from the Home screen, describe the location and severity, attach a photo if possible, and confirm the AI-suggested category. Our system routes it to the Roads & Infrastructure department automatically.',
  },
  {
    match: /garbage|trash|waste/i,
    answer:
      'Garbage and waste collection issues are handled by the Sanitation & Waste department. You can report a missed pickup or overflowing bin from the Report screen, and it will be routed automatically.',
  },
  {
    match: /status|delay/i,
    answer:
      'You can check the live status of any complaint from "My Reports". Each report shows a timeline from Reported through Resolved, along with an SLA countdown so you know when to expect action.',
  },
  {
    match: /nearby/i,
    answer:
      'Open "Nearby Issues" from the navigation to see a map and list of civic issues reported near you, with filters for category and severity.',
  },
]

/**
 * Wired to POST /civicai/ask. If the backend is not reachable yet, we show a
 * friendly canned response instead of crashing the chat UI.
 */
export function useAskCivicAI() {
  return useMutation({
    mutationFn: async (payload: AskCivicAIPayload) => {
      try {
        return await civicaiApi.askCivicAI(payload)
      } catch (err) {
        console.warn('[useAskCivicAI] API unavailable, using fallback response', err)
        const fallback = FALLBACK_RESPONSES.find((f) => f.match.test(payload.question))
        return {
          answer:
            fallback?.answer ??
            "I'm running in offline demo mode right now, so I can't reach the live CivicPulse knowledge base. Once the backend is connected I'll be able to answer this with real-time data. In the meantime, try asking about reporting an issue, checking a complaint status, or nearby issues.",
          sources: [],
          generatedFromKnowledgeBase: false,
        }
      }
    },
  })
}

export function useInsights() {
  return useQuery({
    queryKey: ['insights'],
    queryFn: async () => {
      try {
        return await civicaiApi.getInsights()
      } catch (err) {
        console.warn('[useInsights] API unavailable, using mock data', err)
        return mockInsights
      }
    },
  })
}
