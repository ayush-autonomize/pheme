# PHEME - Quick Reference Guide

## 🎬 What Happens When You Open Pheme?

```
1. Browser loads http://localhost:5173
                ↓
2. React app starts (App.tsx)
                ↓
3. Redux checks: "Am I authenticated?"
                ↓
          NO → Show LOGIN page
                ↓
          "Sign in with Keycloak" button
                ↓
          User enters username/password
                ↓
          Keycloak validates
                ↓
          Returns JWT token to React
                ↓
          Token stored in Redux store
                ↓
    YES → Show DASHBOARD
                ↓
    See: Open tickets, In progress, Resolved, Overdue
                ↓
    Can click: Tickets, Analytics, Schedule, Team
```

---

## 🏠 Pages & Their Purpose

| Page | URL | Purpose | What You Can Do |
|------|-----|---------|-----------------|
| **Login** | `/` | Authentication | Sign in with Keycloak |
| **Dashboard** | `/dashboard` | Overview | See metrics, recent tickets, on-call |
| **Tickets** | `/tickets` | Ticket Management | Create, view, search, filter tickets |
| **Ticket Detail** | `/tickets/:id` | Single Ticket | Update status, assign, comment, sync with JIRA |
| **Analytics** | `/analytics` | Performance Metrics | SLA compliance, response times, trends |
| **Schedule** | `/schedule` | On-Call Rotation | View and manage on-call assignments |
| **Team** | `/team` | Team Management | Add/remove members, assign roles |

---

## 🔄 How Integration Works

### **Slack Integration:**
```
Someone posts in Slack about a bug
    ↓
Pheme bot detects it
    ↓
Auto-creates ticket (PHM-001)
    ↓
Adds context from thread
    ↓
Posts notification back to Slack
    ↓
Updates shared
```

### **JIRA Integration:**
```
Support agent creates ticket in Pheme
    ↓
System creates corresponding JIRA issue
    ↓
Agent updates status in Pheme
    ↓
JIRA issue auto-updated
    ↓
Any JIRA comment syncs back to Pheme
```

### **AI Chatbot:**
```
User chats with AI in Pheme
    ↓
AI searches knowledge base (Qdrant)
    ↓
AI generates response with context
    ↓
User can ask AI to create a ticket
    ↓
AI calls backend tool to create
    ↓
Ticket created automatically
```

---

## 💾 Data Storage

| Data Type | Storage | Why |
|-----------|---------|-----|
| **Tickets, Team, Users** | PostgreSQL | Primary database, structured data |
| **Session, Cache** | Redis | Fast access, temporary data |
| **Knowledge Base** | Qdrant | Vector search, AI embeddings |
| **Token** | Browser (Redux) | Client-side authentication |

---

## 🔐 Security Layers

```
1. Frontend
   └─ Redux checks token exists
   └─ Redirects unauthenticated users to login

2. Authentication
   └─ Keycloak handles login
   └─ Issuesstrong JWT token

3. API (Backend)
   └─ Validates JWT on every request
   └─ Checks role permissions
   └─ Returns 401/403 if unauthorized

4. Database
   └─ User data isolated by role
   └─ Support agents can't see admin data
```

---

## 🎯 Key Features by Role

### **Support Agent**
- ✅ Create & manage tickets
- ✅ Update ticket status
- ✅ Chat with AI
- ✅ See JIRA & Slack syncs
- ❌ Can't manage team
- ❌ Can't manage roles

### **Admin**
- ✅ Everything support agents can do
- ✅ Manage team members
- ✅ Set user roles
- ✅ View analytics
- ✅ Configure integrations

### **Viewer**
- ✅ Read-only access
- ✅ See dashboard
- ✅ View tickets
- ❌ Can't create/edit

---

## 🤖 AI Chatbot Capabilities

```
User: "Create a ticket about database connection issues"
    ↓
AI understands request (NLP)
    ↓
AI retrieves similar past tickets (RAG)
    ↓
AI generates summary
    ↓
AI calls create_ticket tool
    ↓
Ticket created automatically
    └─ Title: "Database connection issues"
    └─ Priority: Based on keywords
    └─ Category: Automatically detected

User: "How do I scale Genesis platform?"
    ↓
AI searches knowledge base
    ↓
AI finds documentation
    ↓
AI generates helpful response
```

---

## 📊 SLA System

```
Ticket created (P1 priority)
    ↓
SLA deadline = Current time + 4 hours
    ↓
At 2 hours (50%): Warning notification
    ↓
At 3.2 hours (80%): Escalation alert
    ↓
At 4 hours: SLA Breach alert
    ├─ Notification to Slack
    ├─ Email to manager
    └─ Flag in dashboard
```

**SLA Times by Priority:**
- P0 (Critical): 1 hour
- P1 (High): 4 hours
- P2 (Normal): 24 hours
- P3 (Low): 72 hours

---

## 🔄 Background Tasks (Celery)

Runs continuously in background:

```
Every 1 minute:
  └─ Sync all tickets with JIRA

Every 5 minutes:
  └─ Check SLA compliance
  └─ Send notifications if breached

Every 10 minutes:
  └─ Monitor Slack for updates
  └─ Sync back to database

On demand:
  └─ Send emails
  └─ Create backups
```

---

## 📈 Analytics Available

```
Dashboard shows:
  - Open tickets: 12
  - In progress: 5
  - Resolved today: 8
  - Overdue: 2

Analytics page shows:
  - SLA compliance rate: 95%
  - Avg first response: 2.3 hours
  - Avg resolution time: 12 hours
  - Team productivity chart
  - Response time trends
  - Peak support hours graph
```

---

## 🎯 Common User Workflows

### **Create a Ticket (Support Agent)**
```
1. Go to /tickets page
2. Click "Create New Ticket"
3. Fill form: Title, Description, Priority, Category
4. Click Submit
5. Ticket created (PHM-001)
6. Automatically synced to JIRA
7. Slack notification sent
```

### **Update Ticket Status (Support Agent)**
```
1. Go to /tickets
2. Click on ticket
3. Change status: Open → In Progress
4. Save
5. JIRA issue updated automatically
6. Slack notified
7. SLA tracking updated
```

### **Add On-Call (Admin)**
```
1. Go to /schedule
2. Click "New Rotation"
3. Select team member
4. Set dates
5. Save
6. Team member notified
7. Visible on dashboard
```

---

## 🚀 Tech Stack (Simple Version)

```
Frontend:
  React (JavaScript UI library)
  + TypeScript (type safety)
  + Redux (state management)
  + Ant Design (UI components)

Backend:
  FastAPI (Python web framework)
  + SQLAlchemy (database ORM)
  + Celery (background jobs)
  + LangChain (AI framework)

Database:
  PostgreSQL (main data)
  + Redis (cache/queue)
  + Qdrant (AI vector search)

Integrations:
  Keycloak (login)
  + Slack API (messaging)
  + JIRA API (issue tracking)
  + OpenAI API (AI chat)
```

---

## 🔍 Troubleshooting Quick Links

| Issue | Solution |
|-------|----------|
| Can't login | Check Keycloak is running (port 8080) |
| Tickets not syncing with JIRA | Check API credentials in `.env` |
| Slack messages not appearing | Check Slack app permissions |
| AI chatbot not responding | Check OpenAI API key in `.env` |
| Database error | Run migrations: `alembic upgrade head` |

---

## 📚 File Structure Quick Guide

```
Frontend files to know:
  └─ App.tsx              - Main app component
  └─ pages/               - All pages live here
  └─ store/               - Redux state management
  └─ services/api.ts      - API communication

Backend files to know:
  └─ main.py              - App entry point
  └─ api/endpoints/       - API routes
  └─ ai/chatbot.py        - AI logic
  └─ integrations/        - Slack & JIRA
  └─ db/models.py         - Database schema
```

---

## ⚡ Quick Start Commands

```bash
# Backend
cd pheme-service
uvicorn app.main:app --reload

# Frontend  
cd pheme-frontend
npm run dev

# Check health
curl http://localhost:8000/health
curl http://localhost:5173
```

---

## 🎓 Understanding the Flow

```
┌─────────┐
│ Browser │ (User opens app)
└────┬────┘
     │ React loads
     ├─► Check: Authenticated?
     │
     ├─ NO ──► Show Login Page
     │        └─ User clicks "Sign in with Keycloak"
     │        └─ Redirects to Keycloak
     │        └─ User enters credentials
     │        └─ Keycloak returns token
     │        └─ Redux stores token
     │        └─ React re-checks: Authenticated? YES
     │
     └─ YES ─► Show Dashboard
              └─ Fetch stats from API
              └─ Display metrics
              └─ Show sidebar menu
              └─ User can navigate to other pages
```

---

## 🔑 Key Concepts

| Concept | Meaning |
|---------|---------|
| **JWT Token** | Secure credential proving you're logged in |
| **Redux** | React state management (stores auth, tickets, etc) |
| **API Endpoint** | URL that does something (e.g., /api/v1/tickets) |
| **SLA** | Service Level Agreement (response time promise) |
| **RAG** | Retrieval-Augmented Generation (AI with knowledge base) |
| **Sync** | Keep data in sync across systems (Pheme ↔️ JIRA ↔️ Slack) |
| **WebSocket** | Real-time two-way communication (for chat) |
| **Celery** | Background task runner (runs sync jobs) |

---

## 📱 Typical Day Using Pheme

```
9:00 AM - User logs in
    └─ Sees dashboard with 5 open tickets
    └─ 1 is overdue (SLA breach)
    
9:05 AM - Clicks "Overdue" ticket
    └─ Updates status to "In Progress"
    └─ JIRA updates automatically
    └─ Slack notification sent
    
10:00 AM - Slack message about new issue
    └─ Pheme bot auto-creates ticket
    └─ Support agent notified
    
2:00 PM - Attends meeting, checks analytics
    └─ 97% SLA compliance this week
    └─ Avg response: 1.5 hours
    └─ Team on track
    
4:00 PM - Uses AI chat
    └─ Asks: "How many P1 tickets today?"
    └─ AI responds with data
    └─ Says: "Create incident ticket"
    └─ AI creates it automatically
    
5:00 PM - Logs out, goes home
    └─ Tomorrow's on-call visible on dashboard
```

---

This is **PHEME** - Your AI-powered support hub! 🚀
