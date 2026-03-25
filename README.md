# SMTPIUM SAAS - Email Marketing Platform

Multi-tenant email marketing platform with Brevo API integration.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Locally
```bash
python app.py
```

Open http://localhost:5000

### 3. Default Admin Login
- **Email:** admin@smtpium.com
- **Password:** admin123

---

## 📦 Deploy to Render.com (FREE)

### Step 1: Create GitHub Repository
1. Create a new repository on GitHub
2. Push this code to your repository

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/smtpium-saas.git
git push -u origin main
```

### Step 2: Create Render Account
1. Go to https://render.com
2. Sign up with your GitHub account

### Step 3: Create Web Service
1. Click "New +" → "Web Service"
2. Connect your GitHub repository
3. Configure:
   - **Name:** smtpium-saas (or your preferred name)
   - **Region:** Choose closest to you
   - **Branch:** main
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Instance Type:** Free

### Step 4: Add PostgreSQL Database
1. Click "New +" → "PostgreSQL"
2. Choose the Free plan
3. Copy the "Internal Database URL"

### Step 5: Set Environment Variables
In your Web Service settings, add:
- `DATABASE_URL` = (your PostgreSQL URL from Step 4)
- `SECRET_KEY` = (generate a random string, e.g., your-secret-key-here)

### Step 6: Deploy
Click "Create Web Service" and wait for deployment.

Your app will be available at: `https://your-app-name.onrender.com`

---

## 🔧 Configure Brevo Webhooks

After deployment, configure webhooks in your Brevo account:

1. Go to Brevo Dashboard → Settings → Webhooks
2. Add webhook URL: `https://your-app.onrender.com/webhook/events/USER_ID`
3. Select events: Opens, Clicks, Bounces, Unsubscribes

---

## 👤 User Workflow

1. **Sign Up** - Create account with email verification
2. **Configure Settings** - Add Brevo API key and sender info
3. **Create Templates** - Add 3 subjects and 3 HTML bodies
4. **Create Campaign** - Use template or custom content
5. **Add Contacts** - Paste emails or upload CSV
6. **Send Campaign** - Emails sent via your Brevo account
7. **Track Analytics** - View opens, clicks, bounces

---

## 👨‍💼 Admin Features

- View all users and their statistics
- Block/unblock users
- Delete users and their data
- View all campaigns
- View all events (opens, clicks, bounces)
- Global analytics dashboard

---

## 📁 Project Structure

```
smtpium-saas/
├── app.py                 # Main Flask application
├── models.py              # Database models
├── requirements.txt       # Python dependencies
├── routes/
│   ├── auth.py           # Authentication
│   ├── campaigns.py      # Campaign management
│   ├── templates.py      # Template management
│   ├── analytics.py      # Analytics
│   ├── settings.py       # User settings
│   ├── webhooks.py       # Tracking webhooks
│   └── admin.py          # Admin panel
├── templates/            # HTML templates
├── static/
│   ├── css/style.css    # Dark theme styles
│   └── js/app.js        # JavaScript
└── README.md
```

---

## 🔐 Security Notes

1. Change the default admin password after first login
2. Use a strong SECRET_KEY in production
3. Enable HTTPS (automatic on Render)
4. Consider adding rate limiting for production use

---

## 💡 Features

- ✅ Multi-tenant architecture
- ✅ Email verification on signup
- ✅ Brevo API & SMTP support
- ✅ Random subject/body selection (A/B testing)
- ✅ Email tracking (opens, clicks, bounces)
- ✅ Hard/Soft bounce classification
- ✅ Template management
- ✅ CSV contact upload
- ✅ Real-time analytics
- ✅ Admin dashboard
- ✅ Dark theme UI
- ✅ Responsive design

---

## 📞 Support

For issues or questions, create an issue on GitHub.

---

**Made with ❤️ by SMTPIUM**
