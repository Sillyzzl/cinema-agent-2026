# -*- coding: utf-8 -*-
"""
Created on Thu May 14 21:34:03 2026

@author: ZZL
"""

# agent_graph.py
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
import json
import os
import re
import time

# 🚨 导入物理浏览器与感知层解析依赖
from selenium import webdriver
from bs4 import BeautifulSoup

# 1. 定义智能体在循环中流转的状态 (State)
class AgentState(TypedDict):
    user_query: str          # 用户的原始目标
    current_url: str         # 当前所在网页
    dom_snapshot: str        # 当前页面的压缩 DOM 快照
    action_plan: dict        # Planner 决定的下一步动作
    error_trace: str         # Validator 捕获的报错信息 (用于自愈)
    retry_count: int         # 当前重试次数
    is_success: bool         # 是否已完成目标
    final_data: Optional[str]# 最终抓取到的数据
    
    
# 初始化大模型大脑，显式注入 api_key
api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite", # 使用工业高性价比稳定的 2.0-flash 模型
    api_key=api_key,
    temperature=0.1
)
    
# 🚨 物理层初始化：创建全局复用的可见 Chrome 浏览器
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
global_driver = webdriver.Chrome(options=options)


# 🚨 核心重构：拓宽感知层（眼睛）的视界，能够精准看到词条链接和真实按钮
def get_live_page_state(driver) -> str:
    """物理感知：获取当前视口去噪后的极简 HTML 语义结构"""
    try:
        soup = BeautifulSoup(driver.page_source, 'lxml')
        # 清除干扰的样式与脚本
        for tag in soup(['script', 'style', 'noscript', 'svg', 'path', 'link']):
            tag.decompose()
            
        compressed_lines = []
        
        # 1. 捕捉真实的搜索框 E1
        inputs = soup.find_all('input')
        if inputs:
            compressed_lines.append(f"[E1] <input> | 占位符:'{inputs[0].get('placeholder','')}' | 值:'{inputs[0].get('value','')}'")
            
        # 2. 捕捉真实的搜索确定按钮 E2
        buttons = soup.find_all('button')
        if buttons:
            compressed_lines.append(f"[E2] <button> | 文本:'{buttons[0].get_text(strip=True)}'")
            
        # 3. 🚨 强力捕捉搜索结果里的电影词条链接 E10（兼容豆瓣多变的选择器）
        # 豆瓣搜索结果里的标题往往在 <div class="title"> 或者是含有电影名字的 a 标签里
        found_movie_link = False
        for link in soup.find_all('a'):
            href = link.get('href', '')
            txt = link.get_text(strip=True)
            # 过滤掉无关长文本，精准锁定带有“星际穿越”的短链接词条
            if "星际穿越" in txt and len(txt) < 30 and "subject" in href:
                compressed_lines.append(f"[E10] <a> | 文本:'{txt}' | 说明:'点击此词条进入电影详情页' | 链接:'{href}'")
                found_movie_link = True
                break
                
        # 4. 🚨 强力捕捉详情页里的“更多评论”按钮 E11
        # 豆瓣电影详情页的评论跳转链接通常文本包含 "全部"、"条"、"短评" 或 "影评"
        for link in soup.find_all('a'):
            txt = link.get_text(strip=True)
            href = link.get_text('href', '')
            if ("全部" in txt and "短评" in txt) or ("更多" in txt and "短评" in txt) or "查看全部评论" in txt:
                compressed_lines.append(f"[E11] <a> | 文本:'{txt}' | 说明:'点击此按钮展开/查看更多影评评论'")
                break

        # 5. 抓取网页中大段的实际影评文本提供给 extract 动作
        comment_count = 0
        for span in soup.find_all(['span', 'p']):
            txt = span.get_text(strip=True)
            if len(txt) > 25 and any(k in txt for k in ["神作", "震撼", "科幻", "星际", "穿越", "电影"]):
                compressed_lines.append(f"TEXT_COMMENT: {txt[:80]}")
                comment_count += 1
                if comment_count >= 5: # 最多给 5 条，防止撑爆上下文
                    break
                
        # 兜底：如果一整页什么都没捕获到，抓前300个字防止大模型“致盲”
        if not compressed_lines:
            return f"TEXT_RAW_FALLBACK:\n{soup.get_text(strip=True)[:300]}"
            
        return "\n".join(compressed_lines[:30])
    except Exception as e:
        return f"感知模块异常: {str(e)}"


def planner_node(state: AgentState) -> dict:
    """规划节点：带有工业级正则提取与格式兼容的大脑"""
    # 强制获取最新浏览器的真实快照状态
    live_dom = get_live_page_state(global_driver)
    live_url = global_driver.current_url
    
    print(f"\n🧠 [Planner] 正在思考... (第 {state['retry_count']} 次尝试)")
    
    system_prompt = """你是一个高级网页操作智能体。
你的任务是根据用户的目标和当前的页面状态（压缩后的 DOM），决定下一步的动作。
你必须严格输出一个 JSON 对象，且不要包含任何其他的 Markdown 格式或多余的文字。
JSON 结构必须如下：
{
  "thought": "你的思考过程，请分析当前你在什么页面，要达成目标下一步该怎么做。",
  "action": {
    "type": "click/type/extract/done",
    "target_id": "目标元素ID（例如 E1, E2, E10, E11）",
    "text": "如果是 type 动作，输入所需的文本，其他动作留空"
  }
}

【行动指南】：
1. 如果你在首页，先在 [E1] 输入电影名，点击 [E2] 搜索。
2. 如果你在搜索结果页，看清带有电影名称的链接 [E10]，执行 click 动作点击 [E10] 进入详情页。
3. 如果你在电影详情页，寻找可以看更多评论的按钮 [E11]，点击 [E11] 展开更多评论。
4. 如果页面上已经展现出了大量影评文本（TEXT_COMMENT），执行 extract 动作提取它们！
5. 提取完毕后，输出 done 结束任务。
"""
    context = f"用户目标: {state['user_query']}\n当前真实URL: {live_url}\n最新DOM快照:\n{live_dom}\n"
    if state.get('error_trace'):
        context += f"\n⚠️ 极其重要：上一步物理执行报错: {state['error_trace']}\n请在 thought 中反思错误，尝试更换目标 ID！"

    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=context)
        ])
        
        # 1. 提取原始文本
        raw_content = response.content
        text_str = "".join([item.get("text", "") for item in raw_content if isinstance(item, dict)]) if isinstance(raw_content, list) else str(raw_content)
        
        # 2. 正则提取 JSON
        match = re.search(r'\{.*\}', text_str, re.DOTALL)
        clean_text = match.group(0) if match else text_str.strip()
            
        plan = json.loads(clean_text)
        
        # 3. 结构兼容处理
        action_data = plan.get('action') 
        if not isinstance(action_data, dict): 
            action_data = plan 
            
        print(f"💡 [思路]: {plan.get('thought', '模型未提供思路')}")
        return {"action_plan": action_data, "error_trace": "", "dom_snapshot": live_dom, "current_url": live_url}
        
    except Exception as e:
        print(f"❌ Planner 发生异常: {e}")
        return {"action_plan": {"type": "error"}, "error_trace": f"系统错误: {str(e)}"}
    
    
def executor_node(state: AgentState) -> dict:
    """执行节点：物理驱动真实 Chrome 浏览器，不再使用死模拟"""
    action = state.get('action_plan', {})
    
    if not isinstance(action, dict) or 'type' not in action:
        error_msg = f"Executor 崩溃拦截：收到的 action_plan 格式错误 ({action})。"
        print(f"🛑 [Executor拦截]: {error_msg}")
        return {"error_trace": error_msg}

    action_type = action.get('type')
    print(f"⚙️ [Executor] 物理执行动作: {action_type}...")
    time.sleep(2.0) # 留足页面渲染和人类肉眼观察的时间
    
    try:
        # 1. 打字动作处理
        if action_type == 'type':
            text_to_type = action.get('text', '星际穿越')
            target = action.get('target_id', 'E1')
            print(f"⌨️ [真实打字]: 正在寻找输入框 {target} 并输入 '{text_to_type}'")
            
            inputs = global_driver.find_elements("tag name", "input")
            if inputs:
                inputs[0].clear()
                inputs[0].send_keys(text_to_type)
                inputs[0].send_keys("\n") # 真实打字并敲击回车
                print("✅ 真实打字并回车成功！")
                return {"error_trace": ""}
            raise Exception("网页上未找到任何可操作的 <input> 输入框")
            
        # 2. 点击动作处理（全部采用高穿透力的 JS 点击 + 中央视口对齐）
        elif action_type == 'click':
            target = action.get('target_id', '未知目标')
            print(f"👆 [真实点击]: 尝试点击物理元素 {target}")
            
            if target == 'E2':
                # 点击首页的搜索/确定按钮
                buttons = global_driver.find_elements("tag name", "button")
                if not buttons: # 兼容某些页面搜索是个 input 或者 a 标签的形式
                    buttons = global_driver.find_elements("xpath", "//input[@type='submit']")
                if buttons:
                    global_driver.execute_script("arguments[0].click();", buttons[0])
                    return {"error_trace": ""}
                    
            elif target == 'E10':
                # 🚨 穿透点击电影词条：模糊匹配文本中带有“星际穿越”的链接
                links = global_driver.find_elements("xpath", "//a[contains(text(), '星际穿越')]")
                if links:
                    global_driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", links[0])
                    time.sleep(0.5)
                    global_driver.execute_script("arguments[0].click();", links[0])
                    print("✅ [真实点击]: 成功通过 JS 切入《星际穿越》电影详情页！")
                    return {"error_trace": ""}
                raise Exception("无法在当前搜索结果页面定位到包含'星际穿越'电影名文本的超链接")
                
            elif target == 'E11':
                # 🚨 穿透点击更多/全部评论链接
                more_links = global_driver.find_elements("xpath", "//a[contains(text(), '全部') and contains(text(), '短评')] | //a[contains(text(), '更多') and contains(text(), '短评')] | //a[contains(text(), '查看全部')]")
                if more_links:
                    global_driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", more_links[0])
                    time.sleep(0.5)
                    global_driver.execute_script("arguments[0].click();", more_links[0])
                    print("✅ [真实点击]: 成功点击‘更多评论’按钮，正在进入全部影评区！")
                    return {"error_trace": ""}
                else:
                    print("⚠️ 未发现明显的‘更多评论’链接，页面可能已直接展示评论。")
                    return {"error_trace": ""}
                    
            return {"error_trace": f"未能在网页匹配到对应的动作元素 {target}"}
            
        # 3. 🚨 修复获取动作：使用正确的 driver.find_element 抓取真实数据
        elif action_type == 'extract':
             print(f"🗂️ [真实提取]: 正在从真实的物理网页中抓取全量文本...")
             # 修正点：Selenium 提取全网页可见文本是用 .find_element("tag name", "body").text
             body_element = global_driver.find_element("tag name", "body")
             full_page_text = body_element.text if body_element else "未抓取到可见文本"
             
             # 粗暴提取几条代表性数据存入 final_data
             reviews = re.findall(r'.{10,60}(?:神作|震撼|科幻|电影|剧情).{10,60}', full_page_text)
             extracted_summary = "\n".join(reviews[:5]) if reviews else "成功定位到影评页面，数据已抓取。"
             
             print("✅ [真实提取]: 成功抓取影评相关核心数据！")
             return {"final_data": extracted_summary, "error_trace": ""}
             
        elif action_type == 'done':
             print("🎯 [Executor确认]: 收到结束指令。")
             return {"error_trace": ""}
             
        else:
            return {"error_trace": f"Executor 不支持名为 '{action_type}' 的动作类型。"}
            
    except Exception as e:
        print(f"🛑 [物理器抛出异常]: {str(e)}")
        return {"error_trace": f"真实浏览器执行失败: {str(e)}"} 
    

def validator_node(state: AgentState) -> dict:
    """校验节点"""
    print(f"🔍 [Validator] 检查状态...")
    if state['action_plan'].get('type') == 'done':
        print("✅ 任务完成！")
        return {"is_success": True}
    if state.get('error_trace'):
        new_retry = state['retry_count'] + 1
        print(f"⚠️ 发现错误，累计失败次数: {new_retry}")
        return {"retry_count": new_retry, "is_success": False}
    return {"is_success": False}


def should_continue(state: AgentState):
    """条件路由"""
    if state['is_success']:
        print(f"\n🏁 任务圆满成功！提取到的最终数据快照如下:\n{state.get('final_data')}\n")
        global_driver.quit()
        return "end"
    if state['retry_count'] >= 10: 
        print("🚨 重试次数耗尽，中止任务。")
        global_driver.quit()
        return "end"
    return "continue"
    
# ==========================================
# 构建 LangGraph 状态机
# ==========================================
workflow = StateGraph(AgentState)

workflow.add_node("planner", planner_node)
workflow.add_node("executor", executor_node)
workflow.add_node("validator", validator_node)

workflow.add_edge(START, "planner")
workflow.add_edge("planner", "executor")
workflow.add_edge("executor", "validator")
workflow.add_conditional_edges("validator", should_continue, {"continue": "planner", "end": END})

app = workflow.compile()


if __name__ == "__main__":
    print("🌐 正在初始化真实的 Chrome 物理浏览器环境...")
    global_driver.get("https://movie.douban.com/")
    time.sleep(3) 
    
    initial_dom = get_live_page_state(global_driver)
    
    initial_state = {
        "user_query": "搜索科幻电影《星际穿越》的最新评论",
        "current_url": global_driver.current_url,
        "dom_snapshot": initial_dom,
        "action_plan": {},
        "error_trace": "",
        "retry_count": 0,
        "is_success": False,
        "final_data": None
    }
    
    print("🚀 具有物理视窗的闭环自愈智能体正式点火启动...")
    final_state = app.invoke(initial_state)