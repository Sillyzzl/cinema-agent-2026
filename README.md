# 🎬 Cinema-Agent-2026: 基于 LangGraph 的自治型电影推荐与自愈式知识自繁衍智能体

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![LangGraph](https://img.shields.io/badge/Infra-LangGraph-red.svg)
![VectorDB](https://img.shields.io/badge/Memory-Qdrant-green.svg)

本项目是一个 2026 生产级大模型 Web 自动化智能体系统。针对传统 Selenium 爬虫“UI 变动即 Crash”的脆弱性，以及传统 RAG 系统“知识时效性滞后”的痛点，本项目通过 LangGraph 构建闭环状态机，实现了**感知层降维去噪、认知层 CoT 规划反思、执行层 JS 物理穿透、以及 RAG 知识自发扩容**的端到端闭环生态。

---

## 🏗️ 系统架构图 (System Architecture)

```text
                       +-----------------------+
                       |   User Input Query    |
                       +-----------------------+
                                   |
                                   v
                +-------------------------------------+
                |     Hybrid RAG Engine (Qdrant)      |
                |    (Semantic Vector + Sentiment)    |
                +-------------------------------------+
                                   |
                 +-----------------+-----------------+
                 | [Score >= 0.78]                   | [Score < 0.78]
                 v (本地命中)                        v (本地未命中 / 唤醒智能体)
       +--------------------+            +-----------------------------------+
       | Output Rec Result  |            |   LangGraph Agentic Flow Start    |
       +--------------------+            +-----------------------------------+
                 |                                         |
                 v                                         v
              [ END ]                            +-------------------+
                                                 |   Planner Node    | <---------+
                                                 |   (Gemini CoT)    |           |
                                                 +-------------------+           |
                                                           |                     |
                                                           v                     | (多轮自愈循环)
                                                 +-------------------+           |
                                                 |   Executor Node   |           |
                                                 | (Visible Chrome)  |           |
                                                 +-------------------+           |
                                                           |                     |
                                                           v                     |
                                                 +-------------------+           |
                                                 |  Validator Node   | ----------+
                                                 | (Exception Catch) | [Continue]
                                                 +-------------------+
                                                           |
                                        +------------------+------------------+
                                        | (Extract Success)                   | (Retry >= 10 / Fail)
                                        v                                     v
                             +--------------------+                 +--------------------+
                             |   Memory Update    |                 |   Abort & Output   |
                             |    (DB Upsert)     |                 |  Fallback Result   |
                             +--------------------+                 +--------------------+
                                        |                                     |
                                        v                                     v
                             +--------------------+                        [ END ]
                             | Re-run Hybrid RAG  |
                             +--------------------+
                                        |
                                        v
                             +--------------------+
                             | Final Output (SR%) |
                             +--------------------+
                                        |
                                        v
                                     [ END ]