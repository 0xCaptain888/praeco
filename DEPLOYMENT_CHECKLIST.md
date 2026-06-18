# Praeco — Deployment & Submission Checklist

> Complete preparation guide for launching Praeco and submitting to the Lepton Agents Hackathon (Canteen × Circle, Jun 15–29, 2026)

---

## Overview

| Phase | Status | Est. Time |
|-------|--------|-----------|
| 1. API Keys & Accounts | ☐ | 30 min |
| 2. Wallets & Blockchain | ☐ | 20 min |
| 3. Local Dev Test | ☐ | 15 min |
| 4. Backend Deploy (Railway) | ☐ | 20 min |
| 5. Frontend Deploy (Vercel) | ☐ | 15 min |
| 6. Seed Production Data | ☐ | 10 min |
| 7. Traction Push | ☐ | ongoing |
| 8. Video & Submission | ☐ | 45 min |

---

## Phase 1 — API Keys & Accounts

### 1.1 Anthropic API Key
**Purpose:** LLM relevance scoring + answer generation (the AI brain)

1. Go to https://console.anthropic.com
2. Sign up / log in
3. Navigate to **API Keys** → **Create Key**
4. Copy the key (starts with `sk-ant-...`)
5. Add to `.env`: `ANTHROPIC_API_KEY=sk-ant-...`

> **Cost estimate:** ~$0.003 per query at normal usage. Load $5 to start.

---

### 1.2 Circle Developer Platform API Key
**Purpose:** Creating wallets, executing nanopayments via Gateway, x402 protocol

1. Go to https://developers.circle.com
2. Sign up for a developer account
3. Navigate to **Developer Console** → **API Keys**
4. Create a new API key for **Testnet** first (free)
5. Copy the API key
6. Add to `.env`: `CIRCLE_API_KEY=your-circle-key`

**Important:** Circle has two environments:
- **Sandbox/Testnet** → use for development (free, fake USDC)
- **Mainnet** → use for production (real USDC)

For hackathon demo, testnet is sufficient and preferred.

---

### 1.3 Serper API Key (Google Search)
**Purpose:** Web search to find candidate sources for each query

1. Go to https://serper.dev
2. Sign up (free tier: 2,500 searches/month — plenty for hackathon)
3. Copy your API key from the dashboard
4. Add to `.env`: `SERPER_API_KEY=your-serper-key`

> **Free tier is enough.** 2,500 searches supports ~500+ Praeco queries.

---

### 1.4 GitHub Account
**Purpose:** Public repo for submission

1. Create a public repo: `github.com/YOUR_USERNAME/praeco`
2. Upload the Praeco project code zip
3. Make sure README.md is visible on the repo homepage

---

### 1.5 Railway Account (Backend Hosting)
**Purpose:** Deploy FastAPI backend

1. Go to https://railway.app
2. Sign up with GitHub
3. Free tier is sufficient for hackathon

---

### 1.6 Vercel Account (Frontend Hosting)
**Purpose:** Deploy Next.js frontend

1. Go to https://vercel.com
2. Sign up with GitHub
3. Free tier (Hobby) works fine

---

## Phase 2 — Wallets & Blockchain

### 2.1 Create the Praeco Agent Wallet (Spending Wallet)
**Purpose:** This is the wallet that PAYS creators per citation

**Via Circle API (recommended):**
```bash
cd backend
python scripts/setup_wallet.py
```

This script will:
- Call Circle API to create a wallet on Arc testnet
- Auto-update your `.env` with `AGENT_WALLET_ID` and `AGENT_WALLET_ADDRESS`

**Manual alternative** (if Circle API not yet configured):
- The script will generate a random demo wallet address for local testing
- Replace with real wallet addresses before deploying to production

**After running:**
```
AGENT_WALLET_ID=wallet_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AGENT_WALLET_ADDRESS=0x...your wallet address...
```

---

### 2.2 Fund the Agent Wallet with Testnet USDC
**Purpose:** The agent needs USDC balance to make payments

1. Get your `AGENT_WALLET_ADDRESS` from `.env`
2. Go to https://faucet.circle.com (Circle testnet faucet)
   - Or: https://faucet.arc.network (Arc-specific faucet)
3. Enter your wallet address
4. Request **10 USDC** testnet tokens
5. Confirm receipt via Arc block explorer: https://explorer.arc.network

> **Budget math:** At $0.001/citation, 10 USDC = 10,000 citations. More than enough for a hackathon demo.

---

### 2.3 Creator Demo Wallets
**Purpose:** Wallet addresses that RECEIVE citation payments (supply side)

For the hackathon demo, you need at least 3-5 "creator" wallet addresses to show payments flowing to different creators. Options:

**Option A — Use existing wallets (easiest)**
- If you have MetaMask or any EVM wallet, copy those addresses
- Arc uses EVM-compatible addresses (0x...)

**Option B — Create demo wallets via Circle**
```bash
# You can create additional wallets via Circle API
# Or use any of these placeholder addresses that are already in the code:
# 0x742d35Cc6634C0532925a3b8D4C9C5e5A8f8b36a  (Creator 1)
# 0x8f2b6e3C4D5e6f7a8b9c0d1e2f3a4b5c6d7e8f9  (Creator 2)
# 0x9a3c5e7F8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c3  (Creator 3)
```

**Option C — Actual creator outreach** (for bonus traction points)
- DM 2-3 indie newsletter writers / bloggers
- Ask them to share their Arc wallet address
- Register their RSS feed + wallet in Praeco
- They'll earn real (test) USDC — real traction story for judges

---

### 2.4 Record Creator Wallet Addresses
Fill this in before deployment:

| Creator/Source | URL | Wallet Address | Price/citation |
|---------------|-----|---------------|---------------|
| Hacker News | https://hnrss.org/best | `0x742d35Cc...` | $0.001 |
| Medium AI | https://feeds.rsshub.app/medium/tag/ai | `0x8f2b6e3C...` | $0.001 |
| LessWrong | https://www.lesswrong.com/feed.xml | `0x9a3c5e7F...` | $0.001 |
| Simon Willison | https://simonwillison.net/atom/everything/ | _(ask him)_ | $0.002 |
| Your own blog | _your URL_ | _your wallet_ | $0.001 |

---

## Phase 3 — Local Dev Test (Before Deploy)

### 3.1 Backend Test
```bash
cd praeco/backend

# Create .env from template
cp ../.env.example .env
# Fill in your API keys in .env

# Install dependencies
pip install -r requirements.txt

# Setup wallet (creates agent wallet)
python scripts/setup_wallet.py

# Start backend
uvicorn app.main:app --reload --port 8000
```

Backend is healthy when you see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
✅ Database initialized
```

### 3.2 Test an API call
```bash
# Health check
curl http://localhost:8000/health

# Make a test query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is x402 payment protocol?", "budget": 0.01}'
```

Expected: JSON response with `answer`, `citations`, `agent_decisions`, `total_paid_usd`

### 3.3 Frontend Test
```bash
cd praeco/frontend

# Install
npm install

# Start
npm run dev
# → open http://localhost:3000
```

Verify:
- [ ] Homepage loads with search bar
- [ ] Stats grid shows (may show 0s initially)
- [ ] Search returns answer + citations
- [ ] Agent decisions panel shows pay/skip/cache
- [ ] Creator registration form works
- [ ] Stats page loads

### 3.4 Seed Initial Sources
```bash
cd backend
python scripts/seed_sources.py
```

---

## Phase 4 — Backend Deploy (Railway)

### 4.1 Deploy to Railway

1. Push code to GitHub (public repo)
2. Go to https://railway.app → **New Project** → **Deploy from GitHub repo**
3. Select your `praeco` repo
4. Set **Root Directory** to `backend`
5. Railway auto-detects Python and uses the Dockerfile

### 4.2 Set Environment Variables in Railway

In the Railway dashboard → your service → **Variables** tab, add:

```
ANTHROPIC_API_KEY=sk-ant-...
CIRCLE_API_KEY=your-circle-key
SERPER_API_KEY=your-serper-key
AGENT_WALLET_ID=wallet_xxx
AGENT_WALLET_ADDRESS=0x...
DATABASE_URL=sqlite+aiosqlite:///./praeco.db
ENVIRONMENT=production
FRONTEND_URL=https://praeco.vercel.app
LOG_LEVEL=INFO
ARC_NETWORK=testnet
```

### 4.3 Get Your Railway URL

Railway assigns a URL like: `https://praeco-backend-production.up.railway.app`

Save this — you'll need it for frontend config.

### 4.4 Verify Backend is Live
```bash
curl https://your-backend.up.railway.app/health
# Should return: {"status": "ok", "environment": "production"}
```

---

## Phase 5 — Frontend Deploy (Vercel)

### 5.1 Deploy to Vercel

1. Go to https://vercel.com → **Add New Project**
2. Import your GitHub repo
3. Set **Root Directory** to `frontend`
4. Framework preset: **Next.js** (auto-detected)

### 5.2 Set Environment Variables in Vercel

In project settings → **Environment Variables**:

```
NEXT_PUBLIC_API_URL=https://your-backend.up.railway.app
```

### 5.3 Deploy & Get URL

Vercel deploys automatically. Your URL will be:
`https://praeco.vercel.app` (or a generated slug)

### 5.4 Update Backend CORS

Go back to Railway → add:
```
FRONTEND_URL=https://praeco.vercel.app
```

Redeploy backend after this change.

---

## Phase 6 — Seed Production Data

### 6.1 Seed Sources in Production
```bash
# Point to production API
API_BASE=https://your-backend.up.railway.app python backend/scripts/seed_sources.py
```

This registers the 10 default sources with creator wallets.

### 6.2 Make Test Queries

Make 5-10 test queries via the UI to:
- Generate initial payment records
- Prove the system works end-to-end
- Build traction numbers before judges look

Good test queries:
- "What is x402 payment protocol?"
- "How do AI agents make autonomous economic decisions?"
- "Latest developments in creator economy monetization"
- "How does Circle Gateway work?"
- "What is Arc blockchain?"

### 6.3 Verify On-Chain

After a few queries:
1. Go to https://explorer.arc.network
2. Search for your `AGENT_WALLET_ADDRESS`
3. Confirm outgoing transactions exist (or check tx hashes in Praeco stats)

---

## Phase 7 — Traction Push (Ongoing Through Jun 29)

### 7.1 Share the Demo Link
Post in these places to get real users:

- **Canteen Discord** — share in #builders or #showcase channel
- **Arc Discord** — announce your project
- **Twitter/X** — post about "AI that pays for citations"
- **Hacker News** — "Show HN: AI search engine that pays creators per citation"
- **Reddit** — r/MachineLearning, r/Entrepreneur, r/web3

### 7.2 Creator Outreach (Supply Side)
Contact 5 independent newsletter writers/bloggers:

Template DM:
> "Hi [Name], I built Praeco — an AI answer engine that pays creators $0.001 every time their content is cited to answer a question. I'd love to register your RSS feed so you can start earning. Just share your Arc wallet address and I'll set it up. No changes needed on your end."

Target: people with public RSS feeds already active.

### 7.3 Track Traction Metrics for Submission

Keep a log for your submission video:
- Total queries made
- Total USD paid to creators
- Number of unique creators earning
- Number of payment transactions (each verifiable on-chain)

---

## Phase 8 — Hackathon Submission

### 8.1 Submission Requirements (from Canteen/Circle)

- [ ] **GitHub repo URL** — public, clean README
- [ ] **Live demo URL** — working app
- [ ] **Demo video (Loom)** — 2-3 minutes
- [ ] **Traction evidence** — screenshots or live stats showing real usage
- [ ] **Team info** — name, contact

Submit at: https://lepton.thecanteenapp.com/submit (check for submission form)

---

### 8.2 Demo Video Script (2.5 minutes)

**[0:00 - 0:20] Hook**
> "AI systems read billions of articles to answer your questions. Creators get $0. We fixed that."

**[0:20 - 0:45] Problem**
> "Every time ChatGPT or Perplexity reads your blog post to answer someone's question, you're not compensated. The AI is the praeco — the herald — but unlike ancient Rome, it doesn't pay per retelling."

**[0:45 - 1:30] Demo the product**
- Go to praeco.vercel.app
- Type: "How does x402 payment protocol work?"
- Show the Agent Activity panel: searching → evaluating → PAY decision → payment confirmed
- Show the answer with citations and TX hashes
- Click a TX hash — opens Arc explorer showing real on-chain payment

**[1:30 - 2:00] Show traction**
- Go to /stats page
- Show: X queries, Y citations paid, $Z distributed to N creators
- "Every number here is a real on-chain transaction, verifiable on Arc explorer"

**[2:00 - 2:20] Circle Stack**
- "We use Circle Gateway for sub-cent payments, x402 for content pricing, Wallets API for creator accounts, USDC for settlement — the full stack"

**[2:20 - 2:30] Close**
> "Praeco makes AI a paying customer of the content it consumes. The herald pays per retelling."

---

### 8.3 GitHub Repo Checklist

Before sharing the GitHub URL, verify:

- [ ] `README.md` is present and renders correctly
- [ ] `.env.example` is present (NOT `.env` — never commit API keys!)
- [ ] `docker-compose.yml` present for easy local run
- [ ] Code is clean, no debug print statements
- [ ] All files committed (check `git status`)

```bash
# Final commit before submission
git add -A
git commit -m "Praeco v1.0 — Lepton Hackathon submission"
git push origin main
```

---

### 8.4 Final Checklist

#### Technical
- [ ] Backend live on Railway (URL: __________________)
- [ ] Frontend live on Vercel (URL: __________________)
- [ ] `/health` returns `{"status": "ok"}`
- [ ] Query endpoint works and returns payments
- [ ] Arc transactions visible on block explorer
- [ ] Creator registration form works

#### API Keys & Wallets
- [ ] `ANTHROPIC_API_KEY` set
- [ ] `CIRCLE_API_KEY` set
- [ ] `SERPER_API_KEY` set
- [ ] `AGENT_WALLET_ID` and `AGENT_WALLET_ADDRESS` set
- [ ] Agent wallet funded with testnet USDC
- [ ] Creator wallets registered

#### Submission Materials
- [ ] GitHub repo public with clean README
- [ ] Loom video recorded (2-3 min)
- [ ] Stats screenshot showing traction
- [ ] Submission form filled out

---

## Appendix: Environment Variables Reference

Full `.env` with all fields documented:

```bash
# ─── Required: Core ───────────────────────────────────────────────────
ANTHROPIC_API_KEY=sk-ant-api03-...      # From console.anthropic.com
CIRCLE_API_KEY=TEST_API_KEY:...          # From developers.circle.com
SERPER_API_KEY=...                        # From serper.dev (free tier ok)

# ─── Required: Blockchain ─────────────────────────────────────────────
ARC_RPC_URL=https://arc-testnet-rpc.thecanteenapp.com
ARC_NETWORK=testnet                      # testnet | mainnet
AGENT_WALLET_ID=wallet_xxx              # Set by setup_wallet.py
AGENT_WALLET_ADDRESS=0x...              # Set by setup_wallet.py

# ─── Database ─────────────────────────────────────────────────────────
# Dev (SQLite):
DATABASE_URL=sqlite+aiosqlite:///./praeco.db
# Prod (PostgreSQL via Railway Postgres):
# DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/praeco

# ─── App Config ───────────────────────────────────────────────────────
DEFAULT_QUERY_BUDGET=0.01               # $0.01 per query default
DEFAULT_CITATION_FEE=0.001             # $0.001 per citation default
LLM_MODEL=claude-sonnet-4-6             # Anthropic model
FRONTEND_URL=https://praeco.vercel.app  # For CORS
ENVIRONMENT=production                  # development | production
LOG_LEVEL=INFO
```

---

## Appendix: Useful Links

| Resource | URL |
|----------|-----|
| Lepton Hackathon | https://lepton.thecanteenapp.com |
| Circle Developer Console | https://developers.circle.com |
| Arc Block Explorer | https://explorer.arc.network |
| Arc Testnet Faucet | https://faucet.arc.network (or faucet.circle.com) |
| Anthropic Console | https://console.anthropic.com |
| Serper (web search) | https://serper.dev |
| Railway (backend) | https://railway.app |
| Vercel (frontend) | https://vercel.com |
| RSSHub (feed source) | https://rsshub.app |

---

*Good luck — the judge thesis is already written, you're just building the demo it describes. Go get it.*
