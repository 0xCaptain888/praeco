#!/usr/bin/env python3
"""
Praeco Setup — Agent Wallet Creator
Creates the Praeco agent wallet on Arc blockchain via Circle API.

Run: python scripts/setup_wallet.py
"""
import asyncio
import os
import sys
import httpx
import json

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

CIRCLE_API_KEY = os.getenv("CIRCLE_API_KEY", "")
CIRCLE_BASE = "https://api.circle.com/v1"


async def create_agent_wallet():
    """Create Praeco's agent wallet via Circle API."""
    
    print("🏛️  Praeco Agent Wallet Setup")
    print("=" * 50)

    if not CIRCLE_API_KEY or CIRCLE_API_KEY.startswith("your-"):
        print("\n⚠️  CIRCLE_API_KEY not configured.")
        print("   1. Get your API key at https://developers.circle.com")
        print("   2. Add to .env: CIRCLE_API_KEY=your-key-here")
        print("   3. Re-run this script")
        print()
        print("🎯 Demo Mode: Using placeholder wallet addresses for development")
        demo_wallet = {
            "id": "demo-wallet-id-" + os.urandom(4).hex(),
            "address": "0x" + os.urandom(20).hex(),
            "network": "arc-testnet",
        }
        _update_env(demo_wallet)
        return demo_wallet

    print(f"\n🔑 Using Circle API key: {CIRCLE_API_KEY[:8]}...")
    print("⛓️  Network: Arc Testnet")
    print()

    import uuid

    async with httpx.AsyncClient() as client:
        # Step 1: Create a wallet set
        print("1. Creating wallet set...")
        wallet_set_resp = await client.post(
            f"{CIRCLE_BASE}/w3s/walletSets",
            headers={
                "Authorization": f"Bearer {CIRCLE_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "idempotencyKey": str(uuid.uuid4()),
                "name": "praeco-agent-wallets",
            }
        )

        if wallet_set_resp.status_code not in (200, 201):
            print(f"❌ Wallet set creation failed: {wallet_set_resp.status_code}")
            print(wallet_set_resp.text)
            # Try direct wallet creation
            wallet_set_id = None
        else:
            wallet_set_id = wallet_set_resp.json().get("data", {}).get("walletSet", {}).get("id")
            print(f"   ✅ Wallet set created: {wallet_set_id}")

        # Step 2: Create agent wallet
        print("2. Creating agent wallet on Arc...")

        payload = {
            "idempotencyKey": str(uuid.uuid4()),
            "blockchains": ["ARB"],  # Arc uses ARB as blockchain identifier
            "count": 1,
            "accountType": "EOA",
        }
        if wallet_set_id:
            payload["walletSetId"] = wallet_set_id

        wallet_resp = await client.post(
            f"{CIRCLE_BASE}/w3s/wallets",
            headers={
                "Authorization": f"Bearer {CIRCLE_API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

        if wallet_resp.status_code not in (200, 201):
            print(f"❌ Wallet creation failed: {wallet_resp.status_code}")
            print(wallet_resp.text[:500])
            
            print("\n🎯 Falling back to demo wallet addresses...")
            demo_wallet = {
                "id": "demo-" + os.urandom(4).hex(),
                "address": "0x" + os.urandom(20).hex(),
            }
            _update_env(demo_wallet)
            return demo_wallet

        wallet_data = wallet_resp.json().get("data", {})
        wallets = wallet_data.get("wallets", [])
        
        if not wallets:
            print("❌ No wallets returned from API")
            return None

        wallet = wallets[0]
        wallet_id = wallet.get("id")
        wallet_address = wallet.get("address")

        print(f"   ✅ Agent wallet created!")
        print(f"   ID:      {wallet_id}")
        print(f"   Address: {wallet_address}")

    # Step 3: Fund wallet from testnet faucet
    print("\n3. Requesting testnet USDC from faucet...")
    print("   Visit: https://faucet.arc.network")
    print(f"   Wallet: {wallet_address}")
    print("   Request USDC test tokens (10 USDC recommended)")

    # Step 4: Update .env
    wallet_info = {"id": wallet_id, "address": wallet_address}
    _update_env(wallet_info)

    print("\n✅ Setup complete!")
    print("   Next steps:")
    print("   1. Get testnet USDC from https://faucet.arc.network")
    print("   2. Run: python scripts/seed_sources.py")
    print("   3. Run: uvicorn app.main:app --reload")

    return wallet_info


def _update_env(wallet_info: dict):
    """Update .env file with wallet information."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    
    if not os.path.exists(env_path):
        env_path = ".env"

    # Read existing .env
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            lines = f.readlines()
    else:
        lines = []

    # Update or add wallet lines
    wallet_id = wallet_info.get("id", "")
    wallet_address = wallet_info.get("address", "")

    new_lines = []
    found_id = False
    found_address = False

    for line in lines:
        if line.startswith("AGENT_WALLET_ID="):
            new_lines.append(f"AGENT_WALLET_ID={wallet_id}\n")
            found_id = True
        elif line.startswith("AGENT_WALLET_ADDRESS="):
            new_lines.append(f"AGENT_WALLET_ADDRESS={wallet_address}\n")
            found_address = True
        else:
            new_lines.append(line)

    if not found_id:
        new_lines.append(f"AGENT_WALLET_ID={wallet_id}\n")
    if not found_address:
        new_lines.append(f"AGENT_WALLET_ADDRESS={wallet_address}\n")

    with open(env_path, "w") as f:
        f.writelines(new_lines)

    print(f"\n💾 Updated .env:")
    print(f"   AGENT_WALLET_ID={wallet_id}")
    print(f"   AGENT_WALLET_ADDRESS={wallet_address}")


if __name__ == "__main__":
    asyncio.run(create_agent_wallet())
