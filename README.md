# Data Analyst Assistant

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-Framework-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4-412991?style=for-the-badge&logo=openai&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-Data_Warehouse-29B5E8?style=for-the-badge&logo=snowflake&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

**A powerful natural language to SQL assistant that transforms plain English questions into Snowflake queries using RAG-enhanced LLM intelligence.**

[Features](#-features) | [Architecture](#-architecture) | [Installation](#-installation) | [Usage](#-usage) | [Configuration](#%EF%B8%8F-configuration)

</div>

---

## Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
  - [High-Level Architecture](#high-level-architecture)
  - [Data Flow Diagram](#data-flow-diagram)
  - [Intent Classification Flow](#intent-classification-flow)
  - [RAG Pipeline](#rag-pipeline)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Installation](#-installation)
- [Configuration](#%EF%B8%8F-configuration)
- [Usage](#-usage)
- [Core Components](#-core-components)
- [Security Features](#-security-features)
- [Knowledge Base](#-knowledge-base)
- [API Reference](#-api-reference)

---

## Overview

The **Data Analyst Assistant** is an intelligent conversational interface that bridges the gap between natural language and SQL. Users can ask questions about their data in plain English, and the system will:

1. **Understand Intent** - Classify whether the question is about data, capabilities, or casual conversation
2. **Generate SQL** - Create optimized Snowflake-compatible SQL queries using GPT-4 with RAG context
3. **Execute Safely** - Run validated queries against Snowflake with safety guardrails
4. **Explain Results** - Convert raw data into natural language insights

---

## Features

### Core Capabilities

| Feature | Description |
|---------|-------------|
| **Natural Language Queries** | Ask questions in plain English - no SQL knowledge required |
| **RAG-Enhanced SQL Generation** | Uses vector similarity search to provide domain context for accurate queries |
| **Conversation Memory** | Maintains context across questions for follow-up queries |
| **Query Preview Mode** | Review generated SQL before execution |
| **CSV Export** | Download query results with one click |
| **Real-time Validation** | Queries are validated before execution |

### Safety & Security

| Feature | Description |
|---------|-------------|
| **SQL Injection Prevention** | Blocked keywords prevent destructive operations |
| **Read-Only Operations** | Only SELECT queries are allowed |
| **Query Validation** | Syntax and security checks before execution |
| **Credential Protection** | Environment-based configuration |

### User Experience

| Feature | Description |
|---------|-------------|
| **Streamlit Chat Interface** | Modern, responsive chat UI |
| **Query History** | View previous queries and results |
| **Error Handling** | User-friendly error messages with suggestions |
| **Dark/Light Mode** | Streamlit native theme support |

---

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              DATA ANALYST ASSISTANT                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                         PRESENTATION LAYER                               │    │
│  │                                                                          │    │
│  │   ┌──────────────────────────────────────────────────────────────────┐  │    │
│  │   │                    Streamlit Chat Interface                       │  │    │
│  │   │                      (interface/chat_ui.py)                       │  │    │
│  │   │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐   │  │    │
│  │   │  │ Chat Input  │  │ Chat History│  │ Sidebar Controls        │   │  │    │
│  │   │  │             │  │             │  │ - Preview Mode Toggle   │   │  │    │
│  │   │  │             │  │             │  │ - Clear Conversation    │   │  │    │
│  │   │  │             │  │             │  │ - Clear Cache           │   │  │    │
│  │   │  └─────────────┘  └─────────────┘  └─────────────────────────┘   │  │    │
│  │   └──────────────────────────────────────────────────────────────────┘  │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                        │                                         │
│                                        ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                         APPLICATION LAYER                                │    │
│  │                                                                          │    │
│  │   ┌──────────────────────────────────────────────────────────────────┐  │    │
│  │   │                    LangChain Processing Pipeline                  │  │    │
│  │   │                        (core/chains.py)                           │  │    │
│  │   │                                                                   │  │    │
│  │   │  ┌─────────────────┐    ┌─────────────────────────────────────┐  │  │    │
│  │   │  │    Intent       │    │         Response Handlers            │  │  │    │
│  │   │  │   Classifier    │───▶│  ┌─────────┐ ┌─────────┐ ┌────────┐ │  │  │    │
│  │   │  │                 │    │  │  Meta   │ │ Casual  │ │  Data  │ │  │  │    │
│  │   │  │  - meta         │    │  │ Handler │ │ Handler │ │ Query  │ │  │  │    │
│  │   │  │  - casual       │    │  └─────────┘ └─────────┘ │ Chain  │ │  │  │    │
│  │   │  │  - data_query   │    │                          └────────┘ │  │  │    │
│  │   │  │  - out_of_ctx   │    └─────────────────────────────────────┘  │  │    │
│  │   │  └─────────────────┘                                              │  │    │
│  │   │                                                                   │  │    │
│  │   │  ┌─────────────────────────────────────────────────────────────┐ │  │    │
│  │   │  │                 Conversation Memory                          │ │  │    │
│  │   │  │   - Stores last 10 exchanges                                 │ │  │    │
│  │   │  │   - Provides context for follow-up questions                 │ │  │    │
│  │   │  │   - Tracks recent SQL queries                                │ │  │    │
│  │   │  └─────────────────────────────────────────────────────────────┘ │  │    │
│  │   └──────────────────────────────────────────────────────────────────┘  │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                        │                                         │
│                    ┌───────────────────┼───────────────────┐                    │
│                    ▼                   ▼                   ▼                    │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │                          DATA LAYER                                      │    │
│  │                                                                          │    │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐   │    │
│  │  │   Vector Store   │  │  Database Layer  │  │   Knowledge Base     │   │    │
│  │  │  (embeddings.py) │  │  (database.py)   │  │      (CSV files)     │   │    │
│  │  │                  │  │                  │  │                      │   │    │
│  │  │  ┌────────────┐  │  │  ┌────────────┐  │  │  ┌────────────────┐  │   │    │
│  │  │  │   FAISS    │  │  │  │ Snowflake  │  │  │  │ Field          │  │   │    │
│  │  │  │   Index    │  │  │  │ Connector  │  │  │  │ Descriptions   │  │   │    │
│  │  │  └────────────┘  │  │  └────────────┘  │  │  └────────────────┘  │   │    │
│  │  │                  │  │                  │  │                      │   │    │
│  │  │  ┌────────────┐  │  │  ┌────────────┐  │  │  Dataset: orders     │   │    │
│  │  │  │  OpenAI    │  │  │  │   Query    │  │  │  Dataset: returns    │   │    │
│  │  │  │ Embeddings │  │  │  │ Validator  │  │  │  Dataset: products   │   │    │
│  │  │  └────────────┘  │  │  └────────────┘  │  │  Dataset: suppliers  │   │    │
│  │  └──────────────────┘  └──────────────────┘  └──────────────────────┘   │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
            ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
            │   OpenAI     │    │  Snowflake   │    │    FAISS     │
            │   GPT-4      │    │  Data        │    │   Vector     │
            │   API        │    │  Warehouse   │    │   Store      │
            └──────────────┘    └──────────────┘    └──────────────┘
```

### Data Flow Diagram

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                            USER QUERY PROCESSING FLOW                             │
└──────────────────────────────────────────────────────────────────────────────────┘

 User Input                                                              Response
     │                                                                       ▲
     │ "Show me top 10 orders by amount"                                     │
     ▼                                                                       │
┌─────────────────┐                                                 ┌─────────────────┐
│   Streamlit     │                                                 │   Streamlit     │
│   Chat Input    │                                                 │   Chat Output   │
└────────┬────────┘                                                 └────────┬────────┘
         │                                                                   │
         ▼                                                                   │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              INTENT CLASSIFICATION                               │
│  ┌───────────────────────────────────────────────────────────────────────────┐  │
│  │   GPT-4 classifies input into: meta | casual | data_query | out_of_context │  │
│  └───────────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────┬───────────────────────────────────────────┘
                                      │
         ┌────────────────────────────┼────────────────────────────┐
         │ meta                       │ data_query                 │ casual/out_of_context
         ▼                            ▼                            ▼
┌─────────────────┐      ┌─────────────────────────────┐     ┌─────────────────┐
│  Meta Handler   │      │     DATA QUERY PIPELINE     │     │ Simple Handler  │
│                 │      │                             │     │                 │
│ Returns info    │      │  ┌─────────────────────┐   │     │ Returns static  │
│ about tables    │      │  │   Schema Fetcher    │   │     │ response        │
│ and capabilities│      │  │   (from Snowflake)  │   │     └────────┬────────┘
└────────┬────────┘      │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               │  ┌──────────▼──────────┐   │              │
         │               │  │   RAG Context       │   │              │
         │               │  │   (FAISS + OpenAI   │   │              │
         │               │  │    Embeddings)      │   │              │
         │               │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               │  ┌──────────▼──────────┐   │              │
         │               │  │ Conversation Memory │   │              │
         │               │  │   (Last 5 exchanges)│   │              │
         │               │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               │  ┌──────────▼──────────┐   │              │
         │               │  │   SQL Generator     │   │              │
         │               │  │   (GPT-4 + Schema   │   │              │
         │               │  │    + RAG Context)   │   │              │
         │               │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               │  ┌──────────▼──────────┐   │              │
         │               │  │   Query Validator   │   │              │
         │               │  │   - Blocked keywords│   │              │
         │               │  │   - Syntax check    │   │              │
         │               │  │   - SELECT only     │   │              │
         │               │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               │        ┌────┴────┐         │              │
         │               │        │ Preview │         │              │
         │               │        │  Mode?  │         │              │
         │               │        └────┬────┘         │              │
         │               │     No      │    Yes       │              │
         │               │    ┌────────┴────────┐     │              │
         │               │    │                 │     │              │
         │               │    ▼                 ▼     │              │
         │               │  ┌──────┐     ┌──────────┐ │              │
         │               │  │Execute│     │Show Query│ │              │
         │               │  │Query │     │+ Approve │ │              │
         │               │  └──┬───┘     └────┬─────┘ │              │
         │               │    │               │       │              │
         │               │    │      ┌────────┘       │              │
         │               │    ▼      ▼                │              │
         │               │  ┌─────────────────────┐   │              │
         │               │  │ Snowflake Executor  │   │              │
         │               │  │   (with retry)      │   │              │
         │               │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               │  ┌──────────▼──────────┐   │              │
         │               │  │ Response Generator  │   │              │
         │               │  │ (GPT-4 → Natural    │   │              │
         │               │  │  Language)          │   │              │
         │               │  └──────────┬──────────┘   │              │
         │               │             │               │              │
         │               └─────────────┼───────────────┘              │
         │                             │                              │
         └─────────────────────────────┼──────────────────────────────┘
                                       │
                                       ▼
                              ┌─────────────────┐
                              │ Update Memory   │
                              │ Store in History│
                              │ Display Result  │
                              └─────────────────┘
```

### Intent Classification Flow

```
                              ┌─────────────────────────┐
                              │      User Message       │
                              │   "Show me top orders"  │
                              └───────────┬─────────────┘
                                          │
                                          ▼
                              ┌─────────────────────────┐
                              │    GPT-4 Classifier     │
                              │                         │
                              │  System Prompt:         │
                              │  "You are a friendly    │
                              │   data analyst..."      │
                              └───────────┬─────────────┘
                                          │
                    ┌─────────────────────┼─────────────────────┐
                    │                     │                     │
                    ▼                     ▼                     ▼
         ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
         │      meta        │  │     casual       │  │   data_query     │
         │                  │  │                  │  │                  │
         │ "What can you    │  │ "Hello"          │  │ "Show me sales"  │
         │  do?"            │  │ "How are you?"   │  │ "Top 10 orders"  │
         │ "What tables     │  │ "Good morning"   │  │ "Total revenue"  │
         │  exist?"         │  │                  │  │                  │
         └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
                  │                     │                     │
                  ▼                     ▼                     ▼
         ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
         │  Meta Handler    │  │  Casual Handler  │  │ Full SQL Chain   │
         │                  │  │                  │  │                  │
         │ Lists tables,    │  │ Friendly         │  │ RAG → SQL →      │
         │ capabilities     │  │ greeting         │  │ Execute → NL     │
         └──────────────────┘  └──────────────────┘  └──────────────────┘
```

### RAG Pipeline

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                         RAG (Retrieval-Augmented Generation)                      │
└──────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────┐           ┌─────────────────────────────────────────────────┐
│  Knowledge Base     │           │              FAISS Vector Store                  │
│  (CSV File)         │           │                                                  │
│                     │           │  ┌─────────────────────────────────────────────┐│
│  dataset,field,desc │  ──────▶  │  │         OpenAI Embeddings                    ││
│  orders,ORDER_ID,...│  Indexing │  │         (text-embedding-ada-002)             ││
│  orders,SKU,...     │           │  └─────────────────────────────────────────────┘│
│  returns,RETURN_ID,.│           │                       │                          │
│  products,BRAND,... │           │                       ▼                          │
│  suppliers,VENDOR,..│           │  ┌─────────────────────────────────────────────┐│
│                     │           │  │              Vector Index                    ││
│  49 field           │           │  │         (index.faiss + index.pkl)            ││
│  descriptions       │           │  │                                              ││
└─────────────────────┘           │  │   [0.023, -0.156, 0.892, ...]  ──▶ orders.SKU││
                                  │  │   [0.145, -0.234, 0.567, ...]  ──▶ orders.QTY││
                                  │  │   [0.089, -0.445, 0.234, ...]  ──▶ returns.ID││
                                  │  │                ...                           ││
                                  │  └─────────────────────────────────────────────┘│
                                  └─────────────────────────────────────────────────┘
                                                          │
                                                          │ Query Time
                                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              SEMANTIC SEARCH                                     │
│                                                                                  │
│   User Question: "Show me total sales by ship date"                             │
│                            │                                                     │
│                            ▼                                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  1. Embed Question                                                   │       │
│   │     "Show me total sales by ship date" → [0.112, -0.234, 0.789, ...] │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                            │                                                     │
│                            ▼                                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  2. Similarity Search (k=5)                                          │       │
│   │     Find 5 most similar field descriptions                           │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                            │                                                     │
│                            ▼                                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  3. Filter by Available Tables                                       │       │
│   │     Only return fields from tables user has access to                │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                            │                                                     │
│                            ▼                                                     │
│   Retrieved Context:                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  • orders.SHIPMENT_DATE: Date on which the order was shipped        │       │
│   │  • orders.UNIT_SELLING_PRICE: Selling price per unit at order time  │       │
│   │  • orders.SHIPPED_QTY: Number of units shipped to the customer      │       │
│   │  • orders.ORDER_CREATION_DATE: Date the order was placed            │       │
│   │  • orders.CUST_SHIPPING_COST: Amount charged for shipping           │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           SQL GENERATION PROMPT                                  │
│                                                                                  │
│   Schema:           {table schemas from Snowflake}                              │
│   Field Context:    {retrieved field descriptions}                               │
│   Conv. History:    {last 5 exchanges}                                          │
│   Question:         "Show me total sales by ship date"                          │
│                            │                                                     │
│                            ▼                                                     │
│   Generated SQL:                                                                 │
│   ┌─────────────────────────────────────────────────────────────────────┐       │
│   │  SELECT                                                              │       │
│   │      shipment_date,                                                  │       │
│   │      SUM(CAST(shipped_qty AS DECIMAL) *                              │       │
│   │          CAST(unit_selling_price AS DECIMAL))::STRING AS total_sales │       │
│   │  FROM orders                                                         │       │
│   │  GROUP BY shipment_date                                              │       │
│   │  ORDER BY shipment_date;                                             │       │
│   └─────────────────────────────────────────────────────────────────────┘       │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

### Core Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.9+ | Runtime environment |
| **LangChain** | Latest | LLM orchestration framework |
| **LangChain-OpenAI** | Latest | OpenAI integration for LangChain |
| **LangChain-Community** | Latest | Community integrations (FAISS, SQLDatabase) |
| **OpenAI GPT-4** | gpt-4.1-nano | Intent classification, SQL generation, response generation |
| **Streamlit** | Latest | Web UI framework |
| **Snowflake** | Latest | Cloud data warehouse |
| **FAISS** | CPU version | Vector similarity search |

### Supporting Libraries

| Library | Purpose |
|---------|---------|
| **snowflake-sqlalchemy** | SQLAlchemy dialect for Snowflake |
| **snowflake-snowpark-python** | Snowflake Python API |
| **pandas** | Data manipulation and CSV handling |
| **python-dotenv** | Environment variable management |
| **boto3** | AWS SDK (optional cloud integrations) |
| **langchain_aws** | AWS LangChain integrations |

### Architecture Patterns

| Pattern | Implementation |
|---------|----------------|
| **RAG (Retrieval-Augmented Generation)** | FAISS + OpenAI Embeddings for context retrieval |
| **Chain of Responsibility** | LangChain RunnableSequence for processing pipeline |
| **Intent-Based Routing** | Classifier-driven handler selection |
| **Conversation Memory** | Sliding window memory for context preservation |

---

## Project Structure

```
data-analyst-assistant/
│
├── main.py                          # Application entry point
│
├── config/
│   ├── __init__.py
│   └── settings.py                  # Environment configuration & settings
│
├── core/
│   ├── __init__.py
│   ├── chains.py                    # LangChain chains & intent handlers
│   │   ├── ConversationMemory       # Memory management class
│   │   ├── setup_chains()           # Chain initialization
│   │   ├── intent_classifier        # Intent classification chain
│   │   ├── meta_handler             # Capability questions handler
│   │   ├── casual_handler           # Greeting handler
│   │   ├── out_of_context_handler   # Off-topic handler
│   │   ├── sql_chain                # SQL generation chain
│   │   ├── preview_chain            # Query preview chain
│   │   └── full_chain               # Complete data query chain
│   │
│   ├── database.py                  # Snowflake operations
│   │   ├── QueryValidationError     # Custom exception
│   │   ├── QueryExecutionError      # Custom exception
│   │   ├── ConnectionError          # Custom exception
│   │   ├── get_snowflake_db()       # Connection factory (cached)
│   │   ├── get_schema()             # Schema retrieval (cached)
│   │   ├── validate_query()         # SQL safety validation
│   │   ├── run_query()              # Query execution with retry
│   │   └── clear_cache()            # Cache invalidation
│   │
│   └── embeddings.py                # Vector store operations
│       ├── initialize_faiss_vectorstore()  # FAISS initialization
│       └── get_field_descriptions()        # Semantic search
│
├── interface/
│   ├── __init__.py
│   └── chat_ui.py                   # Streamlit UI components
│       ├── initialize_session()     # Session state setup
│       ├── render_chat()            # Main chat interface
│       ├── process_user_input()     # Input handling
│       ├── handle_data_query()      # Data query processing
│       ├── handle_simple_response() # Simple response handling
│       ├── execute_pending_query()  # Preview mode execution
│       ├── show_error()             # Error display
│       └── get_csv_download_button() # CSV export
│
├── knowledge_base/
│   └── retail_field_descriptions.csv  # Domain knowledge (49 fields)
│       ├── orders (18 fields)         # Order-related field descriptions
│       ├── returns (9 fields)         # Return-related field descriptions
│       ├── products (15 fields)       # Product-related field descriptions
│       └── suppliers (6 fields)       # Supplier-related field descriptions
│
├── faiss_index/                     # Persisted vector embeddings
│   ├── index.faiss                  # FAISS index file (~295KB)
│   └── index.pkl                    # Metadata pickle file (~11KB)
│
├── env/                             # Python virtual environment
│
├── .env                             # Environment variables (credentials)
├── .env.example                     # Environment template
├── .gitignore                       # Git ignore rules
└── requirements.txt                 # Python dependencies
```

---

## Installation

### Prerequisites

- Python 3.9 or higher
- Snowflake account with data access
- OpenAI API key

### Step-by-Step Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd data-analyst-assistant

# 2. Create and activate virtual environment
python -m venv env

# On Linux/macOS:
source env/bin/activate

# On Windows:
env\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env with your credentials (see Configuration section)

# 5. Run the application
streamlit run main.py
```

### Dependencies

```txt
langchain                    # Core LLM orchestration
langchain-openai             # OpenAI integration
langchain-community          # Community tools (FAISS, SQLDatabase)
sqlalchemy                   # Database abstraction
snowflake                    # Snowflake connector
snowflake-sqlalchemy         # SQLAlchemy Snowflake dialect
snowflake-snowpark-python    # Snowflake Python API
jupyter_bokeh                # Visualization support
streamlit                    # Web UI framework
faiss-cpu                    # Vector similarity search
python-dotenv                # Environment management
boto3                        # AWS SDK
langchain_aws                # AWS LangChain integration
```

---

## Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Snowflake Configuration
SNOWFLAKE_ACCOUNT=your_account_identifier     # e.g., abc12345.us-east-1
SNOWFLAKE_USERNAME=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_DATABASE=your_database_name
SNOWFLAKE_SCHEMA=your_schema_name
SNOWFLAKE_WAREHOUSE=your_warehouse_name
SNOWFLAKE_ROLE=your_role_name

# OpenAI Configuration
OPENAI_API_KEY=sk-your-openai-api-key
```

### Configuration Options (config/settings.py)

| Setting | Default | Description |
|---------|---------|-------------|
| `FIELD_DESCRIPTIONS_CSV` | `./knowledge_base/retail_field_descriptions.csv` | Path to field descriptions |
| `FAISS_INDEX_PATH` | `../faiss_index` | Path to FAISS index storage |

### Memory Settings (core/chains.py)

| Setting | Default | Description |
|---------|---------|-------------|
| `max_history` | 10 | Maximum conversation exchanges stored |
| Display history | 5 | Exchanges included in prompt context |

---

## Usage

### Starting the Application

```bash
streamlit run main.py
```

The application will open in your default browser at `http://localhost:8501`.

### Example Queries

#### Data Queries
```
"Show me the top 10 orders by amount"
"What is the total sales by region?"
"List all customers who ordered last month"
"What are the average shipping times?"
"Show me products with the most returns"
```

#### Follow-up Questions (using conversation memory)
```
"Show me the same but for Q1 only"
"Break that down by category"
"What about last year?"
```

#### Meta Questions
```
"What tables do you have access to?"
"What can you help me with?"
"What data is available?"
```

### UI Controls

| Control | Location | Function |
|---------|----------|----------|
| **Query Preview Mode** | Sidebar | Toggle to review SQL before execution |
| **Clear Conversation** | Sidebar | Reset chat history and memory |
| **Download CSV** | Below results | Export query results to CSV |
| **View SQL Query** | Expandable section | See the generated SQL |

---

## Core Components

### 1. Intent Classifier

Categorizes user input into four types:

| Intent | Description | Handler |
|--------|-------------|---------|
| `meta` | Questions about capabilities | Returns table list and features |
| `casual` | Greetings and small talk | Returns friendly response |
| `data_query` | Data analysis questions | Triggers full SQL pipeline |
| `out_of_context` | Unrelated questions | Politely redirects user |

### 2. Conversation Memory

```python
class ConversationMemory:
    - add_exchange(user_msg, assistant_response, query)
    - get_formatted_history() → str (last 5 exchanges)
    - get_recent_queries() → list (last 3 SQL queries)
    - clear()
```

### 3. SQL Generation Chain

```
User Question
      │
      ├──▶ get_schema()           # Fetch Snowflake table schemas
      │
      ├──▶ get_field_descriptions() # RAG semantic search
      │
      ├──▶ get_conversation_history() # Memory context
      │
      └──▶ GPT-4 SQL Generator
              │
              └──▶ Snowflake-compatible SQL
```

### 4. Query Validator

Checks queries for:
- Blocked keywords: `DROP`, `DELETE`, `TRUNCATE`, `UPDATE`, `INSERT`, `ALTER`, `CREATE`, `GRANT`, `REVOKE`
- Query type: Only `SELECT` and `WITH` (CTEs) allowed
- Syntax: Balanced parentheses

---

## Security Features

### SQL Injection Prevention

```python
BLOCKED_KEYWORDS = [
    'DROP', 'DELETE', 'TRUNCATE', 'UPDATE',
    'INSERT', 'ALTER', 'CREATE', 'GRANT', 'REVOKE'
]
```

### Query Validation Pipeline

```
Generated SQL
      │
      ├──▶ Empty check
      │
      ├──▶ Blocked keyword scan (with word boundaries)
      │
      ├──▶ SELECT/WITH prefix check
      │
      ├──▶ Parentheses balance check
      │
      └──▶ ✓ Safe to execute
```

### Credential Protection

- All credentials stored in `.env` (git-ignored)
- Password URL-encoded for safe connection strings
- No credentials logged or displayed

---

## Knowledge Base

### Field Descriptions Schema

```csv
dataset,field_name,description
orders,ORDER_ID,Unique identifier for a specific customer order...
```

### Supported Datasets

| Dataset | Fields | Description |
|---------|--------|-------------|
| **orders** | 18 | Order transactions, shipping, pricing |
| **returns** | 9 | Return transactions, reasons, refunds |
| **products** | 15 | Product catalog, attributes, categorization |
| **suppliers** | 6 | Vendor information, product codes |

### Adding New Field Descriptions

1. Edit `knowledge_base/retail_field_descriptions.csv`
2. Add rows in format: `dataset,field_name,description`
3. Delete `faiss_index/` directory to force re-indexing
4. Restart the application

---

## API Reference

### Core Functions

#### `setup_chains(llm, memory) → tuple`
Initializes all LangChain chains and handlers.

**Returns:** `(intent_classifier, meta_handler, casual_handler, out_of_context_handler, full_chain, preview_chain, memory)`

#### `get_snowflake_db() → SQLDatabase`
Returns cached Snowflake database connection.

#### `run_query(query, max_retries=2, use_cache=True) → tuple`
Executes validated SQL query.

**Returns:** `(raw_response, dataframe, query)`

**Raises:** `QueryValidationError`, `QueryExecutionError`

#### `validate_query(query) → tuple`
Validates SQL query for safety.

**Returns:** `(is_valid: bool, error_message: str | None)`

#### `get_field_descriptions(question, table_info) → str`
Retrieves relevant field descriptions via semantic search.

#### `initialize_faiss_vectorstore(csv_path, force_recreate=False) → FAISS`
Initializes or loads the FAISS vector store.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Connection errors | Check Snowflake credentials in `.env` |
| Empty table list | Verify `SNOWFLAKE_ROLE` has table access |
| Slow responses | Check network latency to Snowflake |
| FAISS errors | Delete `faiss_index/` and restart |
| OpenAI errors | Verify API key and quota |

---

## License

This project is proprietary. All rights reserved.

---

<div align="center">

**Built with LangChain, OpenAI, Snowflake, and Streamlit**

</div>
