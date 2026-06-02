"""
Configuration for Token Sniper Bot
"""

# ─── Telegram ────────────────────────────────────
TELEGRAM_BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
TELEGRAM_CHAT_ID = "YOUR_CHAT_ID"

# ─── Wallet & Security ───────────────────────────
# Your private key in base58 format
# WARNING: Keep this secret! Never commit to Git!
PRIVATE_KEY_BASE58 = "YOUR_PRIVATE_KEY_BASE58"

# ─── Snipe Settings ─────────────────────────────
# Amount of SOL to use for sniping (set to 0 to disable auto-snipe)
SNIPE_AMOUNT_SOL = 0.0  # 0 = alerts only, no auto-buy

# Maximum slippage in percentage
MAX_SLIPPAGE = 5.0  # 5% — increase for volatile tokens

# ─── Programs to Monitor ────────────────────────
# Raydium, Meteora, Pump.fun program IDs
TARGET_PROGRAM_IDS = [
    "CAMMCzo5YL8w4VFFebKV8Lb1nXFCcLsP4x8zqkMRV2cX",  # Raydium
    "LBUZKhFuPBCG7r3T2eV8nGkMnG3G5Zf3a9VZm3M5qQV",  # Meteora
    "675kPX9MHTjS2zt1qfr1NYHuzeLXfRM9yZNTJq3gP8X",  # Raydium CLMM
    "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P",  # Pump.fun
]

# ─── Settings ───────────────────────────────────
CHECK_INTERVAL = 5  # seconds between scans (aggressive = faster detection)

# ─── Solana RPC ─────────────────────────────────
# Use premium RPC for production (Helius/Alchemy/QuickNode recommended)
RPC_URL = "https://api.mainnet-beta.solana.com"

# ─── Alert Settings ─────────────────────────────
# Send Telegram alert for every new token detected
SEND_ALERTS = True