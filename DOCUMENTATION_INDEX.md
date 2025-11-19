# 📚 PHEME Project Documentation Index

## Quick Navigation

### 🎬 **I want to understand the project flow**
→ Start with **[PROJECT_FLOW.md](PROJECT_FLOW.md)**
- Visual user journey from login to using the app
- How each page works
- Integration flows (Slack, JIRA, AI)
- Data flow through the system
- Example: Creating a ticket step-by-step

### 🏗️ **I want to understand the architecture**
→ Read **[PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md)**
- Complete architecture overview
- Frontend & Backend structure
- All 10 major features explained
- Technology stack
- Database schema
- User journeys by role
- Features table

### ⚡ **I want quick reference guide**
→ Check **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)**
- One-page overview
- Key concepts explained
- Pages and their purpose
- Troubleshooting quick links
- Typical day using Pheme
- Common workflows

---

## 📋 Project Overview

**PHEME** = AI-Enhanced Platform Engineering Support System

**What it does:**
- Unifies support tickets, chat, JIRA, and Slack
- Provides AI-powered assistance
- Tracks SLAs automatically
- Manages on-call rotations
- Shows analytics and metrics

---

## 🎯 Main Features (10)

### 1. **Authentication & Security** 🔐
- Keycloak SSO integration
- JWT tokens
- Role-based access control (RBAC)

### 2. **Ticket Management** 📝
- Create/Read/Update/Delete
- Priority levels (P0-P3)
- Status tracking
- Assignment & categorization

### 3. **SLA Management** ⏰
- Automatic SLA calculation
- Warning & breach alerts
- Metrics tracking

### 4. **Slack Integration** 💬
- Auto-ticket creation from messages
- Bidirectional sync
- Thread monitoring
- Rich modals & slash commands

### 5. **JIRA Integration** 🔄
- Full bidirectional sync
- Comment & attachment sync
- Field mapping
- Webhook support

### 6. **AI Chatbot** 🤖
- RAG (knowledge base search)
- Multiple LLM support (OpenAI, Claude)
- Smart tools for ticket creation
- WebSocket real-time chat

### 7. **Analytics & Dashboard** 📊
- Real-time metrics
- SLA compliance tracking
- Performance trends
- Custom reports

### 8. **On-Call Scheduling** ⏰
- Rotation management
- Team member scheduling
- Automatic notifications
- Dashboard display

### 9. **Team Management** 👥
- Member CRUD
- Role assignment
- Timezone support
- Activity tracking

### 10. **Advanced Tech** ⚙️
- Message queue (Celery)
- Vector database (Qdrant)
- Error tracking (Sentry)
- APM monitoring (Elastic)
- Distributed tracing (OpenTelemetry)

---

## 👥 Role-Based Features

### **Support Agent**
✅ Create & manage tickets
✅ Update status & assign
✅ Chat with AI
✅ See dashboard
✅ View analytics

### **Admin**
✅ Everything support agents can do
✅ Manage team members
✅ Configure integrations
✅ Full system access

### **Viewer**
✅ View-only access to everything
✅ See dashboard
✅ View tickets & analytics
❌ Cannot create/edit

---

## 🔄 User Journey Simplified

```
1. Open Pheme
2. See login page
3. Click "Sign in with Keycloak"
4. Enter credentials
5. Get JWT token
6. See dashboard with metrics
7. Navigate to tickets/analytics/team/schedule
8. Create or update tickets
9. Changes sync to JIRA & Slack automatically
10. Done!
```

---

## 🛠️ Technology Stack

| Layer | Tech |
|-------|------|
| **Frontend** | React 18 + TypeScript + Redux + Ant Design + Vite |
| **Backend** | FastAPI + SQLAlchemy + AsyncPG |
| **Database** | PostgreSQL + Redis + Qdrant |
| **Auth** | Keycloak + JWT |
| **AI/ML** | OpenAI + Anthropic + LangChain |
| **Queue** | Celery + Redis |
| **Monitoring** | Prometheus + Sentry + Elastic APM |
| **Integrations** | Slack SDK + JIRA Python Client |
| **DevOps** | Docker + Docker Compose |

---

## 📁 Project Structure

```
pheme/
├── pheme-frontend/          (React app - port 5173)
│   ├── src/
│   │   ├── pages/           (Login, Dashboard, Tickets, etc)
│   │   ├── components/      (AuthGuard, Layout)
│   │   ├── store/           (Redux slices for state)
│   │   ├── services/        (API client)
│   │   └── config/          (Keycloak config)
│   └── package.json
│
├── pheme-service/           (FastAPI backend - port 8000)
│   ├── app/
│   │   ├── api/             (API endpoints)
│   │   ├── ai/              (Chatbot & embeddings)
│   │   ├── integrations/    (Slack & JIRA)
│   │   ├── db/              (Database models)
│   │   ├── core/            (Config & auth)
│   │   ├── tasks/           (Celery background tasks)
│   │   └── main.py          (Entry point)
│   └── pyproject.toml
│
├── Documentation/
│   ├── PROJECT_FLOW.md              ← Visual flows
│   ├── PROJECT_ARCHITECTURE.md      ← Full architecture
│   ├── QUICK_REFERENCE.md           ← Quick lookup
│   └── This file (INDEX)
```

---

## 🚀 Getting Started

### **Start Backend**
```bash
cd pheme-service
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### **Start Frontend**
```bash
cd pheme-frontend
npm install
npm run dev
```

### **Access App**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Keycloak: http://localhost:8080

---

## 📖 Reading Guide

### **For Product Managers**
1. Read **QUICK_REFERENCE.md** - Understand features
2. Read **PROJECT_FLOW.md** - See user workflows
3. Check **PROJECT_ARCHITECTURE.md** - Understand capabilities

### **For Developers**
1. Read **PROJECT_ARCHITECTURE.md** - Understand structure
2. Check **PROJECT_FLOW.md** - See data flow
3. Review code in `pheme-frontend/src` and `pheme-service/app`

### **For DevOps/Infrastructure**
1. Check **PROJECT_ARCHITECTURE.md** - Tech stack section
2. Review `docker-compose.yml` files
3. Check `.env.example` for configuration

### **For Support/QA**
1. Read **QUICK_REFERENCE.md** - User workflows
2. Review **PROJECT_FLOW.md** - Feature flows
3. Check role-based features section

---

## 🔑 Key Concepts Explained

| Term | Meaning | Used For |
|------|---------|----------|
| **JWT Token** | Secure credential | Authentication |
| **Redux** | State management | Store app state |
| **API Endpoint** | URL for action | Backend communication |
| **SLA** | Response time promise | Service guarantees |
| **RAG** | AI with knowledge base | Smart chatbot |
| **Sync** | Keep systems in sync | JIRA ↔️ Pheme ↔️ Slack |
| **WebSocket** | Real-time chat | Live communication |
| **Celery** | Background job runner | Automatic sync tasks |
| **Keycloak** | Enterprise login | User authentication |
| **Qdrant** | Vector database | AI knowledge search |

---

## 📊 System Integrations

```
┌─────────┐    ┌───────┐    ┌──────────┐
│ Keycloak│    │ Slack │    │   JIRA   │
│  (Auth) │    │(Chat) │    │(Issues)  │
└────┬────┘    └───┬───┘    └────┬─────┘
     │            │              │
     └────────────┼──────────────┘
                  │
        ┌─────────▼─────────┐
        │    PHEME SYSTEM   │
        │   (This project)  │
        └─────────┬─────────┘
                  │
    ┌─────────────┼─────────────┐
    │             │             │
┌───▼──┐   ┌──────▼──┐   ┌────▼──────┐
│ Postgres│   │ Redis  │   │ Qdrant   │
│ (Main)  │   │(Cache) │   │(Vector DB)
└────────┘   └────────┘   └──────────┘
```

---

## ✅ Quick Checklist

**Understanding the project?**
- [ ] Read PROJECT_FLOW.md
- [ ] Read PROJECT_ARCHITECTURE.md
- [ ] Skim QUICK_REFERENCE.md

**Want to run locally?**
- [ ] Setup PostgreSQL
- [ ] Setup Redis
- [ ] Setup Keycloak
- [ ] Run backend: `uvicorn app.main:app --reload`
- [ ] Run frontend: `npm run dev`

**Want to understand specific feature?**
- [ ] Check index in PROJECT_ARCHITECTURE.md
- [ ] Search for feature in docs
- [ ] Check code in relevant file

**Want to add new feature?**
- [ ] Understand data flow in PROJECT_FLOW.md
- [ ] Check architecture for similar features
- [ ] Follow existing patterns
- [ ] Update all three systems (Frontend, Backend, Integrations)

---

## 📞 Documentation Files

| File | Size | Best For |
|------|------|----------|
| **PROJECT_FLOW.md** | 10KB | Visual learners, understanding flows |
| **PROJECT_ARCHITECTURE.md** | 15KB | Complete understanding, reference |
| **QUICK_REFERENCE.md** | 8KB | Quick lookup, checklists |
| **This INDEX.md** | 5KB | Navigation & overview |

**Total: ~38KB of documentation**

---

## 🎓 Learning Path

### **Beginner (Just want to understand)**
1. QUICK_REFERENCE.md (10 min)
2. PROJECT_FLOW.md - User Journey section (15 min)
3. Done! You understand the basics

### **Intermediate (Want to use)**
1. QUICK_REFERENCE.md (10 min)
2. PROJECT_FLOW.md (30 min)
3. PROJECT_ARCHITECTURE.md - Features section (20 min)
4. Done! Ready to use the system

### **Advanced (Want to develop)**
1. PROJECT_ARCHITECTURE.md - Full read (45 min)
2. PROJECT_FLOW.md - Full read (20 min)
3. Review code in repositories (varies)
4. Done! Ready to add features

---

## 🎯 One-Liner Summary

> **PHEME** is an AI-powered support system that integrates Slack, JIRA, and tickets into one unified dashboard with automatic syncing and smart AI assistance.

---

## 📞 Questions Answered By Each Doc

### **PROJECT_FLOW.md**
- ❓ How do users interact with the system?
- ❓ What happens when someone logs in?
- ❓ How do integrations work?
- ❓ What's the user journey?

### **PROJECT_ARCHITECTURE.md**
- ❓ What's the overall system design?
- ❓ What are all the features?
- ❓ How is data stored?
- ❓ What technology is used?

### **QUICK_REFERENCE.md**
- ❓ What does this page do?
- ❓ What are the quick commands?
- ❓ How do I troubleshoot?
- ❓ What's a typical day like?

---

**Start Reading:** [PROJECT_FLOW.md](PROJECT_FLOW.md) ← Click here to begin!
