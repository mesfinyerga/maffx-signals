# 🚀 FREE Deployment Guide for MaffFx Bot

## 🆓 RENDER.COM (RECOMMENDED - 100% FREE)

### Step 1: Prepare Your Code
1. Create GitHub account (if you don't have one)
2. Create new repository called "maffx-signals"
3. Upload your project files to GitHub

### Step 2: Deploy to Render
1. Go to https://render.com
2. Sign up with GitHub (FREE account)
3. Click "New +" → "Web Service"
4. Connect your GitHub repository
5. Configure:
   - **Name:** maffx-signals-bot
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements-prod.txt`
   - **Start Command:** `python main.py`

### Step 3: Add Environment Variables
In Render dashboard, add these environment variables:
```
TELEGRAM_BOT_TOKEN=8372352778:AAETc5JMoAgSVyK8VDOLDddyEUw2eTLkTU8
TELEGRAM_CHANNEL_ID=@maffx_signals
SECRET_KEY=maffx_secret_key_12345_change_this_in_production
JWT_SECRET=maffx_jwt_secret_67890_change_this_in_production
DATABASE_URL=(Render will provide PostgreSQL URL automatically)
```

### Step 4: Deploy!
- Click "Create Web Service"
- Render will build and deploy automatically
- Your bot will be online 24/7!

---

## 🆓 ALTERNATIVE: FLY.IO

### Quick Deploy:
```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Deploy
fly launch
fly deploy
```

---

## 🆓 ALTERNATIVE: RAILWAY (Free Credits)

1. Go to https://railway.app
2. Sign up with GitHub
3. "Deploy from GitHub"
4. Select your repository
5. Add environment variables
6. Deploy!

---

## 📋 Pre-Deployment Checklist:
- ✅ Code uploaded to GitHub
- ✅ Environment variables ready
- ✅ Bot token working (already tested ✅)
- ✅ Database will be PostgreSQL (not SQLite)

## 💡 Tips:
- **Render FREE tier:** 750 hours/month (enough for 24/7)
- **Sleeps after 15 min idle:** Wakes up automatically when someone messages
- **Free PostgreSQL database:** Included with Render
- **Auto-deploys:** Push to GitHub = automatic deployment

## 🎯 Result:
Your MaffFx bot will run 24/7 for FREE and be accessible worldwide!

---

**NEXT:** Push your code to GitHub, then follow the Render steps above! 🚀
