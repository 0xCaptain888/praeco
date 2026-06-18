'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Stats {
  total_queries: number
  total_payments: number
  total_paid_usd: number
  unique_creators: number
  registered_sources: number
}

export default function HomePage() {
  const [query, setQuery] = useState('')
  const [stats, setStats] = useState<Stats | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    fetch(`${API_URL}/api/stats`)
      .then(r => r.json())
      .then(setStats)
      .catch(() => {})
  }, [])

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    setIsLoading(true)
    // Navigate to search page
    window.location.href = `/search?q=${encodeURIComponent(query.trim())}`
  }

  return (
    <main className="min-h-screen flex flex-col">
      {/* Header */}
      <nav className="flex items-center justify-between px-6 py-4 border-b border-[#2a2830]">
        <div className="flex items-center gap-2">
          <span className="text-xl font-semibold tracking-tight gradient-text">Praeco</span>
          <span className="text-xs text-[#6b6870]">Citation Economy</span>
        </div>
        <div className="flex items-center gap-4 text-sm text-[#9b9899]">
          <Link href="/stats" className="hover:text-white transition-colors">Stats</Link>
          <Link href="/creator" className="hover:text-white transition-colors">For Creators</Link>
          <a
            href="https://github.com/YOUR_USERNAME/praeco"
            target="_blank"
            className="hover:text-white transition-colors"
          >
            GitHub
          </a>
        </div>
      </nav>

      {/* Hero */}
      <div className="flex-1 flex flex-col items-center justify-center px-4 py-20">
        {/* Logo / Title */}
        <div className="text-center mb-12">
          <div className="text-6xl mb-4">Λ</div>
          <h1 className="text-5xl font-bold mb-4">
            <span className="gradient-text">Praeco</span>
          </h1>
          <p className="text-xl text-[#9b9899] mb-2">
            AI search that pays creators.
          </p>
          <p className="text-sm text-[#6b6870] italic">
            "The herald was paid for every retelling, not only the first."
          </p>
        </div>

        {/* Search Box */}
        <form onSubmit={handleSearch} className="w-full max-w-2xl mb-8">
          <div className="relative">
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              placeholder="Ask anything — creators get paid when their work is cited..."
              className="w-full bg-[#13121a] border border-[#2a2830] rounded-2xl px-6 py-4 pr-32 text-base text-white placeholder-[#4a4858] focus:outline-none focus:border-[#c8832b] transition-colors"
              autoFocus
            />
            <button
              type="submit"
              disabled={isLoading || !query.trim()}
              className="absolute right-2 top-2 bottom-2 px-6 bg-[#c8832b] hover:bg-[#dca04c] disabled:opacity-50 disabled:cursor-not-allowed rounded-xl text-sm font-semibold text-white transition-colors"
            >
              {isLoading ? 'Searching...' : 'Search →'}
            </button>
          </div>
        </form>

        {/* Example Queries */}
        <div className="flex flex-wrap gap-2 justify-center mb-16">
          {[
            'What is x402 payment protocol?',
            'How do AI agents make autonomous decisions?',
            'Latest developments in stablecoins',
            'Creator economy monetization strategies',
          ].map(q => (
            <button
              key={q}
              onClick={() => setQuery(q)}
              className="px-3 py-1.5 rounded-full text-xs bg-[#13121a] border border-[#2a2830] text-[#9b9899] hover:border-[#c8832b] hover:text-white transition-colors"
            >
              {q}
            </button>
          ))}
        </div>

        {/* Stats Grid */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 w-full max-w-2xl mb-12">
            {[
              { label: 'Queries', value: stats.total_queries.toLocaleString() },
              { label: 'Citations Paid', value: stats.total_payments.toLocaleString() },
              { label: 'USD Distributed', value: `$${stats.total_paid_usd.toFixed(4)}` },
              { label: 'Creators Earning', value: stats.unique_creators.toLocaleString() },
            ].map(({ label, value }) => (
              <div key={label} className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4 text-center">
                <div className="text-2xl font-bold text-white mb-1">{value}</div>
                <div className="text-xs text-[#6b6870]">{label}</div>
              </div>
            ))}
          </div>
        )}

        {/* How it works */}
        <div className="w-full max-w-2xl">
          <h2 className="text-center text-[#6b6870] text-sm uppercase tracking-widest mb-6">
            How It Works
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              {
                step: '01',
                title: 'You Ask',
                desc: 'Ask any question. Praeco searches for the best sources.',
              },
              {
                step: '02',
                title: 'Agent Pays',
                desc: 'AI agent evaluates sources, pays $0.001 per citation via Circle Gateway on Arc.',
              },
              {
                step: '03',
                title: 'Creators Earn',
                desc: 'Original authors receive instant USDC payments. Every retelling, every time.',
              },
            ].map(({ step, title, desc }) => (
              <div key={step} className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4">
                <div className="text-[#c8832b] text-xs font-bold mb-2">{step}</div>
                <div className="text-white font-semibold mb-1">{title}</div>
                <div className="text-[#6b6870] text-sm">{desc}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-[#2a2830] px-6 py-4 flex items-center justify-between text-xs text-[#4a4858]">
        <span>Praeco · Built for Lepton Agents Hackathon · Canteen × Circle</span>
        <div className="flex items-center gap-3">
          <span className="arc-badge">Arc Chain</span>
          <span className="arc-badge">USDC</span>
          <span className="arc-badge">x402</span>
        </div>
      </footer>
    </main>
  )
}
