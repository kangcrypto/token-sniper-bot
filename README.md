# 🎯 Token Sniper Bot — Solana Edition

Monitor for new token launches on Raydium, Meteora, and Pump.fun. Get instant Telegram alerts and optionally auto-buy new tokens before they pump.

![Sniper](https://img.shields.io/badge/Sniper-Bot-red) ![Python](https://img.shields.io/badge/Python-3.9+-blue) ![Solana](https://img.shields.io/badge/Solana-DeFi-purple)

## ⚠️ DISCLAIMER

**This bot is for educational purposes.** Token sniping is risky:
- Impermanent loss
- Rug pulls (token creators can drain liquidity)
- Failed transactions due to congestion
- You could buy tokens that immediately dump

**Use at your own risk.** DYOR!

## Features

- 🎯 **Multi-program monitoring** — Raydium, Meteora, Pump.fun
- 📱 **Instant Telegram alerts** — Know about new tokens in seconds
- 🤖 **Auto-buy capability** — Execute trades automatically when configured
- 🔗 **Direct explorer links** — Solscan transaction links in alerts
- ⚡ **Fast detection** — 5-second scan interval

## Quick Start

### 1. Install

```bash
pip install -r requirements.txt
```

### 2. Configure `config.py`

```python
# Telegram
TELEGRAM_BOT_TOKEN = "6123456789:AAFxxxxxxxxxxxx"
TELEGRAM_CHAT_ID = "123456789"

# Your wallet private key (base58)
PRIVATE_KEY_BASE58 = "yourPrivateKeyHere123456789..."

# Snipe settings (0 = alerts only, no buy)
SNIPE_AMOUNT_SOL = 0.0  # Set to 0.1 to auto-buy with 0.1 SOL

# Slippage tolerance (%)
MAX_SLIPPAGE = 5.0
```

### 3. Run (Alert Mode — No Auto-Buy)

```bash
python main.py
```

### 4. Run (Auto-Snipe Mode)

```bash
# Edit config.py:
SNIPE_AMOUNT_SOL = 0.1  # Use 0.1 SOL per snipe

python main.py
```

## Example Alert

```
🎯 New Token Detected!

🪙 Mint: 7nE3...9Xk2
📦 Program: Raydium
🔗 View TX: https://solscan.io/tx/...
```

## How It Works

1. **Scan** — Every 5 seconds, check recent transactions on target programs
2. **Detect** — Identify new token minting/liquidity creation
3. **Alert** — Send Telegram notification with token details
4. **Snipe** — (Optional) Execute Jupiter swap to buy the token

## Finding New Tokens

Tokens are detected by monitoring:
- `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` — Token program
- `CAMMCzo5YL8w4VFFebKV8Lb1nXFCcLsP4x8zqkMRV2cX` — Raydium
- `LBUZKhFuPBCG7r3T2eV8nGkMnG3G5Zf3a9VZm3M5qQV` — Meteora
- `6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P` — Pump.fun

## Display Output

```
╔═══════════════════════════════════════════════════════════╗
║              🎯 TOKEN SNIPER BOT                          ║
╠═══════════════════════════════════════════════════════════╣
║ 📊 Tokens Checked:    142                                  ║
║ 🆕 New Tokens Found:  3                                    ║
║ 💰 SOL Balance:        5.2340                              ║
║ ⏰ Last Action:        BOUGHT 0.1 SOL                      ║
╚═══════════════════════════════════════════════════════════╝
```

## Security Best Practices

1. **Use a fresh wallet** — Don't use your main trading wallet
2. **Set SNIPE_AMOUNT_SOL low** — Only risk what you can afford to lose
3. **Monitor** — Watch the bot and be ready to manually sell
4. **Never commit private keys** — Use environment variables

```python
import os
PRIVATE_KEY_BASE58 = os.getenv("SNIPER_WALLET_KEY")
```

## Troubleshooting

**"Failed to load wallet"**
- Check that `PRIVATE_KEY_BASE58` is correct
- Ensure it starts with correct base58 characters

**"Quote failed"**
- The token might be new and not have Jupiter liquidity yet
- Try increasing slippage

**"Swap build failed"**
- Network congestion or Jupiter API issues
- Check RPC URL

## License

MIT — Use freely, but remember: you're responsible for your own trades.