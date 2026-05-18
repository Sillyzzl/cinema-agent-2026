# -*- coding: utf-8 -*-
"""
Created on Thu May 14 21:30:46 2026

@author: ZZL
"""

from bs4 import BeautifulSoup, Comment
import re
from selenium import webdriver

class BrowserPerception:
    def __init__(self):
        # 1. 定义需要彻底“物理毁灭”的无用标签
        self.noise_tags = [
            'script', 'style', 'svg', 'noscript', 'meta', 
            'link', 'iframe', 'canvas', 'path', 'g'
        ]
        
        # 2. 定义对 Agent 决策至关重要的白名单属性
        self.allowed_attrs = [
            'id', 'class', 'role', 'type', 'name', 
            'value', 'placeholder', 'href', 'alt', 'aria-label'
        ]

    def _simplify_dom(self, raw_html: str) -> str:
        """
        核心压缩引擎：将原始 HTML 清洗为极简语义树
        """
        # 使用 lxml 解析器，速度更快，容错性更好
        soup = BeautifulSoup(raw_html, 'lxml')

        # 第一步：清除所有 HTML 注释 (<!-- -->)
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()

        # 第二步：移除所有噪音标签
        for tag in soup(self.noise_tags):
            tag.decompose()

        # 第三步：遍历剩余树，过滤属性并清理空标签
        for tag in soup.find_all(True):
            # 过滤不需要的属性 (如 data-v-xxx, inline style 等)
            attrs = dict(tag.attrs)
            for attr in attrs:
                if attr not in self.allowed_attrs:
                    del tag[attr]
            
            # 美化 class 属性（将 list 转为字符串）
            if 'class' in tag.attrs and isinstance(tag['class'], list):
                tag['class'] = ' '.join(tag['class'])

        # 第四步：转化为字符串并进行极致的空白符压缩
        # 不使用 prettify()，因为换行符也会消耗 Token
        simplified_html = str(soup)
        
        # 移除标签之间的冗余空白
        simplified_html = re.sub(r'>\s+<', '><', simplified_html)
        # 移除连续的空格和换行
        simplified_html = re.sub(r'\s{2,}', ' ', simplified_html)

        return simplified_html.strip()

    def get_page_state(self, driver: webdriver.Chrome) -> str:
        """
        状态观测器：截取当前视口的语义快照
        """
        try:
            # 获取当前渲染完毕的 DOM
            raw_html = driver.page_source
            
            # 调用压缩引擎
            compressed_state = self._simplify_dom(raw_html)
            
            # 可选：记录当前 URL，帮助 Agent 确认页面是否跳转
            current_url = driver.current_url
            
            # 组装最终的 State Prompt
            state_snapshot = f"CURRENT_URL: {current_url}\nDOM_SNAPSHOT:\n{compressed_state}"
            return state_snapshot
            
        except Exception as e:
            return f"Error retrieving page state: {str(e)}"

# =========================================
# 快速测试代码
# =========================================
if __name__ == "__main__":
    # 模拟一段极其臃肿的现代前端 HTML
    dirty_html = """
    <html>
        <head>
            <script>console.log('tracker');</script>
            <style>.btn { color: red; }</style>
        </head>
        <body>
            <!-- 这是开发者注释 -->
            <div id="app" data-v-a1b2c3d4="true" style="margin: 0;">
                <svg viewBox="0 0 100 100"><path d="M10 10 H 90 V 90 H 10 Z"/></svg>
                <h1 class="title main-title" onclick="doSomething()">电影推荐系统</h1>
                <input type="text" id="searchBox" placeholder="输入你想看的电影" data-track="search-input" />
                <button role="button" class="btn btn-primary" aria-label="Search">搜索</button>
            </div>
        </body>
    </html>
    """
    
    perception = BrowserPerception()
    clean_state = perception._simplify_dom(dirty_html)
    
    print("----- 压缩后的 DOM 快照 -----")
    print(clean_state)
    print(f"\n[性能统计] 原始字符数: {len(dirty_html)} -> 压缩后字符数: {len(clean_state)}")