'use client'

import { useState, useEffect } from 'react'
import Link from 'next/link'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export default function StatsPage() {
  const [stats, setStats] = useState<any>(null)
  const [payments, setPayments] = useState<any[]>([])
  const [creators, setCreators] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      fetch(`${API_URL}/api/stats`).then(r => r.json()),
      fetch(`${API_URL}/api/payments/recent?limit=20`).then(r => r.json()),
      fetch(`${API_URL}/api/payments/creators?limit=10`).then(r => r.json()),
    ])
      .then(([s, p, c]) => {
        setStats(s)
        setPayments(Array.isArray(p) ? p : [])
        setCreators(Array.isArray(c) ? c : [])
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="min-h-screen bg-[#0a0a0f]">
      <nav className="border-b border-[#2a2830] px-6 py-4">
        <div className="max-w-5xl mx-auto flex items-center gap-4">
          <Link href="/" className="text-lg font-semibold gradient-text">Praeco</Link>
          <span className="text-[#6b6870] text-sm">/ Statistics</span>
        </div>
      </nav>

      <div className="max-w-5xl mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-2">Citation Economy</h1>
        <p className="text-[#9b9899] mb-8">
          Real payments, real creators, verifiable on Arc blockchain.
        </p>

        {loading ? (
          <div className="text-[#6b6870]">Loading...</div>
        ) : (
          <>
            {/* Stats Grid */}
            {stats && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
                {[
                  { label: 'Total Queries', value: stats.total_queries?.toLocaleString() || '0' },
                  { label: 'Citation Payments', value: stats.total_payments?.toLocaleString() || '0' },
                  { label: 'USD Distributed', value: `$${(stats.total_paid_usd || 0).toFixed(4)}` },
                  { label: 'Creators Earning', value: stats.unique_creators?.toLocaleString() || '0' },
                  { label: 'Unique Sources', value: stats.unique_sources_cited?.toLocaleString() || '0' },
                  { label: 'Registered Sources', value: stats.registered_sources?.toLocaleString() || '0' },
                  { label: 'Avg Payment', value: `$${(stats.average_payment_usd || 0).toFixed(6)}` },
                  { label: 'Settlement', value: 'Arc Chain' },
                ].map(({ label, value }) => (
                  <div key={label} className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4">
                    <div className="text-2xl font-bold text-[#c8832b] mb-1">{value}</div>
                    <div className="text-xs text-[#6b6870]">{label}</div>
                  </div>
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Recent Payments */}
              <div className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4">
                <h2 className="text-sm font-semibold text-[#9b9899] uppercase tracking-widest mb-4">
                  Recent Payments
                </h2>
                {payments.length === 0 ? (
                  <p className="text-[#6b6870] text-sm">No payments yet. Make a query to start!</p>
                ) : (
                  <div className="space-y-2">
                    {payments.map((p: any) => (
                      <div key={p.id} className="flex items-center gap-3 text-xs py-1.5 border-b border-[#1a1920] last:border-0">
                        <span className="text-[#c8832b] font-bold">${p.amount_usd?.toFixed(4)}</span>
                        <span className="text-[#9b9899] flex-1 truncate">{p.source_url}</span>
                        {p.tx_hash && (
                          <a
                            href={p.arc_explorer_url || '#'}
                            target="_blank"
                            className="text-[#4a4858] hover:text-[#c8832b] font-mono transition-colors"
                          >
                            {p.tx_hash.slice(0, 12)}...
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Top Creators */}
              <div className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4">
                <h2 className="text-sm font-semibold text-[#9b9899] uppercase tracking-widest mb-4">
                  Top Creators by Earnings
                </h2>
                {creators.length === 0 ? (
                  <p className="text-[#6b6870] text-sm">No earnings yet.</p>
                ) : (
                  <div className="space-y-2">
                    {creators.map((c: any, i: number) => (
                      <div key={c.creator_wallet} className="flex items-center gap-3 text-xs py-1.5 border-b border-[#1a1920] last:border-0">
                        <span className="text-[#6b6870] w-5">{i + 1}.</span>
                        <span className="text-[#9b9899] flex-1 font-mono">
                          {c.creator_wallet?.slice(0, 14)}...
                        </span>
                        <span className="text-[#6b6870]">{c.citation_count} citations</span>
                        <span className="text-[#c8832b] font-bold">${c.total_earned_usd?.toFixed(4)}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <p className="text-center text-xs text-[#4a4858] mt-8">
              All payments are on-chain on Arc blockchain.
              <a href="https://explorer.arc.network" target="_blank" className="hover:text-[#c8832b] transition-colors ml-1">
                Verify on Arc Explorer ↗
              </a>
            </p>
          </>
        )}
      </div>
    </div>
  )
}
