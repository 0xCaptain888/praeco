"""
Praeco Payment Executor
Handles x402 payment flow via Circle Gateway on Arc blockchain.
"""
import logging
import uuid
import httpx
from dataclasses import dataclass
from typing import Optional
from datetime import datetime

from app.config import settings
from app.agent.answer_generator import PaidContent

logger = logging.getLogger(__name__)


@dataclass
class X402PaymentDetails:
    """Parsed from 402 response headers."""
    recipient_wallet: str
    amount_usdc: float
    currency: str = "USDC"
    network: str = "arc"
    description: str = ""


@dataclass
class PaymentReceipt:
    """Result of a successful payment."""
    tx_hash: str
    amount_usdc: float
    recipient_wallet: str
    arc_block: Optional[int]
    timestamp: datetime
    arc_explorer_url: str


class CircleGatewayClient:
    """
    Client for Circle's Gateway nanopayments API.
    Handles x402 payment flow:
    1. Probe URL → get 402 with payment requirements
    2. Execute Gateway payment
    3. Re-fetch with payment proof
    """

    CIRCLE_BASE = "https://api.circle.com/v1"
    ARC_EXPLORER = "https://explorer.arc.network/tx"

    def __init__(self):
        self.api_key = settings.CIRCLE_API_KEY
        self.agent_wallet_id = settings.AGENT_WALLET_ID
        self.agent_wallet_address = settings.AGENT_WALLET_ADDRESS
        self._demo_mode = not (self.api_key and not self.api_key.startswith("your-"))

        if self._demo_mode:
            logger.warning("Circle API key not configured — running in DEMO mode")

    async def pay_and_fetch(
        self,
        url: str,
        expected_price_usd: float,
        creator_wallet: str,
    ) -> Optional[PaidContent]:
        """
        Full x402 payment flow:
        1. Probe URL to get payment requirements
        2. Execute Circle Gateway nanopayment
        3. Fetch content with payment proof

        Returns PaidContent or None if payment fails.
        """
        if self._demo_mode:
            return await self._demo_pay_and_fetch(url, expected_price_usd, creator_wallet)

        try:
            # Step 1: Probe URL
            payment_details = await self._probe_x402(url)
            if payment_details is None:
                # URL doesn't require payment — fetch directly
                content = await self._fetch_direct(url)
                return PaidContent(
                    url=url,
                    title=self._extract_title(content, url),
                    content=content,
                    amount_paid_usd=0.0,
                    tx_hash=None,
                    creator_wallet=creator_wallet,
                )

            # Validate price is within expected range
            if payment_details.amount_usdc > expected_price_usd * 2:
                logger.warning(
                    f"Source {url} price ${payment_details.amount_usdc:.4f} "
                    f"exceeds expected ${expected_price_usd:.4f} × 2. Skipping."
                )
                return None

            # Step 2: Execute payment
            receipt = await self._execute_payment(payment_details)
            if receipt is None:
                return None

            # Step 3: Fetch content with proof
            content = await self._fetch_with_proof(url, receipt)

            return PaidContent(
                url=url,
                title=self._extract_title(content, url),
                content=content,
                amount_paid_usd=receipt.amount_usdc,
                tx_hash=receipt.tx_hash,
                creator_wallet=payment_details.recipient_wallet,
            )

        except Exception as e:
            logger.error(f"Payment failed for {url}: {e}", exc_info=True)
            return None

    async def _probe_x402(self, url: str) -> Optional[X402PaymentDetails]:
        """Send initial request to check if URL requires payment."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, follow_redirects=True)

            if resp.status_code == 402:
                return self._parse_x402_headers(resp.headers)
            elif resp.status_code == 200:
                return None  # Free content
            else:
                logger.warning(f"Unexpected status {resp.status_code} for {url}")
                return None

    def _parse_x402_headers(self, headers) -> X402PaymentDetails:
        """Parse x402 payment requirements from response headers."""
        # Standard x402 headers
        amount = float(headers.get("X-Payment-Amount", "0.001"))
        currency = headers.get("X-Payment-Currency", "USDC")
        recipient = headers.get("X-Payment-Recipient", settings.AGENT_WALLET_ADDRESS)
        network = headers.get("X-Payment-Network", "arc")
        description = headers.get("X-Payment-Description", "Content citation fee")

        return X402PaymentDetails(
            recipient_wallet=recipient,
            amount_usdc=amount,
            currency=currency,
            network=network,
            description=description,
        )

    async def _execute_payment(self, details: X402PaymentDetails) -> Optional[PaymentReceipt]:
        """Execute Circle Gateway nanopayment."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.CIRCLE_BASE}/w3s/transactions/transfer",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "idempotencyKey": str(uuid.uuid4()),
                    "walletId": self.agent_wallet_id,
                    "destinationAddress": details.recipient_wallet,
                    "amounts": [str(details.amount_usdc)],
                    "feeLevel": "MEDIUM",
                    "tokenId": "USDC",
                    "blockchain": "ARC",
                },
            )

            if resp.status_code not in (200, 201):
                logger.error(f"Circle payment API error: {resp.status_code} {resp.text}")
                return None

            data = resp.json()
            tx_id = data.get("data", {}).get("id", str(uuid.uuid4()))
            tx_hash = data.get("data", {}).get("txHash", f"0x{uuid.uuid4().hex}")

            return PaymentReceipt(
                tx_hash=tx_hash,
                amount_usdc=details.amount_usdc,
                recipient_wallet=details.recipient_wallet,
                arc_block=data.get("data", {}).get("blockHeight"),
                timestamp=datetime.utcnow(),
                arc_explorer_url=f"{self.ARC_EXPLORER}/{tx_hash}",
            )

    async def _fetch_with_proof(self, url: str, receipt: PaymentReceipt) -> str:
        """Fetch content using payment proof in headers."""
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                url,
                headers={
                    "X-Payment-Proof": receipt.tx_hash,
                    "X-Payment-Network": "arc",
                },
                follow_redirects=True,
            )

            if resp.status_code == 200:
                return resp.text
            else:
                logger.warning(f"Content fetch failed after payment: {resp.status_code}")
                return f"[Content from {url} — payment confirmed: {receipt.tx_hash}]"

    async def _fetch_direct(self, url: str) -> str:
        """Fetch free content directly."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, follow_redirects=True)
            if resp.status_code == 200:
                return resp.text[:5000]  # Limit content size
            return ""

    async def _demo_pay_and_fetch(
        self, url: str, price_usd: float, creator_wallet: str
    ) -> PaidContent:
        """
        Demo mode: Simulate payment with fake tx hash.
        Used when Circle API is not configured.
        Allows demonstration of the full flow without real blockchain.
        """
        fake_tx = f"0x{uuid.uuid4().hex}{uuid.uuid4().hex[:8]}"
        
        logger.info(f"[DEMO] Simulated payment of ${price_usd:.4f} to {creator_wallet[:10]}...")

        # Try to fetch actual content for better demo experience
        try:
            content = await self._fetch_direct(url)
        except Exception:
            content = f"[Demo content from {url}]\n\nThis would contain the full article content after payment verification on Arc blockchain."

        return PaidContent(
            url=url,
            title=self._extract_title(content, url),
            content=content or f"Demo content from {url}",
            amount_paid_usd=price_usd,
            tx_hash=fake_tx,
            creator_wallet=creator_wallet,
        )

    @staticmethod
    def _extract_title(content: str, url: str) -> str:
        """Extract title from HTML content or use domain as fallback."""
        import re
        # Try to find <title> tag
        match = re.search(r"<title[^>]*>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()[:100]
        
        # Use domain as fallback
        from urllib.parse import urlparse
        return urlparse(url).netloc
