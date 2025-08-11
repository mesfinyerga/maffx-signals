# MaffFx Setup Guide

This guide will walk you through setting up your professional MaffFx Telegram forex trading signals channel.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Telegram Setup](#telegram-setup)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [API Setup](#api-setup)
6. [Payment Integration](#payment-integration)
7. [Running the Bot](#running-the-bot)
8. [Deployment](#deployment)

## Prerequisites

- Python 3.8 or higher
- PostgreSQL database (or SQLite for testing)
- Telegram account
- API keys for trading data (OANDA, Alpha Vantage, or similar)
- Payment processor accounts (Stripe/PayPal)

## Telegram Setup

### 1. Create Telegram Channel

1. Open Telegram and create a new channel
2. Set channel name to "MaffFx Signals" (or your preferred name)
3. Set channel username to `@maffx_signals`
4. Make the channel public
5. Add a professional description and profile picture

### 2. Create Telegram Bot

1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Send `/newbot` command
3. Choose a name: "MaffFx Bot"
4. Choose a username: `@maffx_bot` (or similar)
5. Save the bot token provided by BotFather

### 3. Add Bot to Channel

1. Add your bot to the channel as an administrator
2. Give the bot permission to post messages
3. Get the channel ID using [@userinfobot](https://t.me/userinfobot)

### 4. Create Admin and Premium Groups (Optional)

1. Create a private group for admins
2. Create a private group for premium subscribers
3. Add your bot to both groups
4. Get the group IDs

## Installation

### 1. Clone and Setup

```bash
# Clone the repository (or extract the files)
cd maffx-signals

# Run setup script
python scripts/setup.py
```

### 2. Manual Installation

```bash
# Create virtual environment
python -m venv maffx_env
source maffx_env/bin/activate  # On Windows: maffx_env\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create directories
mkdir logs data backups
```

## Configuration

### 1. Environment Variables

Copy `config.env.example` to `.env` and configure:

```env
# Telegram Configuration
TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather
TELEGRAM_CHANNEL_ID=@maffx_signals
TELEGRAM_ADMIN_GROUP_ID=-123456789
TELEGRAM_PREMIUM_GROUP_ID=-987654321

# Database (PostgreSQL recommended for production)
DATABASE_URL=postgresql://username:password@localhost:5432/maffx_signals
# For testing with SQLite:
# DATABASE_URL=sqlite:///maffx.db

# Trading API Keys
OANDA_API_KEY=your_oanda_api_key
OANDA_ACCOUNT_ID=your_oanda_account_id
OANDA_ENVIRONMENT=practice  # or 'live'
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key

# Payment Configuration
STRIPE_SECRET_KEY=sk_live_your_stripe_secret_key
STRIPE_PUBLISHABLE_KEY=pk_live_your_stripe_publishable_key
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret

# Security
SECRET_KEY=your_long_random_secret_key
JWT_SECRET=your_jwt_secret_for_tokens
```

### 2. Database Setup

```bash
# Initialize database
python scripts/init_db.py
```

## API Setup

### 1. OANDA API (Recommended)

1. Sign up at [OANDA](https://www.oanda.com/account/tpa/personal_token)
2. Create a practice account
3. Generate API token
4. Note your account ID
5. For live trading, create a live account and update settings

### 2. Alpha Vantage API (Alternative)

1. Sign up at [Alpha Vantage](https://www.alphavantage.co/support/#api-key)
2. Get your free API key
3. For higher limits, consider premium plan

### 3. Yahoo Finance (Fallback)

Yahoo Finance is used as a fallback and requires no API key, but has limitations.

## Payment Integration

### 1. Stripe Setup

1. Create a [Stripe](https://stripe.com) account
2. Get your API keys from the dashboard
3. Create subscription products:
   - Monthly Plan: $29.99
   - Quarterly Plan: $79.99
   - Annual Plan: $299.99
4. Set up webhooks endpoint: `https://yourdomain.com/webhooks/stripe`

### 2. PayPal Setup

1. Create a [PayPal Developer](https://developer.paypal.com) account
2. Create a new app
3. Get Client ID and Secret
4. Set up subscription plans
5. Configure webhooks

## Running the Bot

### 1. Development Mode

```bash
# Activate virtual environment
source maffx_env/bin/activate

# Run the bot
python main.py
```

### 2. Test the Bot

1. Send `/start` to your bot
2. Check if the bot responds
3. Test commands: `/help`, `/signals`, `/status`
4. Verify signal generation works

### 3. Monitor Logs

```bash
# Watch logs in real-time
tail -f logs/maffx.log
```

## Deployment

### 1. Production Server Setup

#### Using Docker (Recommended)

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "main.py"]
```

```bash
# Build and run
docker build -t maffx-signals .
docker run -d --name maffx-bot --env-file .env maffx-signals
```

#### Using Systemd (Linux)

```ini
# /etc/systemd/system/maffx.service
[Unit]
Description=MaffFx Trading Signals Bot
After=network.target

[Service]
Type=simple
User=maffx
WorkingDirectory=/home/maffx/maffx-signals
Environment=PATH=/home/maffx/maffx-signals/maffx_env/bin
ExecStart=/home/maffx/maffx-signals/maffx_env/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable maffx
sudo systemctl start maffx
sudo systemctl status maffx
```

### 2. Environment Setup

#### Production Environment Variables

```env
# Update for production
OANDA_ENVIRONMENT=live
PAYPAL_ENVIRONMENT=live
LOG_LEVEL=INFO

# Use production database
DATABASE_URL=postgresql://user:pass@prod-db:5432/maffx_prod

# Production Stripe keys
STRIPE_SECRET_KEY=sk_live_...
STRIPE_PUBLISHABLE_KEY=pk_live_...
```

### 3. SSL and Webhooks

1. Set up SSL certificate for your domain
2. Configure webhook endpoints for payments
3. Test webhook delivery

### 4. Monitoring

1. Set up log rotation
2. Configure monitoring (Prometheus/Grafana)
3. Set up alerts for critical errors
4. Monitor performance metrics

## Security Considerations

1. **Environment Variables**: Never commit `.env` files
2. **API Keys**: Rotate keys regularly
3. **Database**: Use strong passwords and SSL connections
4. **Server**: Keep system updated and use firewall
5. **Backups**: Regular database backups
6. **Access**: Limit admin access to trusted users

## Troubleshooting

### Common Issues

1. **Bot not responding**
   - Check bot token
   - Verify bot is added to channel with admin rights
   - Check logs for errors

2. **No signals generated**
   - Verify API keys are correct
   - Check market hours
   - Review signal generation logic

3. **Database errors**
   - Check connection string
   - Verify database exists
   - Run init_db.py again

4. **Payment issues**
   - Verify webhook endpoints
   - Check API keys
   - Test in sandbox mode first

### Getting Help

- Check logs in `logs/maffx.log`
- Review configuration in `.env`
- Test individual components
- Contact support if needed

## Legal and Compliance

⚠️ **Important Legal Disclaimer**

1. **Financial Regulations**: Ensure compliance with local financial regulations
2. **Disclaimers**: Always include risk warnings in signals
3. **Terms of Service**: Create clear terms for subscribers
4. **Privacy Policy**: Comply with data protection laws
5. **Tax Obligations**: Understand tax implications of subscription revenue

## Next Steps

After successful setup:

1. Test all functionality thoroughly
2. Create marketing materials
3. Set up social media presence
4. Plan content strategy
5. Monitor performance and optimize

---

**Support**: For technical support, create an issue in the repository or contact the development team.
