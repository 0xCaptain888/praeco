'use client'

import { Suspense, useState, useEffect, useRef } from 'react'
import { useSearchParams } from 'next/navigation'
import Link from 'next/link'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface AgentEvent {
  type: string
  [key: string]: any
}

interface Citation {
  index: number
  source_url: string
  source_title: string
  amount_paid_usd: number
  tx_hash?: string
  creator_wallet: string
  arc_explorer_url?: string
}

interface Decision {
  url: string
  decision: 'pay' | 'skip' | 'cache'
  reasoning: string
  relevance_score?: number
  price_usd?: number
}

function SearchContent() {
  const searchParams = useSearchParams()
  const query = searchParams.get('q') || ''
  const [newQuery, setNewQuery] = useState(query)

  const [events, setEvents] = useState<AgentEvent[]>([])
  const [answerText, setAnswerText] = useState('')
  const [citations, setCitations] = useState<Citation[]>([])
  const [decisions, setDecisions] = useState<Decision[]>([])
  const [totalPaid, setTotalPaid] = useState(0)
  const [status, setStatus] = useState<'idle' | 'running' | 'done' | 'error'>('idle')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!query) return
    startSearch(query)
  }, [query])

  const startSearch = (q: string) => {
    setStatus('running')
    setEvents([])
    setAnswerText('')
    setCitations([])
    setDecisions([])
    setTotalPaid(0)
    setError('')

    fetch(`${API_URL}/api/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: q, budget: 0.01 }),
    })
      .then(r => r.json())
      .then(data => {
        if (data.error || data.detail) {
          setStatus('error')
          setError(data.error || data.detail || 'Unknown error')
          return
        }

        setAnswerText(data.answer || '')
        setCitations(data.citations || [])
        setDecisions(data.agent_decisions || [])
        setTotalPaid(data.total_paid_usd || 0)

        const syntheticEvents: AgentEvent[] = [
          { type: 'searching', message: `Searching for sources on: ${q}` },
          ...(data.agent_decisions || []).map((d: Decision) => ({
            type: 'decision',
            ...d,
          })),
          {
            type: 'done',
            total_paid_usd: data.total_paid_usd,
            sources_paid: data.sources_paid,
          },
        ]
        setEvents(syntheticEvents)
        setStatus('done')
      })
      .catch(err => {
        setStatus('error')
        setError(err.message || 'Failed to connect to Praeco API')
      })
  }

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (newQuery.trim()) {
      window.location.href = `/search?q=${encodeURIComponent(newQuery.trim())}`
    }
  }

  return (
    <div className="min-h-screen bg-[#0a0a0f]">
      {/* Top Nav */}
      <nav className="sticky top-0 z-10 bg-[#0a0a0f]/95 backdrop-blur border-b border-[#2a2830] px-4 py-3">
        <div className="max-w-4xl mx-auto flex items-center gap-4">
          <Link href="/" className="text-lg font-semibold gradient-text shrink-0">Praeco</Link>
          <form onSubmit={handleSearch} className="flex-1">
            <input
              type="text"
              value={newQuery}
              onChange={e => setNewQuery(e.target.value)}
              className="w-full bg-[#13121a] border border-[#2a2830] rounded-xl px-4 py-2 text-sm text-white placeholder-[#4a4858] focus:outline-none focus:border-[#c8832b] transition-colors"
            />
          </form>
        </div>
      </nav>

      <div className="max-w-4xl mx-auto px-4 py-8 grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Answer Column */}
        <div className="lg:col-span-2 space-y-6">
          <div>
            <h1 className="text-xl font-semibold text-white mb-1">{query}</h1>
            {status === 'running' && (
              <div className="flex items-center gap-2 text-sm text-[#9b9899]">
                <span className="inline-block w-2 h-2 rounded-full bg-[#c8832b] animate-pulse" />
                Agent working...
              </div>
            )}
          </div>

          {status === 'error' && (
            <div className="bg-red-900/20 border border-red-700/30 rounded-xl p-4 text-red-400 text-sm">
              <strong>Error:</strong> {error}
              <p className="mt-2 text-red-500/70">
                Make sure the Praeco backend is running at {API_URL}
              </p>
            </div>
          )}

          {events.length > 0 && (
            <div className="bg-[#0f0e16] border border-[#2a2830] rounded-xl p-4">
              <h3 className="text-xs font-semibold text-[#6b6870] uppercase tracking-widest mb-3">
                Agent Activity
              </h3>
              <div className="space-y-2">
                {events
                  .filter(e => ['searching', 'decision', 'payment_confirmed'].includes(e.type))
                  .map((ev, i) => (
                    <AgentEventRow key={i} event={ev} />
                  ))}
              </div>
            </div>
          )}

          {(answerText || status === 'running') && (
            <div className="bg-[#13121a] border border-[#2a2830] rounded-xl p-6">
              <h2 className="text-xs font-semibold text-[#c8832b] uppercase tracking-widest mb-4">
                Answer
              </h2>
              {answerText ? (
                <div className="text-[#e8e6e0] text-sm leading-relaxed whitespace-pre-wrap">
                  {answerText}
                </div>
              ) : (
                <div className="h-4 bg-[#2a2830] rounded animate-pulse" />
              )}
            </div>
          )}

          {citations.length > 0 && (
            <div className="bg-[#0f0e16] border border-[#2a2830] rounded-xl p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-xs font-semibold text-[#6b6870] uppercase tracking-widest">
                  Citations Paid
                </h3>
                <span className="text-sm font-bold text-[#c8832b]">
                  Total: ${totalPaid.toFixed(4)}
                </span>
              </div>
              <div className="space-y-2">
                {citations.map(c => (
                  <CitationRow key={c.index} citation={c} />
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          {status === 'done' && (
            <div className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4">
              <h3 className="text-xs font-semibold text-[#6b6870] uppercase tracking-widest mb-3">
                Payment Summary
              </h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-[#9b9899]">Sources evaluated</span>
                  <span className="text-white">{decisions.length}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#9b9899]">Citations paid</span>
                  <span className="text-[#c8832b] font-semibold">{citations.length}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#9b9899]">Total paid</span>
                  <span className="text-[#c8832b] font-bold">${totalPaid.toFixed(6)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#9b9899]">Settlement</span>
                  <span className="arc-badge">Arc Chain</span>
                </div>
              </div>
            </div>
          )}

          {decisions.length > 0 && (
            <div className="bg-[#0f0e16] border border-[#2a2830] rounded-xl p-4">
              <h3 className="text-xs font-semibold text-[#6b6870] uppercase tracking-widest mb-3">
                Agent Decisions
              </h3>
              <div className="space-y-2">
                {decisions.map((d, i) => (
                  <div key={i} className="flex items-start gap-2 text-xs">
                    <DecisionBadge decision={d.decision} />
                    <div>
                      <div className="text-[#9b9899] truncate" title={d.url}>
                        {safeHostname(d.url)}
                      </div>
                      <div className="text-[#6b6870] text-[10px]">
                        relevance: {(d.relevance_score || 0).toFixed(2)}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="bg-[#0f0e16] border border-[#2a2830] rounded-xl p-4">
            <h3 className="text-xs font-semibold text-[#6b6870] uppercase tracking-widest mb-3">
              About Praeco
            </h3>
            <div className="space-y-2 text-xs text-[#9b9899]">
              <Link href="/stats" className="block hover:text-white transition-colors">
                📊 Global Statistics
              </Link>
              <Link href="/creator" className="block hover:text-white transition-colors">
                ✍️ Register as Creator
              </Link>
              <a
                href="https://explorer.arc.network"
                target="_blank"
                className="block hover:text-white transition-colors"
              >
                ⛓️ Arc Block Explorer ↗
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function safeHostname(url: string): string {
  try {
    return new URL(url.startsWith('http') ? url : 'https://' + url).hostname
  } catch {
    return url
  }
}

function AgentEventRow({ event }: { event: AgentEvent }) {
  if (event.type === 'searching') {
    return (
      <div className="flex items-center gap-2 text-xs text-[#9b9899]">
        <span>🔍</span>
        <span>{event.message}</span>
      </div>
    )
  }

  if (event.type === 'decision') {
    const icon = event.decision === 'pay' ? '💰' : event.decision === 'cache' ? '📦' : '⏭️'
    const color = event.decision === 'pay' ? 'text-[#c8832b]' : 'text-[#6b6870]'
    return (
      <div className="flex items-start gap-2 text-xs">
        <span>{icon}</span>
        <div>
          <span className={color + ' font-medium'}>{event.decision?.toUpperCase()}</span>
          <span className="text-[#6b6870] mx-1">·</span>
          <span className="text-[#9b9899]">{safeHostname(event.url || '')}</span>
          {event.price_usd && event.decision === 'pay' && (
            <span className="text-[#c8832b] ml-1">${event.price_usd.toFixed(4)}</span>
          )}
        </div>
      </div>
    )
  }

  if (event.type === 'payment_confirmed') {
    return (
      <div className="flex items-center gap-2 text-xs text-green-400">
        <span>✅</span>
        <span>{event.message}</span>
      </div>
    )
  }

  return null
}

function CitationRow({ citation }: { citation: Citation }) {
  return (
    <div className="flex items-center gap-3 text-xs py-2 border-b border-[#1a1920] last:border-0">
      <span className="text-[#c8832b] font-bold w-5 shrink-0">[{citation.index}]</span>
      <div className="flex-1 min-w-0">
        <div className="text-[#9b9899] truncate">{citation.source_title || citation.source_url}</div>
        {citation.tx_hash && (
          <a
            href={citation.arc_explorer_url || '#'}
            target="_blank"
            className="text-[#6b6870] hover:text-[#c8832b] transition-colors font-mono text-[10px]"
          >
            {citation.tx_hash.slice(0, 20)}...
          </a>
        )}
      </div>
      <div className="text-[#c8832b] font-bold shrink-0">${citation.amount_paid_usd.toFixed(4)}</div>
    </div>
  )
}

function DecisionBadge({ decision }: { decision: string }) {
  const styles: Record<string, string> = {
    pay: 'bg-[#c8832b]/20 text-[#c8832b] border-[#c8832b]/30',
    skip: 'bg-[#2a2830] text-[#6b6870] border-[#3a3840]',
    cache: 'bg-blue-900/20 text-blue-400 border-blue-700/30',
  }
  const style = styles[decision] || styles.skip

  return (
    <span className={`inline-flex shrink-0 px-1.5 py-0.5 rounded text-[10px] font-bold border ${style}`}>
      {decision.toUpperCase()}
    </span>
  )
}

export default function SearchPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-[#0a0a0f] flex items-center justify-center text-[#9b9899]">
        Loading...
      </div>
    }>
      <SearchContent />
    </Suspense>
  )
}
