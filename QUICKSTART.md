# MaffFx Quick Start Guide

Get your MaffFx trading signals bot running in 5 minutes!

## 🚀 Quick Setup (Windows)

### 1. Run Automated Setup
```powershell
.\start.ps1 setup
```

### 2. Configure Your Bot
Edit `.env` file with your settings:
```env
# Required: Get from @BotFather on Telegram
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHANNEL_ID=@your_channel_name

# Required: Generate a random secret key
SECRET_KEY=your_long_random_secret_key
JWT_SECRET=your_jwt_secret_for_tokens

# Optional: Add trading API keys for live data
OANDA_API_KEY=your_oanda_api_key
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key

# Optional: Add payment processing
STRIPE_SECRET_KEY=your_stripe_secret_key
```

### 3. Start the Bot
```powershell
.\start.ps1 run
```

## 📱 Telegram Setup

### Create Your Channel
1. Open Telegram, create a new channel
2. Set name to "Your Forex Signals" (or preferred name)
3. Set username (e.g., @your_signals)
4. Make it public and add description

### Create Your Bot
1. Message [@BotFather](https://t.me/botfather)
2. Send `/newbot`
3. Choose name: "Your Bot Name"
4. Choose username: @your_bot_username
5. Copy the token to your `.env` file

### Connect Bot to Channel
1. Add your bot to the channel as administrator
2. Give it permission to post messages
3. Test with `/start` command

## 🔧 Minimal Configuration

For testing, you only need:
```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHANNEL_ID=@your_channel
SECRET_KEY=any-long-random-string-here-123456789
JWT_SECRET=another-random-string-987654321
DATABASE_URL=sqlite:///maffx.db
```

## ✅ Verify Setup

1. **Check bot responds**: Send `/start` to your bot
2. **Test signal generation**: Bot will post test signals during trading hours
3. **Monitor logs**: Check `logs/maffx.log` for any errors

## 🎯 What You Get

- **Professional signal format** with entry, SL, TP
- **Automated posting** during London/NY sessions  
- **Risk management** with proper R:R ratios
- **Performance tracking** and daily summaries
- **Subscription system** ready for monetization

## 📈 Going Live

1. **Get API keys** for live market data (OANDA recommended)
2. **Set up payments** with Stripe/PayPal for subscriptions
3. **Deploy to server** using Docker or VPS
4. **Monitor performance** and adjust settings

## 🆘 Common Issues

**Bot not posting signals?**
- Check market hours (7:00-21:00 UTC, Mon-Fri)
- Verify API keys in `.env`
- Check logs for errors

**Permission errors?**
- Make sure bot is admin in channel
- Check bot has "Post Messages" permission

**Database errors?**
- Run `.\start.ps1 init-db` to reinitialize
- Check database URL in `.env`

## 📚 Next Steps

- Read full setup guide: `docs/SETUP.md`
- See signal examples: `docs/EXAMPLE_SIGNALS.md`  
- Customize templates: `templates/signal_templates.py`
- Add custom indicators: `analysis/market_analyzer.py`

## 💬 Support

- Check logs: `logs/maffx.log`
- Test components individually
- Verify configuration step by step

---

**Ready to make money with professional forex signals? Let's go! 🚀**
