import { useEffect, useRef, useState } from 'react'
import { ChevronDown, Loader2, MessageCircleMore, Send, Sparkles } from 'lucide-react'
import { useAskCivicAI } from '@/hooks/useCivicAI'
import type { CivicAISource } from '@/types'
import { classNames } from '@/utils/format'

interface Message {
  id: string
  role: 'user' | 'assistant'
  text: string
  sources?: CivicAISource[]
  fromKnowledgeBase?: boolean
}

const SUGGESTED_PROMPTS = [
  'How do I report a pothole?',
  'Who handles garbage?',
  'What is my complaint status?',
  'Show nearby issues.',
  'Why is my complaint delayed?',
]

export default function CivicAI() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const askMutation = useAskCivicAI()
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, askMutation.isPending])

  async function sendMessage(question: string) {
    if (!question.trim()) return
    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', text: question }
    setMessages((prev) => [...prev, userMessage])
    setInput('')

    const result = await askMutation.mutateAsync({ question })
    setMessages((prev) => [
      ...prev,
      {
        id: crypto.randomUUID(),
        role: 'assistant',
        text: result.answer,
        sources: result.sources,
        fromKnowledgeBase: result.generatedFromKnowledgeBase,
      },
    ])
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-9rem)] max-w-2xl flex-col md:h-[calc(100vh-6rem)]">
      <div className="mb-4 flex items-center gap-3 dark:rounded-2xl dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:p-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white">
          <MessageCircleMore className="h-5 w-5" />
        </span>
        <div>
          <h1 className="text-lg font-bold text-gray-900 dark:text-white">CivicAI</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">Ask anything about civic services.</p>
        </div>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto rounded-xl2 border border-gray-100 dark:border-white/10 bg-white dark:bg-gray-900/70 dark:backdrop-blur-md p-4">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-4 py-6 text-center">
            <Sparkles className="h-8 w-8 text-brand-300" />
            <p className="max-w-xs text-sm text-gray-500 dark:text-gray-400">
              Ask about reporting issues, checking complaint status, or civic services in your area.
            </p>
          </div>
        )}

        {messages.map((m) => (
          <MessageBubble key={m.id} message={m} />
        ))}

        {askMutation.isPending && (
          <div className="flex items-center gap-2 text-sm text-gray-400 dark:text-gray-400">
            <Loader2 className="h-4 w-4 animate-spin" /> CivicAI is thinking…
          </div>
        )}
      </div>

      {messages.length === 0 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTED_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              onClick={() => sendMessage(prompt)}
              className="rounded-full border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-900/70 dark:backdrop-blur-md px-3.5 py-1.5 text-sm text-gray-600 dark:text-gray-300 transition-colors hover:border-brand-300 hover:text-brand-700"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      <form
        className="mt-3 flex items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          sendMessage(input)
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask CivicAI a question…"
          className="input"
        />
        <button type="submit" disabled={askMutation.isPending || !input.trim()} className="btn-primary !px-4">
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  )
}

function MessageBubble({ message }: { message: Message }) {
  const [sourcesOpen, setSourcesOpen] = useState(false)
  const isUser = message.role === 'user'

  return (
    <div className={classNames('flex', isUser ? 'justify-end' : 'justify-start')}>
      <div
        className={classNames(
          'max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed',
          isUser ? 'rounded-br-sm bg-brand-600 text-white' : 'rounded-bl-sm bg-gray-100 dark:bg-white/10 text-gray-800 dark:text-gray-100'
        )}
      >
        <p className="whitespace-pre-wrap">{message.text}</p>
        {!isUser && (
          <>
            <p className="mt-2 text-[11px] text-gray-400 dark:text-gray-500">
              Answer generated from CivicPulse knowledge base
            </p>
            {message.sources && message.sources.length > 0 && (
              <div className="mt-1.5">
                <button
                  onClick={() => setSourcesOpen((o) => !o)}
                  className="flex items-center gap-1 text-[11px] font-medium text-brand-600"
                >
                  Sources ({message.sources.length})
                  <ChevronDown className={classNames('h-3 w-3 transition-transform', sourcesOpen && 'rotate-180')} />
                </button>
                {sourcesOpen && (
                  <ul className="mt-1.5 space-y-1 border-l-2 border-brand-100 pl-2">
                    {message.sources.map((s, i) => (
                      <li key={i} className="text-[11px] text-gray-500 dark:text-gray-400">
                        <span className="font-medium text-gray-600 dark:text-gray-300">{s.title}</span> — {s.snippet}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
