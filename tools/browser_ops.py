# tools/browser_ops.py
from pydantic import BaseModel, Field
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from typing import Optional

# ==========================================
# 1. 定义 Pydantic v2 输入/输出 Schema
# ==========================================

class ClickElementInput(BaseModel):
    selector: str = Field(..., description="元素的 CSS Selector 或 XPath")
    by_type: str = Field(default="css selector", description="定位方式，如 'css selector', 'xpath', 'id'")
    timeout: int = Field(default=10, description="显式等待的超时时间（秒）")

class ExtractTextInput(BaseModel):
    selector: str = Field(..., description="要提取文本的元素选择器")
    by_type: str = Field(default="css selector", description="定位方式")

class ActionOutput(BaseModel):
    success: bool = Field(..., description="动作是否成功执行")
    data: Optional[str] = Field(default=None, description="提取到的数据或页面状态")
    error_msg: Optional[str] = Field(default=None, description="失败时的错误堆栈信息")

# ==========================================
# 2. 封装原子函数 (Pure Functions)
# ==========================================

def get_by_enum(by_type: str):
    """辅助函数：将字符串转换为 Selenium 的 By 对象"""
    mapping = {
        "css selector": By.CSS_SELECTOR,
        "xpath": By.XPATH,
        "id": By.ID,
        "class name": By.CLASS_NAME
    }
    return mapping.get(by_type.lower(), By.CSS_SELECTOR)

def click_element(driver: webdriver.Chrome, params: ClickElementInput) -> ActionOutput:
    """原子工具：等待元素可见并点击"""
    try:
        by = get_by_enum(params.by_type)
        element = WebDriverWait(driver, params.timeout).until(
            EC.element_to_be_clickable((by, params.selector))
        )
        element.click()
        return ActionOutput(success=True, data="Click successful")
    except Exception as e:
        return ActionOutput(success=False, error_msg=f"Click failed: {str(e)}")

def extract_text(driver: webdriver.Chrome, params: ExtractTextInput) -> ActionOutput:
    """原子工具：提取指定元素的纯文本"""
    try:
        by = get_by_enum(params.by_type)
        # 寻找元素，这里只需存在即可，不一定要 clickable
        element = driver.find_element(by, params.selector)
        text_content = element.text.strip()
        return ActionOutput(success=True, data=text_content)
    except Exception as e:
        return ActionOutput(success=False, error_msg=f"Extract failed: {str(e)}")

# ==========================================
# 简单测试代码（可以在 Spyder 里直接运行）
# ==========================================
if __name__ == "__main__":
    # 初始化一个隐形的浏览器用于测试
    options = webdriver.ChromeOptions()
    options.add_argument('--headless') 
    driver = webdriver.Chrome(options=options)
    
    try:
        driver.get("https://www.example.com")
        
        # 测试提取文本
        extract_params = ExtractTextInput(selector="h1", by_type="css selector")
        result = extract_text(driver, extract_params)
        
        print(f"提取测试结果: {result.model_dump_json(indent=2)}")
        
    finally:
        driver.quit()