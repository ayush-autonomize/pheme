# 🎬 PHEME - Visual User Flow & Features Overview

## 📱 The Complete User Journey

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  STEP 1: USER OPENS PHEME                                   ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

    Browser → http://localhost:5173
                    ↓
        ┌───────────────────────┐
        │  React App Loads      │
        │  (App.tsx)            │
        └───────────┬───────────┘
                    ↓
        Redux checks authentication
                    ↓
            ┌──────────────────┐
            │ NOT Authenticated│
            │ Redirect to LOGIN│
            └───────────┬──────┘
                        ↓
    ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
    ┃  STEP 2: LOGIN PAGE                      ┃
    ┃                                          ┃
    ┃  ┌──────────────────────────────────┐   ┃
    ┃  │     🔐 PHEME LOGIN              │   ┃
    ┃  │                                 │   ┃
    ┃  │ Platform Engineering Support   │   ┃
    ┃  │ System                          │   ┃
    ┃  │                                 │   ┃
    ┃  │ "Please sign in to access the  │   ┃
    ┃  │  support dashboard"            │   ┃
    ┃  │                                 │   ┃
    ┃  │ ┌──────────────────────────┐   │   ┃
    ┃  │ │ 🔑 Sign in with Keycloak │   │   ┃
    ┃  │ └──────────────────────────┘   │   ┃
    ┃  └──────────────────────────────────┘   ┃
    ┗━━━━━━━━━━━━━━━━┬━━━━━━━━━━━━━━━━━━━━━━━┛
                     ↓
        User clicks "Sign in with Keycloak"
                     ↓
    ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
    ┃  STEP 3: KEYCLOAK LOGIN                  ┃
    ┃  (Enterprise SSO)                        ┃
    ┃                                          ┃
    ┃  Username: [____________]                ┃
    ┃  Password: [____________]                ┃
    ┃                                          ┃
    ┃  User enters credentials...              ┃
    ┗━━━━━━━━━━━━━━━━┬━━━━━━━━━━━━━━━━━━━━━━━┛
                     ↓
        Keycloak validates & returns JWT
                     ↓
        Token stored in Redux store
                     ↓
    ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
    ┃ STEP 4: DASHBOARD - MAIN LANDING PAGE                ┃
    ┃                                                       ┃
    ┃ ┌─────────────────────────────────────────────────┐  ┃
    ┃ │ PHEME  📊  Support Dashboard                    │  ┃
    ┃ ├─────────────────────────────────────────────────┤  ┃
    ┃ │                                                 │  ┃
    ┃ │ ┌────────────┬────────────┬────────────┐         │  ┃
    ┃ │ │ Open       │ In Progress│Resolved   │         │  ┃
    ┃ │ │ Tickets    │ Today      │ Today      │         │  ┃
    ┃ │ │ 12         │ 5          │ 8          │         │  ┃
    ┃ │ └────────────┴────────────┴────────────┘         │  ┃
    ┃ │                                                 │  ┃
    ┃ │ ┌────────────────────┬──────────────────────┐   │  ┃
    ┃ │ │ Recent Tickets     │ Current On-Call      │   │  ┃
    ┃ │ │ • PHM-001: Bug fix  │ John (Mon-Tue)       │   │  ┃
    ┃ │ │ • PHM-002: Feature  │ Sarah (Wed-Thu)      │   │  ┃
    ┃ │ │ • PHM-003: Incident │ Mike (Fri-Sat)       │   │  ┃
    ┃ │ └────────────────────┴──────────────────────┘   │  ┃
    ┃ │                                                 │  ┃
    ┃ │ [Tickets] [Analytics] [Schedule] [Team]        │  ┃
    ┃ └─────────────────────────────────────────────────┘  ┃
    ┗━━━━━━━━━━━━━━━━┬━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                     ↓
        User can now access all features
```

---

## 🎯 What Each Page Does

```
┌─────────────────────────────────────────────────────────┐
│ DASHBOARD (/dashboard)                                  │
├─────────────────────────────────────────────────────────┤
│ Overview of key metrics:                                │
│ • Open tickets count                                    │
│ • Tickets in progress                                  │
│ • Resolved today                                       │
│ • Overdue/breached SLA                                 │
│ • Recent tickets preview                              │
│ • Current on-call person                              │
└─────────────────────────────────────────────────────────┘
                        ↓
    User clicks "Tickets" button
                        ↓
┌─────────────────────────────────────────────────────────┐
│ TICKETS PAGE (/tickets)                                 │
├─────────────────────────────────────────────────────────┤
│ Full ticket management:                                 │
│ • Create new ticket button                             │
│ • Search & filter tickets                              │
│ • View all tickets in a table:                         │
│   - Ticket ID (PHM-001)                                │
│   - Title                                              │
│   - Status                                             │
│   - Priority (P0-P3)                                   │
│   - Assigned to                                        │
│   - Created date                                       │
│ • Click to view details                                │
└─────────────────────────────────────────────────────────┘
                        ↓
    User clicks on a ticket
                        ↓
┌─────────────────────────────────────────────────────────┐
│ TICKET DETAIL PAGE (/tickets/:id)                       │
├─────────────────────────────────────────────────────────┤
│ Complete ticket view:                                   │
│ • Title: "Database Connection Timeout"                 │
│ • Description: [Full description]                      │
│ • Status: [OPEN ▼] - Change status dropdown           │
│ • Priority: [P1 HIGH]                                  │
│ • Category: [BUG]                                      │
│ • Assigned to: [Select person ▼]                       │
│ • SLA Deadline: 2025-11-18 22:00 (4 hours)            │
│ • JIRA Link: PROJ-123 ✓ (Synced)                      │
│ • Slack Thread: [View]                                │
│                                                       │
│ [Comments Section]                                     │
│ • All comments from Slack/JIRA/Web synced here        │
│ • Add new comment                                     │
│                                                       │
│ [Action Buttons]                                       │
│ [Update] [Chat with AI] [Sync Now] [Close]           │
└─────────────────────────────────────────────────────────┘
                        ↓
    User clicks "Chat with AI"
                        ↓
┌─────────────────────────────────────────────────────────┐
│ AI CHATBOT (In-page WebSocket)                          │
├─────────────────────────────────────────────────────────┤
│ Real-time AI assistance:                               │
│                                                       │
│ Agent: "Help me debug this timeout issue"             │
│ AI: "Based on similar issues, this is usually...      │
│      [Shows relevant knowledge base articles]          │
│      Would you like me to create a follow-up          │
│      ticket for the database team?"                    │
│ Agent: "Yes"                                           │
│ AI: "Creating ticket... Done! PHM-004 created"        │
│                                                       │
│ Features:                                             │
│ • Search knowledge base                               │
│ • Suggest solutions                                   │
│ • Create tickets automatically                        │
│ • Analyze ticket content                              │
└─────────────────────────────────────────────────────────┘
                        ↓
    User goes to Analytics
                        ↓
┌─────────────────────────────────────────────────────────┐
│ ANALYTICS PAGE (/analytics)                             │
├─────────────────────────────────────────────────────────┤
│ Performance metrics & dashboards:                       │
│                                                       │
│ 📊 SLA Compliance                                     │
│ • This week: 97% ▓▓▓▓▓▓▓▓░ 97%                       │
│ • This month: 94%                                     │
│                                                       │
│ ⏱️ Response Times                                     │
│ • Avg first response: 2.3 hours                       │
│ • Avg resolution: 12.5 hours                          │
│ • Fastest: 15 minutes                                 │
│ • Slowest: 48 hours                                   │
│                                                       │
│ 📈 Trends (Graphs)                                    │
│ • Tickets per day (line chart)                        │
│ • Response time trend (line chart)                    │
│ • Tickets by priority (pie chart)                     │
│ • Team productivity (bar chart)                       │
│                                                       │
│ 👥 By Team Member                                     │
│ • John: 45 resolved, 2.1h avg response               │
│ • Sarah: 38 resolved, 2.8h avg response              │
│ • Mike: 52 resolved, 1.9h avg response               │
└─────────────────────────────────────────────────────────┘
                        ↓
    User clicks On-Call Schedule
                        ↓
┌─────────────────────────────────────────────────────────┐
│ ON-CALL SCHEDULE PAGE (/schedule)                       │
├─────────────────────────────────────────────────────────┤
│ Rotation management:                                    │
│                                                       │
│ Current On-Call (This Week):                          │
│ • John Smith (Mon-Tue)                                │
│ • Sarah Johnson (Wed-Thu)                             │
│ • Mike Wilson (Fri-Sun)                               │
│                                                       │
│ Calendar View:                                         │
│ Mon Tue Wed Thu Fri Sat Sun                           │
│ [John][John][Sarah][Sarah][Mike][Mike][Mike]         │
│                                                       │
│ [+ New Rotation] [Edit] [Delete]                      │
│                                                       │
│ Next Week Assignments:                                 │
│ [Coming from rotation schedule]                       │
└─────────────────────────────────────────────────────────┘
                        ↓
    User (Admin) clicks Team Management
                        ↓
┌─────────────────────────────────────────────────────────┐
│ TEAM MANAGEMENT PAGE (/team)                            │
├─────────────────────────────────────────────────────────┤
│ Team member administration:                             │
│                                                       │
│ [+ Add New Member]                                     │
│                                                       │
│ Team Members List:                                     │
│ ┌──────────────────────────────────────────────┐      │
│ │ Name     │ Email     │ Role      │ Slack     │      │
│ ├──────────────────────────────────────────────┤      │
│ │ John     │ john@...  │ ADMIN     │ @john     │      │
│ │ Sarah    │ sarah@... │ SUPPORT   │ @sarah    │      │
│ │ Mike     │ mike@...  │ VIEWER    │ @mike     │      │
│ │ Jane     │ jane@...  │ SUPPORT   │ @jane     │      │
│ └──────────────────────────────────────────────┘      │
│                                                       │
│ (Click member to edit or delete)                      │
└─────────────────────────────────────────────────────────┘
```

---

## 🔄 How Integrations Work (Behind the Scenes)

### **SLACK INTEGRATION:**
```
┌────────────┐
│  Slack     │
│  Message   │
│ "DB error" │
└──────┬─────┘
       │
       ├─► Pheme bot receives event
       │   └─► Message: "Database error in prod"
       │
       ├─► Pheme analyzes message
       │   └─► Detects: "urgent" + "database"
       │
       ├─► Automatically creates ticket
       │   └─► Title: "Database error in prod"
       │   └─► Priority: P1 (HIGH)
       │   └─► Category: INCIDENT
       │
       ├─► Posts back to Slack
       │   └─► "✅ Created ticket PHM-001"
       │
       └─► Background sync
           └─► Every minute: Check for updates
           └─► New comments → Ticket comments
           └─► Ticket updates → Slack thread
```

### **JIRA INTEGRATION:**
```
Pheme Agent creates/updates ticket
       │
       ├─► Event captured
       │
       ├─► Background Celery task
       │   └─► Calls JIRA API
       │   └─► Checks field mapping
       │   └─► Creates/Updates JIRA issue
       │
       ├─► JIRA issue created (PROJ-123)
       │
       ├─► JIRA webhook fires
       │   └─► Notifies Pheme
       │
       ├─► Pheme updates ticket
       │   └─► Links JIRA issue
       │   └─► Syncs JIRA info
       │
       └─► Result: Fully synced
           └─► Any change → Other system notified
           └─► Both stay in sync
```

### **AI CHATBOT:**
```
User: "Create ticket about scaling"
       │
       ├─► AI receives message
       │
       ├─► Search knowledge base (Qdrant)
       │   └─► Find similar issues
       │   └─► Get scaling docs
       │
       ├─► AI generates response with context
       │   └─► "Based on docs, you need..."
       │
       ├─► User asks: "Create ticket"
       │   └─► AI calls create_ticket tool
       │
       ├─► Ticket created automatically
       │   └─► Title from AI understanding
       │   └─► Category from AI analysis
       │   └─► Priority detected
       │
       └─► Posted back to Slack + JIRA synced
           └─► Full integration complete
```

---

## 📊 Data Flow Through System

```
┌──────────────────────────────────────────────────────────┐
│ USER INTERACTION                                         │
├──────────────────────────────────────────────────────────┤
│ • Click button in React                                 │
│ • Type in form                                          │
│ • Select from dropdown                                 │
│ • Chat with AI                                         │
└────────┬─────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────┐
│ FRONTEND (React)                                         │
├──────────────────────────────────────────────────────────┤
│ • Send HTTP request to Backend API                     │
│ • Or open WebSocket for chat                           │
│ • Store response in Redux state                        │
└────────┬─────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────┐
│ BACKEND API (FastAPI)                                    │
├──────────────────────────────────────────────────────────┤
│ • Validate JWT token                                    │
│ • Check user permissions                               │
│ • Execute business logic                               │
│ • Query/update database                                │
└────────┬─────────────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────────────────┐
│ DATABASE LAYER                                           │
├──────────────────────────────────────────────────────────┤
│ • PostgreSQL: Main data (tickets, users, etc)          │
│ • Redis: Cache & message queue                         │
│ • Qdrant: Vector embeddings for AI search              │
└────────┬─────────────────────────────────────────────────┘
         │
    ┌────┴────┬─────────────┐
    │          │             │
    ▼          ▼             ▼
┌────────┐ ┌────────┐   ┌─────────────┐
│ Return │ │ Trigger│   │ AI Processing
│Response│ │Celery  │   │ (Background)
│ to API │ │Tasks   │   │
└────────┘ │(Slack/ │   │ • Search KB
    │      │ JIRA   │   │ • Generate
    │      │ Sync)  │   │   response
    │      └────────┘   │ • Update DB
    │                   └─────────────┘
    │
    ▼
Return to Frontend
    │
    ▼
Redux updates state
    │
    ▼
React re-renders UI
    │
    ▼
User sees changes
```

---

## 🎬 Example: Creating a Ticket

```
STEP 1: User UI Action
  └─ Clicks "Create Ticket" button

STEP 2: Form Submission
  └─ User fills:
    ├─ Title: "API Rate Limiting Issue"
    ├─ Description: "API is returning 429 errors"
    ├─ Priority: P1
    └─ Category: BUG

STEP 3: Frontend Request
  └─ Axios sends POST to http://localhost:8000/api/v1/tickets
  └─ Includes JWT token in Authorization header

STEP 4: Backend Processing
  └─ FastAPI receives request
  └─ Validates JWT token ✓
  └─ Checks user permissions ✓
  └─ Calls create_ticket() function
    ├─ Generates ticket number (PHM-001)
    ├─ Creates database record
    ├─ Saves to PostgreSQL
    └─ Returns ticket data

STEP 5: Background Tasks (Celery)
  └─ Trigger JIRA sync task
    ├─ Call JIRA API
    ├─ Create JIRA issue
    ├─ Link to ticket
    └─ Save link in DB
  
  └─ Trigger Slack notification task
    ├─ Send message to #platform-support
    └─ "✅ New ticket PHM-001 created: API Rate..."

STEP 6: Return to Frontend
  └─ API returns ticket data with ID
  └─ Redux updates ticketsSlice
  └─ React re-renders tickets list

STEP 7: User Sees Result
  └─ New ticket appears in list
  └─ Dashboard stats updated (12 → 13 open)
  └─ JIRA issue created automatically
  └─ Slack notification posted
  └─ SLA deadline calculated
```

---

## 🎯 Feature Comparison Matrix

| Feature | Status | Visible On | Who Uses |
|---------|--------|-----------|----------|
| **Create Ticket** | ✅ Live | Tickets page | Support agents |
| **Update Status** | ✅ Live | Ticket detail | Support agents |
| **View Dashboard** | ✅ Live | / | Everyone |
| **See Analytics** | ✅ Live | Analytics page | Managers |
| **Manage Team** | ✅ Live | Team page | Admins |
| **On-Call Schedule** | ✅ Live | Schedule page | Everyone |
| **Chat with AI** | ✅ Live | Ticket detail | Support agents |
| **Slack Sync** | ✅ Live | Background | Automatic |
| **JIRA Sync** | ✅ Live | Background | Automatic |
| **SLA Tracking** | ✅ Live | Dashboard | Everyone |

---

## 🚀 Key Takeaways

**PHEME is basically:**
```
Support Tickets + Chat + JIRA + Slack + AI = One integrated system

User Journey:
  Login → Dashboard → Pick Ticket → Update → Synced to JIRA/Slack → Done
  
All without leaving the app!
```

**For support teams:** One place to manage everything
**For AI:** Can understand context and help automatically
**For managers:** See full metrics and team performance
**For developers:** Modern stack (React + FastAPI + AI)
