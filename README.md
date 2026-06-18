# Praeco — Citation Economy

> *"The herald was paid for every retelling, not only the first."*

**Praeco** is an AI-powered answer engine that automatically pays content creators micro-fees (via Circle x402/Gateway on Arc) every time their work is cited in an AI-generated answer.

Built for the [Lepton Agents Hackathon](https://lepton.thecanteenapp.com) · Canteen × Circle · Jun 15–29, 2026

---

## 🎯 What It Does

1. **User asks a question** → Praeco searches for relevant sources
2. **AI Agent evaluates each source** → decides if it's worth paying for (cost vs. value)
3. **Sub-cent citation fee paid instantly** → via Circle Gateway on Arc blockchain
4. **Answer generated with paid sources** → creator earns, user gets better answers

```
Traditional AI Search:  user asks → AI reads for free → creator earns $0
Praeco:                 user asks → AI pays $0.001 → AI answers → creator earns
```

---

## 🏗️ Architecture

```
Frontend (Next.js)  →  FastAPI Backend  →  Praeco Agent Core
                                              ├── Query Planner
                                              ├── Source Evaluator (LLM)
                                              ├── Payment Executor (x402)
                                              └── Answer Generator
                                         ↓
                              Circle Stack (Arc blockchain)
                              ├── Gateway (nanopayments)
                              ├── x402 Protocol
                              ├── Wallets API
                              └── USDC settlement
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Circle API Key (get at [developers.circle.com](https://developers.circle.com))
- DeepSeek API Key (for LLM — get at [platform.deepseek.com](https://platform.deepseek.com)) **or** Anthropic API Key
- Serper API Key (for web search, free tier available)

### 1. Clone & Setup

```bash
git clone https://github.com/0xCaptain888/praeco.git
cd praeco
cp .env.example .env
# Edit .env with your API keys
```

### 2. Backend

```bash
cd backend
pip install -r requirements.txt
python scripts/setup_wallet.py    # Creates agent wallet on Arc testnet
python scripts/seed_sources.py    # Seeds initial content sources
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

### 4. Test a Payment

```bash
# In another terminal
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the latest AI agent architectures?", "budget": 0.01}'
```

---

## 📊 Scoring Criteria (Lepton Hackathon)

| Dimension | Weight | How Praeco Scores |
|-----------|--------|-------------------|
| **Agency** | 30% | Agent makes 5+ autonomous decisions per query: which sources to pay, budget allocation, cache vs re-fetch, provider routing |
| **Traction** | 30% | Real users, real payments, on-chain verifiable. Creators earn from citations immediately |
| **Circle Tools** | 20% | Uses Gateway, x402, Wallets, Contracts, USDC — full stack |
| **Innovation** | 20% | "AI paying for what it reads" — direct response to the citation economy thesis |

---

## 🔧 Circle Stack Integration

| Tool | Usage |
|------|-------|
| **Gateway/Nanopayments** | $0.001 citation fee per source used |
| **x402 Protocol** | Content sources priced per-request |
| **Wallets API** | Agent spending wallet + creator receiving wallets |
| **Contracts** | Multi-source attribution splits |
| **USDC** | Settlement currency on Arc |

---

## 📁 Project Structure

```
praeco/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── api/                 # REST endpoints
│   │   ├── agent/               # Core AI agent logic
│   │   ├── payment/             # Circle/x402 integration
│   │   ├── sources/             # Source registry
│   │   └── models/              # Database models
│   ├── scripts/                 # Setup & seeding scripts
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router
│   │   ├── components/          # React components
│   │   └── lib/                 # API client, utilities
│   └── package.json
├── .env.example
└── docker-compose.yml
```

---

## 🔗 Live Demo

- **App**: https://praeco.vercel.app
- **API**: https://praeco-api.railway.app
- **Arc Explorer**: [View payments on-chain](https://explorer.arc.network)

---

## 📹 Video Demo

[Watch the 2.5-minute demo on Loom](https://loom.com/YOUR_LINK)

---

## 🏛️ The Name

*Praeco* was Rome's public crier — paid to carry the news, per retelling. Every time an AI agent cites a source, it should pay like the praeco did: per use, not a flat fee.

---

*Lepton Agents Hackathon submission · Team Praeco · 2026*
