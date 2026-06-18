# Praeco — 引用经济 · 完整开发设计文档

> **"The herald was paid for every retelling, not only the first."**  
> Lepton Hackathon · Canteen × Circle · Jun 15–29, 2026

---

## 目录

1. [产品概述](#1-产品概述)
2. [核心假设与洞察](#2-核心假设与洞察)
3. [产品架构](#3-产品架构)
4. [评分维度拆解](#4-评分维度拆解)
5. [技术栈选型](#5-技术栈选型)
6. [模块详细设计](#6-模块详细设计)
7. [数据模型](#7-数据模型)
8. [API 接口规范](#8-api-接口规范)
9. [Agent 决策逻辑](#9-agent-决策逻辑)
10. [支付流程设计](#10-支付流程设计)
11. [前端设计](#11-前端设计)
12. [Traction 冷启动策略](#12-traction-冷启动策略)
13. [开发里程碑](#13-开发里程碑)
14. [风险与应对](#14-风险与应对)
15. [提交材料清单](#15-提交材料清单)

---

## 1. 产品概述

### 1.1 一句话定义

**Praeco** 是一个 AI 问答引擎，每次将某条内容作为答案来源时，自动通过 Circle x402/Gateway 向原作者结算 sub-cent 级别的"引用费"。

### 1.2 名称来源

*Praeco*（普雷科）是古罗马的公共传令官（Public Crier），负责在广场宣读官方公告、拍卖信息和新闻。他按照每次传播收取报酬——每讲一遍，收一次钱。这与 AI 引用内容生成答案的场景完美对应：**每引用一次，付一次钱**。

### 1.3 产品定位

| 维度 | 定位 |
|------|------|
| 用户面 | 对话式 AI 搜索引擎（类 Perplexity） |
| 创作者面 | 内容变现基础设施（类 x402 + Gateway） |
| 技术面 | Agent 自主经济决策系统 |
| 商业面 | 引用流量 → 纳米支付 → 创作者直接收款 |

### 1.4 核心价值主张

```
传统 AI 搜索：用户提问 → AI 免费抓取内容 → 生成答案 → 创作者$0
Praeco：       用户提问 → AI 评估来源价值 → 付费引用 → 生成答案 → 创作者收款
```

---

## 2. 核心假设与洞察

### 2.1 市场洞察

1. **AI 是最大的"白嫖者"**：Perplexity、ChatGPT Search 每天引用数亿篇文章，创作者分文未得。
2. **纳米支付解锁了可行性**：$0.001/引用 × 1000次引用 = $1，在传统支付体系下不可能，但 Arc Gateway 的 $0.000001 最小面额让它成真。
3. **供给侧不需要冷启动**：RSSHub (44k★) 已经把全球主要内容源聚合成标准化 Feed，直接挂 x402 定价即可——第一天就有数万条有价格的内容。
4. **需求侧自带流量**：用户为"更好的答案"而来，答案质量 = 真实查询量 = 真实创作者收入，链路天然成立。

### 2.2 竞争壁垒

- **技术壁垒**：将 x402 支付嵌入 LLM RAG 流程，且让 Agent 自主做成本/价值决策——这是工程难点。
- **数据飞轮**：付费引用记录 → 来源质量评分 → 更好的答案 → 更多用户 → 更多引用费 → 吸引更多创作者接入。
- **先发优势**：Hackathon 窗口内率先建立创作者钱包数据库。

---

## 3. 产品架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户界面 (Next.js)                        │
│  [搜索框] → [答案展示 + 引用来源 + 实时支付流水]                  │
└────────────────────────┬────────────────────────────────────────┘
                         │ Query
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Praeco Agent Core (Python)                    │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  Query       │    │  Source      │    │  Payment         │  │
│  │  Planner     │───▶│  Evaluator   │───▶│  Executor        │  │
│  │              │    │  (LLM判断)   │    │  (x402/Gateway)  │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
│         │                   │                      │             │
│         ▼                   ▼                      ▼             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  Web Search  │    │  Budget      │    │  Receipt         │  │
│  │  + RSSHub    │    │  Manager     │    │  Logger          │  │
│  │  Crawler     │    │  ($0.01/q)   │    │                  │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────────┐
│  Circle      │ │  Arc         │ │  Source Registry │
│  Gateway     │ │  Blockchain  │ │  (SQLite/PG)     │
│  (纳米支付)  │ │  (结算层)    │ │  来源→钱包映射    │
└──────────────┘ └──────────────┘ └──────────────────┘
```

---

## 4. 评分维度拆解

### 4.1 Agency (30%) — 目标：满分

Agent 需要做的**真实自主决策**（每次 Query 触发）：

| 决策类型 | 具体内容 | 决策频率 |
|----------|----------|----------|
| 来源价值评估 | 这个 URL 对当前 query 的贡献值多少？（0-5分） | 每引用1次 |
| 预算分配 | $0.01 总预算如何分配给 3-5 个来源？ | 每次查询 |
| 付费/跳过决策 | 这条来源花 $0.001 值不值？ | 每来源 |
| 缓存决策 | 24小时内重复引用同一来源，是否直接用缓存结果不重付？ | 实时判断 |
| Provider 路由 | 多个内容 Provider 时，选最便宜还是最快？ | 有多来源时 |
| 引用摘要 | 如何从付费内容中提取最高价值片段？ | 每次付费后 |

**评委看点**：Agent 的每次决策都有 JSON 日志，UI 上实时展示"Agent 思考过程"。

### 4.2 Traction (30%) — 目标：有真实数据

**核心指标**（提交时需要填写）：
- 总查询次数（有 log 可核验）
- 真实支付笔数 & 总金额
- 创作者数量（收到过付款的钱包地址数）
- 付款读者数量

**冷启动策略**（见第12节）：
1. 从 RSSHub 拉取 20+ 精品 Feed，包装成 x402 端点（有价格 = 有"收款创作者"）
2. 在 Hacker News / Discord / Twitter 发布，邀请真实用户试用
3. 每次查询自动产生真实链上支付记录，可链上验证

### 4.3 Circle 工具 (20%) — 目标：全栈使用

| 工具 | 使用方式 | 必须程度 |
|------|----------|----------|
| Gateway/Nanopayments | 每次引用费支付（$0.001） | ✅ 核心 |
| x402 Protocol | 来源端点定价 | ✅ 核心 |
| Wallets (Agent Wallet) | Praeco Agent 的支出钱包 | ✅ 核心 |
| Wallets (Creator Wallet) | 每个创作者的收款钱包 | ✅ 核心 |
| Contracts | 多来源按贡献比例分账 | ✅ 加分 |
| USDC | 结算货币 | ✅ 默认 |
| Circle CLI | 开发环境 & Agent 集成 | ✅ 开发用 |

### 4.4 Innovation (20%) — 目标：研究级别

**核心叙事**："让 AI 为它所读的内容付费" —— 这是 Lepton 页面 Prior Art #1 的原话，直接回应了他们的 thesis。

**技术创新点**：
1. 将 LLM RAG 与 x402 微支付原生集成（业界首创工程实现）
2. Agent 基于内容质量与 query 相关性动态定价的决策框架
3. 引用贡献度量化算法（基于 BM25 + LLM 相关性评分）

---

## 5. 技术栈选型

### 5.1 后端

```
Language:     Python 3.11+
Framework:    FastAPI
Agent:        LangChain / 原生 OpenAI Function Calling
LLM:          Claude claude-sonnet-4-6 (via Anthropic API) 或 GPT-4o
Search:       Serper API (Google Search) + RSSHub
Vector DB:    ChromaDB (本地，轻量)
Database:     SQLite (开发) → PostgreSQL (生产)
Cache:        Redis (引用缓存，24h TTL)
```

### 5.2 区块链/支付

```
Chain:        Arc (Circle's L1)
Settlement:   USDC
Payment Rail: Circle Gateway (Nanopayments) + x402 Protocol
SDK:          circlefin/arc-nanopayments (官方参考实现)
Wallet Mgmt:  Circle Developer Platform API
```

### 5.3 前端

```
Framework:    Next.js 14 (App Router)
Styling:      Tailwind CSS
State:        Zustand
Real-time:    Server-Sent Events (支付流水实时推送)
Deployment:   Vercel
```

### 5.4 DevOps

```
Container:    Docker Compose (本地开发)
CI/CD:        GitHub Actions
Hosting:      Railway (后端) + Vercel (前端)
Monitoring:   简单的 /health + 支付日志 API
```

---

## 6. 模块详细设计

### 6.1 Module A：Query Planner

**职责**：接收用户 query，制定搜索计划和预算分配方案。

```python
class QueryPlanner:
    """
    输入: user_query (str), budget_usd (float, default=0.01)
    输出: SearchPlan
    """
    def plan(self, query: str, budget: float = 0.01) -> SearchPlan:
        # 1. 判断 query 类型（事实型/分析型/创意型）
        # 2. 估算需要引用的来源数量（1-5个）
        # 3. 为每个来源槽位分配预算上限
        # 4. 决定搜索关键词
        pass

@dataclass
class SearchPlan:
    query: str
    search_keywords: List[str]
    max_sources: int          # 最多引用几个来源
    budget_per_source: float  # 每个来源最多花多少
    total_budget: float
```

### 6.2 Module B：Source Evaluator（核心 Agent 决策模块）

**职责**：对每个候选来源做价值评估，决定是否值得付费引用。

```python
class SourceEvaluator:
    """
    这是 Agent 自主决策的核心。
    输入: candidate_sources (List[Source]), query (str), plan (SearchPlan)
    输出: List[EvaluatedSource] 按价值排序
    """
    
    def evaluate(
        self, 
        sources: List[Source], 
        query: str, 
        plan: SearchPlan
    ) -> List[EvaluatedSource]:
        
        decisions = []
        for source in sources:
            # Agent Decision 1: 相关性评估（免费预览阶段）
            relevance_score = self._llm_relevance_check(source.snippet, query)
            
            # Agent Decision 2: 价格/价值比判断
            price = source.price_usd  # 来自 x402 header
            value_estimate = relevance_score * plan.budget_per_source
            
            # Agent Decision 3: 付费决策
            should_pay = (
                relevance_score > 0.6 and           # 足够相关
                price <= plan.budget_per_source and  # 在预算内
                price <= value_estimate * 1.5        # 价格不超过估值的1.5倍
            )
            
            # Agent Decision 4: 缓存检查
            cached = self._check_cache(source.url, query)
            if cached:
                should_pay = False  # 有缓存就不重复付钱
            
            decisions.append(EvaluatedSource(
                source=source,
                relevance_score=relevance_score,
                should_pay=should_pay,
                reasoning=self._explain_decision(...)  # 供 UI 展示
            ))
        
        return sorted(decisions, key=lambda x: x.relevance_score, reverse=True)
```

### 6.3 Module C：Payment Executor

**职责**：执行实际的 x402/Gateway 支付，拿到完整内容。

```python
class PaymentExecutor:
    """
    对已决定付费的来源执行支付，获取完整内容。
    """
    
    def __init__(self, circle_api_key: str, agent_wallet_address: str):
        self.circle = CircleClient(circle_api_key)
        self.wallet = agent_wallet_address
    
    async def pay_and_fetch(self, source: EvaluatedSource) -> PaidContent:
        """
        实现 x402 支付流程:
        1. GET source.url → 收到 402 Payment Required + payment details
        2. 构造支付交易 (Circle Gateway)
        3. 把支付证明加入 header 重新请求
        4. 收到 200 OK + 完整内容
        """
        # Step 1: 探测价格
        response = await self._probe(source.url)
        assert response.status == 402
        payment_details = parse_x402_header(response.headers)
        
        # Step 2: 执行 Gateway 纳米支付
        tx = await self.circle.gateway.pay(
            to=payment_details.recipient_wallet,
            amount=payment_details.amount_usdc,
            token="USDC",
            network="arc"
        )
        
        # Step 3: 携带支付证明重新获取内容
        content_response = await self._fetch_with_proof(
            source.url, 
            payment_proof=tx.receipt
        )
        
        return PaidContent(
            url=source.url,
            content=content_response.text,
            amount_paid=payment_details.amount_usdc,
            tx_hash=tx.hash,
            creator_wallet=payment_details.recipient_wallet,
            timestamp=datetime.utcnow()
        )
```

### 6.4 Module D：Answer Generator

**职责**：基于付费内容生成高质量答案，并在答案中标注引用来源和已支付金额。

```python
class AnswerGenerator:
    def generate(
        self, 
        query: str, 
        paid_contents: List[PaidContent]
    ) -> Answer:
        
        # 构建包含已付费内容的 context
        context = "\n\n---\n\n".join([
            f"[Source: {pc.url} | Paid: ${pc.amount_paid:.6f}]\n{pc.content[:2000]}"
            for pc in paid_contents
        ])
        
        prompt = f"""
        User Question: {query}
        
        Paid Sources (you must cite these in your answer):
        {context}
        
        Generate a comprehensive answer. For each key claim, cite the source URL.
        Format citations as [Source N].
        """
        
        llm_response = self.llm.complete(prompt)
        
        return Answer(
            text=llm_response,
            citations=[
                Citation(
                    source_url=pc.url,
                    amount_paid=pc.amount_paid,
                    tx_hash=pc.tx_hash,
                    creator_wallet=pc.creator_wallet
                )
                for pc in paid_contents
            ],
            total_paid=sum(pc.amount_paid for pc in paid_contents)
        )
```

### 6.5 Module E：Source Registry（来源注册表）

**职责**：维护"内容来源 → 钱包地址"的映射，以及 x402 定价端点的封装。

```python
class SourceRegistry:
    """
    存储已知来源的定价和钱包信息。
    初始数据：从 RSSHub feeds 自动填充。
    """
    
    def register_rsshub_feed(self, feed_url: str, creator_wallet: str, price_per_citation: float = 0.001):
        """将 RSSHub Feed 注册为可付费来源"""
        self.db.insert({
            "source_url": feed_url,
            "creator_wallet": creator_wallet,
            "price_usd": price_per_citation,
            "type": "rsshub_feed",
            "registered_at": datetime.utcnow()
        })
    
    def get_price(self, url: str) -> Optional[float]:
        """查询某个 URL 的引用费"""
        # 精确匹配 → 域名匹配 → 默认价格
        pass
    
    def get_creator_wallet(self, url: str) -> Optional[str]:
        """查询某个 URL 对应的创作者钱包"""
        pass
```

---

## 7. 数据模型

### 7.1 数据库 Schema

```sql
-- 来源注册表
CREATE TABLE sources (
    id          TEXT PRIMARY KEY,
    url         TEXT UNIQUE NOT NULL,
    domain      TEXT NOT NULL,
    creator_wallet TEXT NOT NULL,    -- Arc 钱包地址
    price_usd   REAL DEFAULT 0.001,  -- 每次引用费
    feed_type   TEXT,                -- rsshub / ghost / custom
    created_at  TIMESTAMP DEFAULT NOW()
);

-- 查询记录
CREATE TABLE queries (
    id          TEXT PRIMARY KEY,
    query_text  TEXT NOT NULL,
    user_id     TEXT,
    budget_usd  REAL DEFAULT 0.01,
    total_paid  REAL DEFAULT 0,
    answer_text TEXT,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- 支付记录（核心：Traction 证据）
CREATE TABLE payments (
    id              TEXT PRIMARY KEY,
    query_id        TEXT REFERENCES queries(id),
    source_url      TEXT NOT NULL,
    creator_wallet  TEXT NOT NULL,
    amount_usd      REAL NOT NULL,
    tx_hash         TEXT UNIQUE NOT NULL,    -- 链上交易 hash
    arc_block       INTEGER,                  -- Arc 区块高度
    relevance_score REAL,                    -- Agent 评分
    created_at      TIMESTAMP DEFAULT NOW()
);

-- Agent 决策日志（用于展示 Agency）
CREATE TABLE agent_decisions (
    id          TEXT PRIMARY KEY,
    query_id    TEXT REFERENCES queries(id),
    source_url  TEXT NOT NULL,
    decision    TEXT NOT NULL,    -- 'pay' / 'skip' / 'cache'
    reasoning   TEXT NOT NULL,    -- Agent 的决策理由
    relevance   REAL,
    price_usd   REAL,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- 创作者收益汇总视图
CREATE VIEW creator_earnings AS
SELECT 
    creator_wallet,
    COUNT(*) as citation_count,
    SUM(amount_usd) as total_earned_usd,
    MIN(created_at) as first_payment,
    MAX(created_at) as last_payment
FROM payments
GROUP BY creator_wallet;
```

---

## 8. API 接口规范

### 8.1 核心接口

```
POST /api/query
- 请求: { "query": "string", "budget": 0.01 }
- 响应: { "query_id", "answer", "citations", "total_paid", "agent_decisions" }

GET /api/query/{id}/stream
- 流式返回 Agent 思考过程 (SSE)
- Events: source_found | evaluating | paying | answer_chunk | done

GET /api/stats
- 响应: { "total_queries", "total_paid_usd", "unique_creators", "total_payments" }

GET /api/creators
- 响应: [ { "wallet", "total_earned", "citation_count" } ]

POST /api/sources/register
- 请求: { "feed_url", "creator_wallet", "price_usd" }
- 注册新的可付费来源

GET /api/payments/recent
- 最近 50 笔支付记录（含链上 tx_hash，可验证）
```

### 8.2 x402 来源端点（Praeco 自建）

```
GET /sources/rsshub/{feed_path}
- 若无支付证明 → 返回 402 + payment details header
- 若有有效支付证明 → 返回完整文章内容

x402 Header 格式:
X-Payment-Required: {
  "amount": "0.001",
  "currency": "USDC",
  "network": "arc",
  "recipient": "0x...",
  "description": "Citation fee for {source_title}"
}
```

---

## 9. Agent 决策逻辑

### 9.1 决策流程图

```
用户提问
    │
    ▼
[QueryPlanner] 制定搜索计划 + 分配 $0.01 预算
    │
    ▼
[Web Search] 搜索候选来源（带 snippet）
    │
    ▼
对每个候选来源:
    ├── [LLM] 相关性评估（0-5分）
    ├── [Registry] 查询该来源的价格
    ├── [Cache] 检查是否有缓存内容
    └── [Decision Engine] 
            ├── score > 0.6 AND price ≤ budget/slot AND NOT cached
            │       └── → 决定付费
            └── 否则 → 跳过（记录原因）
    │
    ▼
[PaymentExecutor] 对决定付费的来源执行 x402 支付
    │
    ├── 支付成功 → 获取完整内容
    └── 支付失败 → 降级到免费摘要
    │
    ▼
[AnswerGenerator] 基于付费内容生成答案 + 标注引用
    │
    ▼
返回给用户：答案 + 引用列表 + 每笔支付的 tx_hash
```

### 9.2 预算分配算法

```python
def allocate_budget(total_budget: float, n_sources: int, relevance_scores: List[float]) -> List[float]:
    """
    按相关性分数加权分配预算。
    高相关来源得到更多预算，低相关来源分到更少。
    
    示例：$0.01 总预算，3个来源，分数 [0.9, 0.7, 0.4]
    归一化权重: [0.45, 0.35, 0.20]
    分配结果:   [$0.0045, $0.0035, $0.0020]
    """
    total_score = sum(relevance_scores)
    weights = [s / total_score for s in relevance_scores]
    return [total_budget * w for w in weights]
```

---

## 10. 支付流程设计

### 10.1 x402 支付时序

```
Praeco Agent          Source Server          Circle Gateway        Arc Chain
     │                      │                       │                  │
     │──GET /article──────▶│                       │                  │
     │                      │                       │                  │
     │◀──402 + headers──────│                       │                  │
     │  (price, recipient)  │                       │                  │
     │                      │                       │                  │
     │──pay(amount, to)────────────────────────────▶│                  │
     │                      │                       │──settle─────────▶│
     │                      │                       │◀─confirm──────── │
     │◀────────────────────────────────────────────payment_receipt     │
     │                      │                       │                  │
     │──GET /article────────│                       │                  │
     │  X-Payment-Proof:tx  │                       │                  │
     │◀──200 + content──────│                       │                  │
     │                      │                       │                  │
```

### 10.2 Agent Wallet 管理

```python
# 初始化 Praeco 的 Agent 钱包
async def setup_agent_wallet():
    circle = CircleClient(api_key=CIRCLE_API_KEY)
    
    # 创建 Agent 钱包（使用 Circle Wallets API）
    wallet = await circle.wallets.create(
        name="praeco-agent-wallet",
        blockchain="arc"
    )
    
    # 存储钱包地址和 ID
    return wallet.address, wallet.id

# 充值（开发阶段用 testnet faucet）
async def fund_agent_wallet(wallet_address: str, amount_usdc: float):
    # 从 Arc testnet faucet 获取测试 USDC
    pass
```

### 10.3 创作者收款流程

```
内容创作者注册流程：
1. 访问 praeco.app/creator
2. 填写内容源 URL（RSS/Ghost/自定义）
3. 填写 Arc 钱包地址（或让 Praeco 帮助创建）
4. 设置每次引用费（默认 $0.001）
5. 系统生成 x402 端点 URL

引用费到账流程：
- AI 引用其内容 → 立即支付 → Arc 链上确认 < 500ms → 创作者钱包余额更新
- 创作者可在 praeco.app/creator/dashboard 查看实时收益
```

---

## 11. 前端设计

### 11.1 页面结构

```
/                   - 首页（搜索框 + 统计数据）
/search?q=...       - 搜索结果页（答案 + 引用 + 支付流水）
/creator            - 创作者注册页
/creator/dashboard  - 创作者收益仪表盘
/stats              - 全局统计（支付总量、创作者数等）
/about              - 产品介绍
```

### 11.2 搜索结果页 UI 要点

```
┌─────────────────────────────────────────────────────────────┐
│  🔍 [搜索框]                                     [Settings] │
├─────────────────────────────────────────────────────────────┤
│  💭 Praeco Agent 思考中...                                   │
│  ├── 🔍 正在搜索相关来源...                                  │
│  ├── 💰 评估来源价值: blog.example.com (相关性: 0.87)       │
│  ├── ✅ 决定付费引用: $0.001 → 0x1234...abcd               │
│  └── 📝 正在生成答案...                                     │
├─────────────────────────────────────────────────────────────┤
│  📄 答案                                                     │
│  ...答案文本，带 [1] [2] 引用标注...                        │
├─────────────────────────────────────────────────────────────┤
│  💳 本次引用支付（共 $0.0027）                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ [1] example.com/article-xyz    $0.001  ✅ 0xabc...  │  │
│  │ [2] blog.creator.io/post-123   $0.001  ✅ 0xdef...  │  │
│  │ [3] feeds.rsshub.app/...       $0.0007 ✅ 0x123...  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 11.3 实时支付流（SSE）

```javascript
// 前端订阅 Agent 决策流
const eventSource = new EventSource(`/api/query/${queryId}/stream`);

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  switch(data.type) {
    case 'source_found':
      addSource(data.url, data.snippet);
      break;
    case 'paying':
      showPaymentAnimation(data.url, data.amount);
      break;
    case 'payment_confirmed':
      markPaid(data.url, data.tx_hash);
      break;
    case 'answer_chunk':
      appendAnswer(data.text);
      break;
    case 'done':
      showTotal(data.total_paid);
      break;
  }
};
```

---

## 12. Traction 冷启动策略

### 12.1 供给侧（第1-3天）

**目标**：第一天就有 20+ 个"有价格的内容来源"入库。

**操作步骤**：
1. 选取 RSSHub 上最受欢迎的 20 个 Feed（科技/AI/独立博客类）
2. 为每个 Feed 创建对应的 x402 包装端点
3. 将这些 Feed 的实际作者联系方式收集（若无则用 Praeco 运营钱包代持，后续转给作者）
4. 填充 Source Registry 数据库

**示例 Feed 列表**：
```
feeds.rsshub.app/hackernews/best     → HN 热门文章
feeds.rsshub.app/medium/tag/ai       → Medium AI 文章
feeds.rsshub.app/substack/...        → 独立博客作者
```

### 12.2 需求侧（第4-7天）

**获取真实用户的渠道**：

1. **Hacker News Show HN**："Show HN: Praeco – AI search that pays creators $0.001/citation"
2. **Lepton Discord**：在 Canteen + Arc builder Discord 发布试用邀请
3. **Twitter/X**：发布产品截图 + 链上支付记录截图（可验证）
4. **创作者社区**：在 Ghost Users / Substack Writers 群组发布

**Viral Hook**：
- "你的文章被 AI 引用了，你收到 $0.00234 USDC"
- 创作者收到钱 → 分享截图 → 带来更多用户

### 12.3 Traction 指标目标（Hackathon 期间）

| 指标 | 目标 | 验证方式 |
|------|------|---------|
| 总查询次数 | 500+ | 数据库记录 |
| 链上支付笔数 | 200+ | Arc 链上可查 |
| 总支付金额 | $0.5+ | 链上可核验 |
| 独立用户数 | 50+ | IP + 钱包维度 |
| 收到付款的创作者 | 10+ | 收款钱包地址数 |

---

## 13. 开发里程碑

### Day 1-2：地基

- [ ] 项目初始化（Next.js + FastAPI）
- [ ] Circle SDK 集成（Wallets API）
- [ ] Agent Wallet 创建 + Arc testnet 充值
- [ ] 基本的 Web Search 功能（Serper API）
- [ ] SQLite 数据库 + Schema 创建

### Day 3-4：核心 Agent

- [ ] Source Evaluator（LLM 相关性评估）
- [ ] 预算分配算法
- [ ] x402 探测逻辑（发送请求 → 解析 402 header）
- [ ] Circle Gateway 纳米支付执行
- [ ] 付费内容获取 + 缓存

### Day 5-6：Source Registry + x402 封装

- [ ] 20 个 RSSHub Feed 注册入库
- [ ] x402 包装服务（将普通 HTTP URL 包装成 402-protected 端点）
- [ ] 创作者注册接口

### Day 7-8：答案生成 + UI

- [ ] AnswerGenerator（基于付费内容生成 + 引用标注）
- [ ] 前端搜索页面
- [ ] 实时 SSE 支付流
- [ ] 支付记录展示组件

### Day 9-10：Traction 冲刺

- [ ] 部署到生产环境（Railway + Vercel）
- [ ] 发布到社交媒体、Discord
- [ ] 真实用户测试 + Bug 修复
- [ ] 监控 + 告警

### Day 11-12：打磨 & 提交

- [ ] 创作者仪表盘
- [ ] 全局统计页面
- [ ] 视频 Demo 录制（Loom，< 3分钟）
- [ ] GitHub README 完善
- [ ] 提交表单填写

### Day 13-14：缓冲

- [ ] 追加 traction 冲刺
- [ ] 代码清理
- [ ] 备用方案准备

---

## 14. 风险与应对

| 风险 | 概率 | 应对方案 |
|------|------|---------|
| Arc testnet 不稳定 | 中 | 本地 mock 支付 + 真实环境视频演示 |
| LLM API 成本过高 | 中 | 缓存 + 降级到更便宜的模型 |
| 真实用户不够 | 高 | 提前 1 周开始拉用户；创作者收款截图传播 |
| x402 集成复杂 | 中 | 直接 fork `circlefin/arc-nanopayments` |
| 创作者注册困难 | 中 | 允许"代持钱包"（运营先代持，后转给作者） |

---

## 15. 提交材料清单

### 必须提交

- [ ] GitHub 公开仓库（含完整代码 + README）
- [ ] Loom 视频（< 3分钟，展示：提问 → Agent 决策 → 支付 → 答案 → 链上验证）
- [ ] 真实用户数和付款用户数（诚实填写）

### 强烈建议

- [ ] Live 产品链接（部署到 Vercel/Railway）
- [ ] Arc 链上支付记录截图（可在 Arc Explorer 验证）
- [ ] 创作者收款截图

### 视频 Demo 脚本（2分30秒）

```
[00:00-00:20] 问题引入
"AI 每天引用数亿篇文章，创作者收到$0。Praeco 改变这件事。"

[00:20-01:00] 产品演示
- 输入问题：「最新的 AI Agent 架构趋势」
- 实时展示 Agent 决策："正在评估来源... 找到3个高质量来源... 付费引用 $0.001..."
- 展示答案 + 引用列表 + 每笔 tx_hash

[01:00-01:30] 链上验证
- 点击 tx_hash → Arc Explorer 验证真实支付
- 展示创作者钱包余额更新

[01:30-02:00] 创作者视角
- creator dashboard：收到 X 笔引用费，共 $Y
- "我什么都没做，文章写出来就有人付钱了"

[02:00-02:30] 技术亮点
- Circle Stack 全栈使用（Gateway/x402/Wallets/Contracts）
- Agent 自主决策日志
- 对 Hackathon thesis 的直接回应："Herald paid for every retelling"
```

---

*文档版本：v1.0 | 2026-06-16 | Praeco Team*
