'use client'

import { useState } from 'react'
import Link from 'next/link'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export default function CreatorPage() {
  const [form, setForm] = useState({
    url: '',
    creator_wallet: '',
    price_usd: 0.001,
    title: '',
    description: '',
    feed_type: 'custom',
  })
  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle')
  const [message, setMessage] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setStatus('loading')

    try {
      const resp = await fetch(`${API_URL}/api/sources`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })

      const data = await resp.json()

      if (resp.ok) {
        setStatus('success')
        setMessage(`✅ Registered! Your content at ${form.url} will now earn $${form.price_usd.toFixed(4)} per citation.`)
      } else {
        setStatus('error')
        setMessage(data.detail || 'Registration failed')
      }
    } catch (err) {
      setStatus('error')
      setMessage('Connection failed. Make sure the Praeco API is running.')
    }
  }

  return (
    <div className="min-h-screen bg-[#0a0a0f]">
      <nav className="border-b border-[#2a2830] px-6 py-4">
        <div className="max-w-2xl mx-auto flex items-center gap-4">
          <Link href="/" className="text-lg font-semibold gradient-text">Praeco</Link>
          <span className="text-[#6b6870] text-sm">/ Creator Registration</span>
        </div>
      </nav>

      <div className="max-w-2xl mx-auto px-4 py-12">
        <div className="mb-8">
          <h1 className="text-3xl font-bold mb-3">
            Earn from every <span className="gradient-text">citation</span>
          </h1>
          <p className="text-[#9b9899] text-lg">
            Register your content and earn USDC every time Praeco's AI agent cites your work.
            No subscriptions, no platforms — direct payment to your wallet.
          </p>
        </div>

        {/* How earnings work */}
        <div className="bg-[#13121a] border border-[#2a2830] rounded-xl p-4 mb-8">
          <h3 className="text-xs font-semibold text-[#c8832b] uppercase tracking-widest mb-3">
            How it works
          </h3>
          <div className="grid grid-cols-3 gap-4 text-sm">
            <div>
              <div className="text-white font-medium mb-1">1. Register</div>
              <div className="text-[#6b6870]">Add your content URL and Arc wallet</div>
            </div>
            <div>
              <div className="text-white font-medium mb-1">2. Get cited</div>
              <div className="text-[#6b6870]">AI agent uses your content to answer questions</div>
            </div>
            <div>
              <div className="text-white font-medium mb-1">3. Earn</div>
              <div className="text-[#6b6870]">Instant USDC payment per citation, on-chain</div>
            </div>
          </div>
        </div>

        {/* Registration Form */}
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-[#9b9899] mb-2">
              Content URL *
            </label>
            <input
              type="url"
              required
              value={form.url}
              onChange={e => setForm({ ...form, url: e.target.value })}
              placeholder="https://yourblog.com/feed.xml or https://your-article.com"
              className="w-full bg-[#13121a] border border-[#2a2830] rounded-xl px-4 py-3 text-sm text-white placeholder-[#4a4858] focus:outline-none focus:border-[#c8832b] transition-colors"
            />
            <p className="text-xs text-[#6b6870] mt-1">
              RSS/Atom feed URL, blog URL, or individual article URL
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#9b9899] mb-2">
              Arc Wallet Address *
            </label>
            <input
              type="text"
              required
              value={form.creator_wallet}
              onChange={e => setForm({ ...form, creator_wallet: e.target.value })}
              placeholder="0x..."
              className="w-full bg-[#13121a] border border-[#2a2830] rounded-xl px-4 py-3 text-sm text-white placeholder-[#4a4858] focus:outline-none focus:border-[#c8832b] transition-colors font-mono"
            />
            <p className="text-xs text-[#6b6870] mt-1">
              Your Arc blockchain wallet address (EVM compatible, starts with 0x)
            </p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-[#9b9899] mb-2">
                Title
              </label>
              <input
                type="text"
                value={form.title}
                onChange={e => setForm({ ...form, title: e.target.value })}
                placeholder="My Newsletter"
                className="w-full bg-[#13121a] border border-[#2a2830] rounded-xl px-4 py-3 text-sm text-white placeholder-[#4a4858] focus:outline-none focus:border-[#c8832b] transition-colors"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[#9b9899] mb-2">
                Price per Citation (USD)
              </label>
              <input
                type="number"
                min="0.0001"
                max="0.10"
                step="0.0001"
                value={form.price_usd}
                onChange={e => setForm({ ...form, price_usd: parseFloat(e.target.value) })}
                className="w-full bg-[#13121a] border border-[#2a2830] rounded-xl px-4 py-3 text-sm text-white focus:outline-none focus:border-[#c8832b] transition-colors"
              />
              <p className="text-xs text-[#6b6870] mt-1">Recommended: $0.001</p>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#9b9899] mb-2">
              Description
            </label>
            <textarea
              value={form.description}
              onChange={e => setForm({ ...form, description: e.target.value })}
              placeholder="Brief description of your content..."
              rows={2}
              className="w-full bg-[#13121a] border border-[#2a2830] rounded-xl px-4 py-3 text-sm text-white placeholder-[#4a4858] focus:outline-none focus:border-[#c8832b] transition-colors resize-none"
            />
          </div>

          {status === 'success' && (
            <div className="bg-green-900/20 border border-green-700/30 rounded-xl p-4 text-green-400 text-sm">
              {message}
            </div>
          )}

          {status === 'error' && (
            <div className="bg-red-900/20 border border-red-700/30 rounded-xl p-4 text-red-400 text-sm">
              {message}
            </div>
          )}

          <button
            type="submit"
            disabled={status === 'loading'}
            className="w-full bg-[#c8832b] hover:bg-[#dca04c] disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors"
          >
            {status === 'loading' ? 'Registering...' : 'Register & Start Earning'}
          </button>
        </form>

        <p className="text-center text-xs text-[#4a4858] mt-6">
          Payments are instant, on-chain on Arc blockchain in USDC.
          <br />
          No platform fee, no minimum payout, no delays.
        </p>
      </div>
    </div>
  )
}
