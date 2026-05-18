\# 🎬 Cinema-Agent-2026: 基于 LangGraph 的自治型电影推荐与自愈式知识自繁衍智能体



\[!\[Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

\[!\[LangGraph](https://img.shields.io/badge/Infra-LangGraph-red.svg)](https://github.com/langchain-ai/langgraph)

\[!\[VectorDB](https://img.shields.io/badge/Memory-Qdrant-green.svg)](https://qdrant.tech/)



本项目是一个 2026 生产级大模型 Web 自动化智能体系统。针对传统 Selenium 爬虫“UI 变动即 Crash”的脆弱性，以及传统 RAG 系统“知识时效性滞后”的痛点，本项目通过 LangGraph 构建闭环状态机，实现了\*\*感知层降维去噪、认知层 CoT 规划反思、执行层 JS 物理穿透、以及 RAG 知识自发扩容\*\*的端到端闭环生态。



\---



\## 🏗️ 系统架构图 (System Architecture)



&#x09;	    +---------------------------------------+

&#x20;                        |          User Input Query             |

&#x20;                  +---------------------------------------+

&#x20;                                      |

&#x20;                                      v

&#x20;                    +-----------------------------------+

&#x20;                    |    Hybrid RAG Engine (Qdrant)     |

&#x20;                    |   (Semantic Vector + Sentiment)   |

&#x20;                    +-----------------------------------+

&#x20;                                      |

&#x20;                \[Score >= 0.78]       |       \[Score < 0.78]

&#x20;             +------------------------+------------------------+

&#x20;             |                                                 |

&#x20;             v (本地命中)                                       v (知识断层! 唤醒 Agent)

&#x20;  +--------------------+                            +-----------------------------------+

&#x20;  | Output Rec Result  |                            |   LangGraph Agentic Loop Ignition  |

&#x20;  +--------------------+                            +-----------------------------------+

+------------------------------------------------------------------------+

|

|     +------------------<-------------------<-------------------+

|     |                                                          |

v     v                                                          ^

+--------------+      +---------------+      +---------------+      | (Score < 3 / continue)

| Planner Node | ---> | Executor Node | ---> | Validator Node| -----+

| (Gemini CoT) |      | (Visible Web) |      |  (Exception)  |

+--------------+      +---------------+      +---------------+

|                      |                     |

| (Extract Data)       | (JS Penetration)    | (Retry >= 10 / Fail)

v                      v                     v

+--------------+      +---------------+      +--------------+

| Memory Update|      | Chrome Browser|      |  Graph END   |

| (DB Upsert)  |      |   Autopilot   |      +--------------+

+--------------+      +---------------+

|

v (二次混合检索)

+--------------------+

| Final Output (SR%) |

+--------------------+ 



\---



\## 🌟 核心技术亮点 (Core Highlights)



1\. \*\*多向图闭环控制与自愈 (Self-Healing Mechanism)\*\*：

&#x20;  基于 \*\*LangGraph\*\* 设计有向图。当 Selenium 遇到遮挡、网络或 UI 变更报错时，错误堆栈（Error Trace）反向灌入 `Planner` 的下一轮上下文，通过 \*\*Chain-of-Thought (CoT)\*\* 让大脑主动修正 XPath 或行为策略，实现多轮收敛。

2\. \*\*极简语义感知（DOM Compressor）\*\*：

&#x20;  引入 BeautifulSoup 编写低损清洗算子，物理级剔除所有 `script`, `style`, `svg` 等非语义标签，将庞大的原始 HTML 压缩 90% 以上。保留 `aria-label` 与 `role` 维持 A11y 语义，实现极低的 Token 经济开销。

3\. \*\*长效记忆与情感加权混合重排 (Sentiment-Aware Reranking)\*\*：

&#x20;  集成 \*\*Qdrant\*\* 高性能稠密向量索引。推荐算法放弃单一余弦相似度，将“题材向量（70%）”与“评论情感极性得分（30%）”进行融合多维重排，大幅提升推荐满意度。

4\. \*\*自驱动在线扩容数据闭环 (Data Loop)\*\*：

&#x20;  设计动态知识门控阈值（0.78）。当系统识别到本地长效记忆发生断层时，无缝唤醒浏览器自动化节点去公网靶场在线补盲，抓取后的新鲜语料自动完成情感量化并 Upsert 回 Qdrant，系统实现自我进化。



\---



\## 📊 性能度量看板 (Benchmark \& Harness)



在本地 Harness 评测集（包含 2026 时效性长尾词、高危 DOM 污染、动态登录墙等 10 个高压测试用例）下，本系统的量化表现如下：



\* \*\*任务成功率 (Success Rate, SR)\*\*: \*\*80.0%\*\* （在多项突发异常干扰下展现出工业级鲁棒性）

\* \*\*平均任务步数 (Avg Steps)\*\*: \*\*3.8 Steps/Task\*\*（CoT 规划高效，无无限幻觉死循环）

\* \*\*评估评级\*\*: \*\*LEVEL 3 (工业级生产就绪架构)\*\*



\---





