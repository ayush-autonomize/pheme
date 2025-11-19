# 🎯 PHEME Project - Complete Architecture & Feature Guide

## 📊 Project Overview

**Pheme** is an **AI-Enhanced Platform Engineering Support System** that integrates Slack, JIRA, and AI to streamline support ticket management.

**Think of it as:** A smart support ticket system + AI chatbot + Slack integration + JIRA sync + SLA tracking

---

## 🔄 User Flow - Step by Step

### **Flow Diagram:**

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         USER VISITS PHEME                               │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────────┐
        │   FRONTEND (React/TypeScript/Vite)      │
        │   http://localhost:5173                  │
        │                                          │
        │  - App.tsx: Main app component           │
        │  - Checks if authenticated               │
        │  - Routes to Login or Dashboard          │
        └──────────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────────┐
        │          LOGIN PAGE                      │
        │                                          │
        │  "Sign in with Keycloak"                 │
        │  (Beautiful login card with button)      │
        └──────────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────────┐
        │    KEYCLOAK AUTHENTICATION               │
        │    (http://localhost:8080)               │
        │                                          │
        │  - User enters credentials               │
        │  - Keycloak validates identity           │
        │  - Returns JWT token to frontend         │
        │  - Frontend stores token in Redux        │
        └──────────────────────────────────────────┘
                           │
                    ✅ Authentication Success
                           │
                           ▼
        ┌──────────────────────────────────────────┐
        │     DASHBOARD (Protected Page)           │
        │                                          │
        │  - Open Tickets: 12                      │
        │  - In Progress: 5                        │
        │  - Resolved Today: 8                     │
        │  - Overdue: 2                            │
        │                                          │
        │  + Recent Tickets List                   │
        │  + Current On-Call Info                  │
        └──────────────────────────────────────────┘
                           │
            ┌──────────────┼──────────────┬──────────────┐
            │              │              │              │
            ▼              ▼              ▼              ▼
        ┌────────┐   ┌──────────┐  ┌─────────┐   ┌──────────┐
        │Tickets │   │Analytics │  │Schedule │   │Team Mgmt │
        │(Create,│   │(SLA,Stats)  │(On-Call)│   │(Members) │
        │ View,  │   │          │  │        │   │         │
        │Manage) │   └──────────┘  └─────────┘   └──────────┘
        └────────┘
            │
            ▼
    ┌─────────────────────────────────────────────┐
    │        BACKEND API (FastAPI)                │
    │        http://localhost:8000                │
    │                                             │
    │  /api/v1/tickets    - Create, Read, Update  │
    │  /api/v1/chat       - WebSocket chatbot     │
    │  /api/v1/analytics  - SLA & metrics         │
    │  /api/v1/slack      - Slack events          │
    │  /api/v1/team       - Team management       │
    │  /api/v1/rotations  - On-call rotation      │
    └─────────────────────────────────────────────┘
            │
        ┌───┼───┬───────────────┐
        │   │   │               │
        ▼   ▼   ▼               ▼
   ┌────────┐ ┌────────┐  ┌──────────────┐
   │PostgreSQL│ Redis   │  │Qdrant Vector │
   │(Database)│(Cache &)│  │(Knowledge)   │
   │          │ Queue  │  │              │
   └────────┘ └────────┘  └──────────────┘
        │
        ├─────────────────────────────────────┐
        │                                     │
        ▼                                     ▼
   ┌──────────────────┐           ┌──────────────────┐
   │  SLACK SYNC      │           │  JIRA SYNC       │
   │                  │           │                  │
   │ Events received: │           │ Bidirectional:   │
   │ - New messages   │           │ - New issue → DB │
   │ - Thread updates │           │ - DB change →    │
   │ - Reactions      │           │   JIRA update    │
   │ - Mentions       │           │                  │
   │                  │           │ Real-time sync   │
   └──────────────────┘           └──────────────────┘
        │                              │
        └──────────────┬───────────────┘
                       │
                       ▼
        ┌──────────────────────────────────┐
        │    AI/CHATBOT ENGINE             │
        │                                  │
        │ - LLM Models (OpenAI/Anthropic)  │
        │ - RAG: Retrieves knowledge base  │
        │ - Generates responses            │
        │ - Can create/update tickets      │
        └──────────────────────────────────┘
```

---

## 🏗️ Architecture Overview

### **Frontend (React/TypeScript)**
```
pheme-frontend/
├── src/
│   ├── pages/
│   │   ├── Login.tsx              ← First page user sees
│   │   ├── Dashboard.tsx          ← Main dashboard with stats
│   │   ├── Tickets.tsx            ← List & manage tickets
│   │   ├── TicketDetail.tsx       ← Single ticket details
│   │   ├── Analytics.tsx          ← SLA & performance metrics
│   │   ├── OnCallSchedule.tsx     ← On-call rotations
│   │   └── TeamManagement.tsx     ← Team member management
│   │
│   ├── components/
│   │   ├── AuthGuard.tsx          ← Protects routes
│   │   └── Layout/AppLayout.tsx   ← Main app layout
│   │
│   ├── store/
│   │   └── slices/
│   │       ├── authSlice.ts       ← Keycloak authentication
│   │       ├── ticketsSlice.ts    ← Ticket state
│   │       ├── analyticsSlice.ts  ← Analytics state
│   │       ├── teamSlice.ts       ← Team state
│   │       └── rotationsSlice.ts  ← On-call rotation state
│   │
│   ├── services/
│   │   └── api.ts                 ← API client (Axios)
│   │
│   └── config/
│       └── keycloak.ts            ← Keycloak config
```

### **Backend (FastAPI/Python)**
```
pheme-service/
├── app/
│   ├── main.py                    ← Application entry point
│   │
│   ├── api/api_v1/
│   │   └── endpoints/
│   │       ├── auth.py            ← Authentication endpoints
│   │       ├── tickets.py         ← Ticket CRUD operations
│   │       ├── chat.py            ← WebSocket chatbot
│   │       ├── slack.py           ← Slack event handlers
│   │       ├── team.py            ← Team management
│   │       ├── analytics.py       ← SLA & metrics
│   │       └── rotations.py       ← On-call scheduling
│   │
│   ├── ai/
│   │   ├── chatbot.py             ← Main chatbot logic
│   │   ├── knowledge_engine.py    ← RAG engine
│   │   ├── mcp_tools.py           ← AI tools (create ticket, etc)
│   │   ├── conversation_manager.py ← Conversation state
│   │   ├── embeddings/            ← Embedding models
│   │   │   ├── sentence_transformer.py
│   │   │   ├── openai_embeddings.py
│   │   │   └── fastembed_sparse.py
│   │   └── vector_stores/
│   │       └── qdrant_store.py    ← Qdrant integration
│   │
│   ├── integrations/
│   │   ├── slack/
│   │   │   ├── client.py          ← Slack API wrapper
│   │   │   ├── events.py          ← Event handlers
│   │   │   ├── notifications.py   ← Notification logic
│   │   │   ├── modals.py          ← Slack modals/forms
│   │   │   └── thread_monitor.py  ← Thread monitoring
│   │   │
│   │   └── jira/
│   │       ├── service.py         ← JIRA API wrapper
│   │       ├── sync_engine.py     ← Sync logic
│   │       ├── field_mapper.py    ← Field mapping
│   │       └── sync.py            ← Sync implementation
│   │
│   ├── db/
│   │   └── models.py              ← Database models
│   │
│   ├── core/
│   │   ├── database.py            ← Database config
│   │   ├── auth.py                ← Authentication logic
│   │   └── config.py              ← Settings
│   │
│   ├── schemas/
│   │   ├── ticket.py              ← Ticket schemas
│   │   ├── team.py                ← Team schemas
│   │   └── rotation.py            ← Rotation schemas
│   │
│   ├── services/
│   │   ├── ticket_service.py      ← Ticket business logic
│   │   └── slack_service.py       ← Slack service
│   │
│   └── tasks/
│       ├── celery_app.py          ← Celery config
│       ├── sync_tasks.py          ← Background sync
│       ├── monitoring_tasks.py    ← SLA monitoring
│       └── notification_tasks.py  ← Notifications
```

---

## ✨ Features & Capabilities

### **1️⃣ Authentication & Security**
- ✅ **Keycloak Integration** - Enterprise SSO
- ✅ **JWT Tokens** - Secure API authentication
- ✅ **Role-Based Access Control** (RBAC):
  - ADMIN - Full access
  - SUPPORT_AGENT - Ticket management
  - VIEWER - Read-only access

### **2️⃣ Ticket Management**
- ✅ **Create/Read/Update/Delete** support tickets
- ✅ **Priority Levels**: P0 (Critical), P1 (High), P2 (Normal), P3 (Low)
- ✅ **Status Tracking**: Open → In Progress → Waiting → Resolved → Closed
- ✅ **Categories**: Bug, Feature Request, Question, Incident, Maintenance, Access Request
- ✅ **Assignment** to team members
- ✅ **Ticket Numbering** (e.g., PHM-001, PHM-002)

### **3️⃣ SLA Management**
- ✅ **Automatic SLA Calculation**
  - P0: 1 hour response time
  - P1: 4 hours response time
  - P2: 24 hours response time
  - P3: 72 hours response time
- ✅ **SLA Warnings** at 50% and 80% thresholds
- ✅ **Breach Alerts** when SLA is exceeded
- ✅ **Metrics Tracking**: First response time, resolution time

### **4️⃣ Slack Integration** 💬
- ✅ **Bidirectional Sync**
  - Messages → Tickets
  - Tickets → Slack notifications
- ✅ **Rich Modal Forms** for ticket creation
- ✅ **Thread Monitoring** - Track conversation context
- ✅ **Slash Commands**:
  - `/pheme create` - Create new ticket
  - `/pheme search [query]` - Search tickets
  - `/pheme status [ticket]` - Check status
- ✅ **Auto-ticket Creation** from keywords
- ✅ **Status Updates** via thread mentions

### **5️⃣ JIRA Integration** 🔄
- ✅ **Bidirectional Sync** (Full sync)
  - New Pheme ticket → Create JIRA issue
  - JIRA issue updated → Update Pheme ticket
- ✅ **Comment Sync** - Comments synced both ways
- ✅ **Attachment Sync** - Files synced
- ✅ **Field Mapping** - Custom field mapping support
- ✅ **Webhook Support** - Real-time updates
- ✅ **Conflict Resolution** - Smart merge logic

### **6️⃣ AI Chatbot** 🤖
- ✅ **RAG (Retrieval-Augmented Generation)**
  - Searches knowledge base
  - Generates context-aware responses
- ✅ **Multiple LLM Support**:
  - OpenAI GPT (gpt-3.5-turbo, gpt-4)
  - Anthropic Claude
- ✅ **Smart Tools** (MCP - Model Context Protocol)
  - Create tickets via AI
  - Search tickets
  - Get ticket details
  - Update status
- ✅ **Conversation History** - Maintains context
- ✅ **WebSocket Real-time Chat** - Live interaction

### **7️⃣ Analytics & Dashboard** 📊
- ✅ **Real-time Stats**:
  - Open tickets count
  - In-progress count
  - Resolved today count
  - Overdue count
- ✅ **SLA Compliance Metrics**
- ✅ **Performance Analytics**
  - Average response time
  - Resolution time trends
  - Team productivity
- ✅ **Custom Reports**
- ✅ **Prometheus Metrics** - For monitoring

### **8️⃣ On-Call Scheduling** ⏰
- ✅ **Rotation Management** - Define schedules
- ✅ **Team Member Scheduling** - Assign on-call slots
- ✅ **Automatic Notifications** - Remind on-call person
- ✅ **Current On-Call Display** - Dashboard widget

### **9️⃣ Team Management** 👥
- ✅ **Team Member CRUD** - Add/Remove members
- ✅ **Role Assignment** - Set user roles
- ✅ **Timezone Support** - Per-member timezone
- ✅ **Slack User Sync** - Link to Slack profiles
- ✅ **Activity Tracking** - See member performance

### **🔟 Advanced Features**
- ✅ **Async Architecture** - Fast, non-blocking
- ✅ **Message Queue** (Celery + Redis):
  - Background sync tasks
  - Email notifications
  - SLA monitoring
- ✅ **Vector Database** (Qdrant):
  - Knowledge base search
  - Semantic similarity
  - Hybrid search (dense + sparse)
- ✅ **Error Tracking** (Sentry)
- ✅ **APM Monitoring** (Elastic APM)
- ✅ **OpenTelemetry** - Distributed tracing
- ✅ **Structured Logging** (Structlog)

---

## 🔐 Database Schema

```
┌──────────────────────────┐
│    team_members          │
├──────────────────────────┤
│ id (PK)                  │
│ keycloak_user_id (U)     │
│ email (U)                │
│ full_name                │
│ role (ENUM)              │◄─┐
│ is_active                │  │
│ slack_user_id            │  │
│ timezone                 │  │
│ created_at               │  │
│ updated_at               │  │
└──────────────────────────┘  │
         ▲                     │
         │ created_by_id       │
         │ assignee_id         │
         │                     │
     ┌─────────────────────────────────┐
     │    support_tickets              │
     ├─────────────────────────────────┤
     │ id (PK)                         │
     │ ticket_number (U)               │
     │ title                           │
     │ description                     │
     │ priority (ENUM: P0-P3)          │
     │ status (ENUM)                   │
     │ category (ENUM)                 │
     │ created_by_id (FK)              ├─►────┐
     │ assignee_id (FK)                ├─────►│ team_members
     │ created_at                      │      │
     │ resolved_at                     │      │
     │ due_at (SLA deadline)           │      │
     │ slack_thread_ts                 │      │
     │ slack_channel_id                │      │
     │ jira_issue_key (e.g., PROJ-123) │      │
     │ jira_issue_id                   │      │
     │ last_jira_sync_at               │      │
     │ sync_status                     │      │
     │ updated_at                      │      │
     │ tags (JSON)                     │      │
     └─────────────────────────────────┘      │
                                              │
     ┌─────────────────────────────────┐      │
     │   rotation_assignments          │      │
     ├─────────────────────────────────┤      │
     │ id (PK)                         │      │
     │ team_member_id (FK)             ├─────►
     │ rotation_id (FK)                │
     │ start_date                      │
     │ end_date                        │
     │ is_primary                      │
     └─────────────────────────────────┘
```

---

## 🔌 External Integrations

```
┌────────────────────┐
│   KEYCLOAK         │
│  (Authentication)  │◄─────────────┐
└────────────────────┘              │
                                    │
                        ┌───────────────────┐
                        │   PHEME SYSTEM    │
                        └───────────────────┘
                              │
                    ┌─────────┼─────────┐
                    │         │         │
        ┌───────────▼──┐  ┌──▼──────────┐  ┌──────────────┐
        │    SLACK     │  │    JIRA    │  │   OPENAI     │
        │ (Messages &  │  │ (Issues &  │  │  (Chatbot)   │
        │  Events)     │  │  Comments) │  │              │
        └──────────────┘  └────────────┘  └──────────────┘
                    │         │         │
                    └─────────┼─────────┘
                              │
                    ┌─────────▼──────────┐
                    │ PostgreSQL (Main DB)
                    │ Redis (Cache/Queue)
                    │ Qdrant (Vector DB)
                    └────────────────────┘
```

---

## 📱 User Journeys

### **Support Agent Journey:**
```
Login (Keycloak)
    ▼
Dashboard
    ├─ See 12 open tickets
    ├─ View SLA status
    └─ Check who's on-call
    ▼
Tickets Page
    ├─ Create new ticket
    ├─ View ticket list
    └─ Search/filter
    ▼
Ticket Details
    ├─ Update status
    ├─ Assign to teammate
    ├─ Add comments
    ├─ Chat with AI for help
    └─ See JIRA sync status
    ▼
Slack Notification
    ├─ See ticket update
    ├─ Add comment in thread
    └─ Auto-synced back
    ▼
JIRA Sync
    └─ Changes visible in JIRA too
```

### **Manager Journey:**
```
Login (Keycloak)
    ▼
Dashboard
    └─ View all metrics
    ▼
Analytics Page
    ├─ SLA compliance (%)
    ├─ Avg resolution time
    ├─ Team productivity
    ├─ Response time trends
    └─ Generate reports
    ▼
Team Management
    ├─ Add/remove members
    ├─ Set roles
    └─ Manage permissions
    ▼
On-Call Schedule
    └─ Manage rotation
```

---

## 🚀 Technology Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18 + TypeScript + Vite + Ant Design + Redux Toolkit |
| **Backend** | FastAPI + SQLAlchemy + AsyncPG |
| **Auth** | Keycloak + JWT + Python-Jose |
| **DB** | PostgreSQL 12+ + Redis 6+ + Qdrant |
| **Queue** | Celery + Redis |
| **AI/ML** | OpenAI + Anthropic + LangChain + Sentence Transformers |
| **Monitoring** | Prometheus + Sentry + Elastic APM + OpenTelemetry |
| **Integrations** | Slack SDK + JIRA Python Client |
| **DevOps** | Docker + Docker Compose + Nginx |

---

## 📊 Data Flow Summary

```
USER INTERACTION
       ▼
┌──────────────────────────────────────┐
│   FRONTEND (React)                   │
│   Redux State Management             │
│   API Client (Axios)                 │
└──────────────────────────────────────┘
       ▼ (HTTP/WebSocket)
┌──────────────────────────────────────┐
│   BACKEND (FastAPI)                  │
│   Authentication & Authorization     │
│   Business Logic                     │
└──────────────────────────────────────┘
       ▼
┌──────────────────────────────────────┐
│   DATABASE LAYER                     │
│   PostgreSQL (Sync)                  │
│   Redis (Cache)                      │
│   Qdrant (Vector Search)             │
└──────────────────────────────────────┘
       │
       ├─► BACKGROUND TASKS (Celery)
       │   - Slack Sync
       │   - JIRA Sync
       │   - SLA Monitoring
       │   - Email Notifications
       │
       └─► EXTERNAL SERVICES
           - Slack API
           - JIRA API
           - OpenAI API
           - Keycloak
```

---

## 🎬 Getting Started Flow

1. **User starts app** → Frontend loads
2. **Not authenticated?** → Redirected to Login
3. **Click "Sign in with Keycloak"** → Opens Keycloak login
4. **User enters credentials** → Gets JWT token
5. **Token stored in Redux** → Frontend authenticated
6. **Redirected to Dashboard** → See support metrics
7. **Can now access all pages** → Tickets, Analytics, Team, etc.
8. **Background tasks** → Sync with Slack/JIRA continuously

---

## Summary Table

| Feature | Status | Tech |
|---------|--------|------|
| Ticket Management | ✅ Complete | FastAPI + React |
| Authentication | ✅ Complete | Keycloak + JWT |
| Slack Integration | ✅ Complete | Slack SDK |
| JIRA Integration | ✅ Complete | JIRA API |
| AI Chatbot | ✅ Complete | LangChain + OpenAI |
| SLA Tracking | ✅ Complete | PostgreSQL + Celery |
| Analytics | ✅ Complete | React + Recharts |
| On-Call Schedule | ✅ Complete | React + Ant Design |
| Monitoring | ✅ Complete | Prometheus + Sentry |

---

## 🎯 Core Value Proposition

> **Pheme** is a **unified support hub** that brings together tickets, chat, JIRA, and Slack in one intelligent system with AI assistance for platform engineering teams.

Instead of jumping between JIRA, Slack, and email, support teams get one integrated interface with AI-powered insights and automatic synchronization.
