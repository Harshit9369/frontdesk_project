# Luxe Salon AI Receptionist

An intelligent voice AI receptionist system built with LiveKit Agents, React, and Python. The system handles customer inquiries, escalates unknown questions to supervisors, and maintains a dynamic knowledge base.


## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Design Decisions](#design-decisions)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Future Improvements](#future-improvements)


## Overview

This project implements a complete **human-in-the-loop AI supervision system** for **Frontdesk's AI receptionist**. When the AI encounters questions it cannot answer, it gracefully escalates to a human supervisor, follows up with the customer automatically, and updates its knowledge base to handle similar questions in the future.

The system demonstrates:

- **Real-time voice interaction** using LiveKit Agents  
- **Intelligent knowledge retrieval** with semantic search  
- **Clean request lifecycle management** (*pending → resolved/timeout*)  
- **Automatic customer follow-up** upon supervisor response  
- **Dynamic knowledge base updates**  
- **Production-ready error handling and logging**

## Key Features

### AI Agent Capabilities

- **Voice-based conversational interface** using LiveKit  
- **Natural language understanding** with LLM (Llama 3.3 via Groq)  
- **Real-time speech-to-text** using Deepgram Nova 2  
- **Text-to-speech responses** powered by Deepgram Aura  
- **Function calling** for knowledge lookup and escalation  

---

### Knowledge Management

- **Semantic search** using sentence transformers 
- **Keyword-based fallback search** for robustness  
- **Special handling** for categorical queries (e.g., “list all services”)  
- **Automatic embedding generation** for new knowledge entries  
- **Category-based organization:**  
  - `business_info`  
  - `services`  
  - `appointments_policy`  
  - `other`  

---

### Escalation System

- **Automatic escalation** when knowledge lookup fails  
- **UUID-based request tracking** for unique identification  
- **Timeout management** *(configurable, default: 60 minutes)*  
- **Status lifecycle:** `pending → resolved/timeout`  
- **Simulated webhook notifications** (console logging for testing)  

---

### Supervisor Interface

- **Real-time dashboard** displaying system statistics  
- **Pending requests queue** with live updates  
- **Request history tracking** for auditability  
- **Knowledge base management** integrated in UI  
- **One-click answer submission** for efficiency  
- **Optional knowledge base updates** during resolution  

---

### Customer Follow-up

- **Polling mechanism** for supervisor responses  
- **Automatic notification delivery** once resolved  
- **Natural message formatting** for professional tone  
- **Delivery status tracking** for reliability


## Design Decisions

### 1. **Semantic vs Keyword Search**

**Semantic Search Benefits:**
- Handles paraphrased questions (e.g., "booking appointment" matches "how to reserve")
- Similarity scoring provides confidence metrics
- Better for natural language variations

**Keyword Search Benefits:**
- Faster for exact matches
- Works without embeddings

**Decision:** Primary semantic with keyword fallback for robustness.

### 2. **SQLite for Persistence**

**Why SQLite:**
- Zero configuration - file-based
- ACID transactions for data safety
- Good for <1M rows (suitable for small salon operations)
- Easy backups (just copy file)

**Consider PostgreSQL for:** Large scale, multi-user, real-time sync

### 3. **Single Request ↔ Multiple Escalations**

**Decision:** One customer query = One escalation request

If customer asks multiple questions in one session:
- Each new unknown question → New escalation
- Supervisor can batch-answer related questions
- Prevents duplicate answers for same question

### 4. **Polling vs WebSocket for Follow-ups**

**Current:** HTTP polling (5-second interval)

**Why Polling:**
- Simple to implement
- No persistent connection overhead
- Works with stateless architecture

**Why WebSocket would be better:**
- Real-time updates (vs 5-sec delay)
- Lower server load
- Better for active supervision

**Future:** Consider Socket.IO upgrade


## Prerequisites

Before getting started, ensure you have the following installed and configured:

- **Python 3.9 or higher**  
- **Node.js 16+** and **npm**  
- **LiveKit account** *(free tier available)*  
- **Groq API key** *(free tier available)*  
- **Deepgram API key** *(free credits available)*

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Harshit9369/frontdesk_project.git
cd frontdesk_project
```

### 2. Backend Setup

- Create a python virtual environment:
```bash
python -m venv venv
```

- Activate the environment:
```bash
# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

- Install Python dependencies:
```bash
pip install -r requirements.txt
```

### 3. Frontend Setup
Navigate to the frontend directory and install dependencies:

```bash
cd frontend
npm install
cd ..
```

### Configuration:

#### 1. Create Environment File:
Create a .env file in the project root:
```bash
cp .env.example .env
```

#### 2. Configure API Keys:
Edit .env with your credentials:
```bash
# LiveKit Configuration
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key_here
LIVEKIT_API_SECRET=your_api_secret_here

GROQ_API_KEY=your_groq_api_key_here

DEEPGRAM_API_KEY=your_deepgram_api_key_here

FLASK_SECRET_KEY=your_random_secret_key
```

