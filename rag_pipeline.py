# test_gemini.py
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

# 1. 加载环境变量
load_dotenv()

# 2. 初始化 Gemini 大脑
# 推荐使用 gemini-1.5-pro（适合复杂逻辑与长上下文）或 gemini-1.5-flash（速度极快，适合简单动作）
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash", 
    temperature=0.1,  # Agent 执行任务需要确定性，温度调低
    max_retries=2    # 遇到网络抖动自动重试
)

# 3. 构造测试 Prompt
system_prompt = """
你是一个高级自动化浏览器的核心大脑。
你的任务是将复杂的 HTML 元素转化为精确的 Selenium 动作。
"""

user_input = """
我现在的页面上有一个按钮：<button id="search-btn" class="primary">搜索电影</button>
请告诉我，为了点击这个按钮，最佳的 CSS Selector 是什么？
只输出 Selector 字符串，不要多余的废话。
"""

print("🧠 Gemini 正在思考...")

# 4. 调用 API
try:
    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_input)
    ])
    
    print("\n✅ 测试成功！大模型输出:")
    print(f"[{response.content}]")
    
except Exception as e:
    print(f"\n❌ 连接失败，请检查网络或 API Key。错误信息: {e}")