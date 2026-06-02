"""
Token Sniper Bot
Monitor for new token launches and auto-buy when liquidity is detected.
Supports: Raydium, Meteora, Pump.fun
"""

import requests
import time
import json
import logging
import base58
from datetime import datetime
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.commitment import Confirmed
from solana.rpc.api import Client as SolanaClient
from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    PRIVATE_KEY_BASE58,
    RPC_URL,
    TARGET_PROGRAM_IDS,
    SNIPE_AMOUNT_SOL,
    MAX_SLIPPAGE,
    CHECK_INTERVAL
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger(__name__)


def get_sol_balance(client: SolanaClient, wallet: Pubkey) -> float:
    """Get SOL balance"""
    try:
        resp = client.get_balance(wallet)
        lamports = resp.value
        return lamports / 1e9
    except:
        return 0.0


def get_recent_signatures(program_id: str, limit: int = 10) -> list:
    """Get recent signatures for a program (new token launches)"""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getSignaturesForAddress",
        "params": [
            program_id,
            {"limit": limit}
        ]
    }
    try:
        resp = requests.post(RPC_URL, json=payload, timeout=10)
        data = resp.json()
        return data.get("result", [])
    except Exception as e:
        logger.error(f"Signature fetch error: {e}")
        return []


def get_transaction_details(sig: str) -> dict:
    """Get full transaction details"""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTransaction",
        "params": [
            sig,
            {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}
        ]
    }
    try:
        resp = requests.post(RPC_URL, json=payload, timeout=10)
        return resp.json().get("result", {})
    except:
        return {}


def parse_token_transfer(tx_data: dict) -> dict:
    """
    Parse token transfer from transaction.
    Returns mint address, amount, destination if found.
    """
    try:
        msg = tx_data.get("transaction", {}).get("message", {})
        instructions = msg.get("instructions", [])
        
        for ix in instructions:
            program_id = ix.get("programId", "")
            
            # Token program transfers
            if program_id == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA":
                parsed = ix.get("parsed", {})
                if parsed.get("type") == "transfer":
                    info = parsed.get("info", {})
                    return {
                        "type": "transfer",
                        "mint": info.get("mint", ""),
                        "source": info.get("source", ""),
                        "destination": info.get("destination", ""),
                        "amount": int(info.get("amount", 0))
                    }
            
            # Raydium / Meteora pool creation detection
            if program_id in [
                "CAMMCzo5YL8w4VFFebKV8Lb1nXFCcLsP4x8zqkMRV2cX",  # Raydium
                "LBUZKhFuPBCG7r3T2eV8nGkMnG3G5Zf3a9VZm3M5qQV",  # Meteora
                "675kPX9MHTjS2zt1qfr1NYHuzeLXfRM9yZNTJq3gP8X",  # Raydium CLMM
            ]:
                return {
                    "type": "pool_creation",
                    "program_id": program_id,
                    "accounts": ix.get("accounts", [])
                }
                
        return {}
    except Exception as e:
        logger.error(f"Parse error: {e}")
        return {}


def detect_new_tokens_from_pumpfun() -> list:
    """
    Monitor Pump.fun for new token launches.
    Pump.fun creates tokens on-schain, we detect via program interactions.
    """
    # Pump.fun program ID
    pump_program = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"
    
    signatures = get_recent_signatures(pump_program, limit=20)
    
    new_tokens = []
    for sig_info in signatures:
        sig = sig_info.get("signature", "")
        
        # Skip if already processed (basic dedup)
        tx_data = get_transaction_details(sig)
        parsed = parse_token_transfer(tx_data)
        
        if parsed:
            new_tokens.append({
                "signature": sig,
                "type": parsed.get("type"),
                "mint": parsed.get("mint", ""),
                "timestamp": sig_info.get("blockTime", 0),
                "slot": sig_info.get("slot", 0)
            })
    
    return new_tokens


def build_swap_transaction(mint: str, amount_sol: float, wallet: Keypair, 
                           client: SolanaClient) -> dict:
    """
    Build a swap transaction for buying a new token.
    This is a simplified version — real implementation needs Jupiter API
    for quote and Raydium/Meteora SDK for execution.
    """
    try:
        # Get Jupiter quote for swapping SOL to the token
        amount_lamports = int(amount_sol * 1e9)
        
        # Jupiter swap API
        quote_resp = requests.get(
            f"https://api.jup.ag/swap/v1/quote",
            params={
                "inputMint": "SOL",
                "outputMint": mint,
                "amount": amount_lamports,
                "slippageBps": int(MAX_SLIPPAGE * 100),  # Convert % to bps
            },
            timeout=10
        )
        
        if quote_resp.status_code != 200:
            logger.error(f"Quote failed: {quote_resp.status_code}")
            return None
        
        quote_data = quote_resp.json()
        
        # Get swap instruction from Jupiter
        swap_payload = {
            "quoteResponse": quote_data,
            "userPublicKey": str(wallet.pubkey()),
        }
        
        swap_resp = requests.post(
            "https://api.jup.ag/swap/v1/swap",
            json=swap_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if swap_resp.status_code != 200:
            logger.error(f"Swap build failed: {swap_resp.status_code}")
            return None
        
        swap_data = swap_resp.json()
        
        return {
            "swap_transaction": swap_data.get("swapTransaction"),
            "estimated_price": quote_data.get("outAmount", 0),
            "price_impact": quote_data.get("priceImpactPct", 0),
        }
        
    except Exception as e:
        logger.error(f"Build swap error: {e}")
        return None


def execute_swap(swap_tx: str, wallet: Keypair, client: SolanaClient) -> dict:
    """Execute a pre-built swap transaction"""
    try:
        # Deserialize and send
        from solders.transaction import Transaction
        
        tx = Transaction.from_bytes(base58.b58decode(swap_tx))
        
        # Send transaction
        resp = client.send_transaction(
            tx,
            wallet,
            opts={"preflight_commit": Confirmed}
        )
        
        return {
            "success": True,
            "signature": resp.value,
            "explorer_url": f"https://solscan.io/tx/{resp.value}"
        }
        
    except Exception as e:
        logger.error(f"Execute swap error: {e}")
        return {"success": False, "error": str(e)}


def send_telegram_message(message: str):
    """Send Telegram alert"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        logger.error(f"Telegram error: {e}")


def format_large_number(value: float) -> str:
    """Format with K/M suffix"""
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    elif abs(value) >= 1_000:
        return f"${value/1_000:.2f}K"
    return f"${value:.2f}"


def print_snipe_status(checked: int, new_tokens: list, balance: float, last_action: str):
    """Print sniper status display"""
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║              🎯 TOKEN SNIPER BOT                          ║
╠═══════════════════════════════════════════════════════════╣
║ 📊 Tokens Checked:    {checked:<10}                           ║
║ 🆕 New Tokens Found:  {len(new_tokens):<10}                           ║
║ 💰 SOL Balance:        {balance:<10.4f}                           ║
║ ⏰ Last Action:        {last_action:<28}           ║
╚═══════════════════════════════════════════════════════════╝
    """)


def main():
    logger.info("🎯 Token Sniper Bot started!")
    logger.info(f"Snipe amount: {SNIPE_AMOUNT_SOL} SOL")
    logger.info(f"Max slippage: {MAX_SLIPPAGE}%")
    logger.info(f"Monitoring programs: {len(TARGET_PROGRAM_IDS)}")
    logger.info("-" * 40)
    
    # Initialize Solana client
    client = SolanaClient(RPC_URL)
    
    # Load wallet
    try:
        private_key_bytes = base58.b58decode(PRIVATE_KEY_BASE58)
        wallet = Keypair.from_bytes(list(private_key_bytes))
        wallet_addr = str(wallet.pubkey())
        logger.info(f"Wallet loaded: {wallet_addr[:6]}...{wallet_addr[-4:]}")
    except Exception as e:
        logger.error(f"Failed to load wallet: {e}")
        logger.error("Check your PRIVATE_KEY_BASE58 in config.py")
        return
    
    checked_count = 0
    processed_signatures = set()
    last_action = "None"
    
    while True:
        try:
            # Check SOL balance
            balance = get_sol_balance(client, wallet.pubkey())
            
            # Scan for new tokens from each program
            all_new_tokens = []
            
            for program_id in TARGET_PROGRAM_IDS:
                sigs = get_recent_signatures(program_id, limit=20)
                
                for sig_info in sigs:
                    sig = sig_info.get("signature", "")
                    
                    if sig in processed_signatures:
                        continue
                    
                    processed_signatures.add(sig)
                    checked_count += 1
                    
                    tx_data = get_transaction_details(sig)
                    parsed = parse_token_transfer(tx_data)
                    
                    if parsed and parsed.get("mint"):
                        all_new_tokens.append({
                            "sig": sig,
                            "mint": parsed.get("mint"),
                            "program": program_id,
                            "slot": sig_info.get("slot", 0),
                            "timestamp": sig_info.get("blockTime", 0)
                        })
            
            if all_new_tokens:
                logger.info(f"🆕 Found {len(all_new_tokens)} new token interactions!")
                
                for token in all_new_tokens[:3]:  # Limit to 3 per cycle
                    mint = token["mint"]
                    logger.info(f"  → Mint: {mint[:8]}... | Program: {token['program'][:8]}...")
                    
                    # Send Telegram alert
                    msg = f"🎯 <b>New Token Detected!</b>\n"
                    msg += f"🪙 Mint: <code>{mint[:12]}...</code>\n"
                    msg += f"📦 Program: {token['program'][:12]}...\n"
                    msg += f"🔗 <a href='https://solscan.io/tx/{token['sig']}'>View TX</a>\n"
                    send_telegram_message(msg)
                    
                    # Auto-snipe if configured
                    if SNIPE_AMOUNT_SOL > 0 and balance >= SNIPE_AMOUNT_SOL:
                        logger.info(f"🎯 Attempting to snipe {mint[:8]}...")
                        
                        swap_data = build_swap_transaction(
                            mint, SNIPE_AMOUNT_SOL, wallet, client
                        )
                        
                        if swap_data:
                            result = execute_swap(
                                swap_data["swap_transaction"],
                                wallet, client
                            )
                            
                            if result.get("success"):
                                last_action = f"BOUGHT {SNIPE_AMOUNT_SOL} SOL"
                                logger.info(f"✅ Snipe success! TX: {result['signature'][:16]}...")
                                send_telegram_message(
                                    f"✅ <b>Snipe Executed!</b>\n"
                                    f"🪙 Bought {SNIPE_AMOUNT_SOL} SOL of token\n"
                                    f"🔗 <a href='{result['explorer_url']}'>View TX</a>"
                                )
                            else:
                                last_action = "SNIPE FAILED"
                                logger.warning(f"❌ Snipe failed: {result.get('error')}")
                        else:
                            last_action = "NO QUOTE"
                    else:
                        last_action = f"SKIP (balance: {balance:.2f})"
            
            # Display status
            print_snipe_status(checked_count, all_new_tokens, balance, last_action)
            
            time.sleep(CHECK_INTERVAL)
            
        except KeyboardInterrupt:
            logger.info("⏹ Bot stopped.")
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            time.sleep(30)


if __name__ == "__main__":
    print("""
🎯 ═══════════════════════════════════ 🎯
     TOKEN SNIPER BOT — Solana Edition
🎯 ═══════════════════════════════════ 🎯
    """)
    main()