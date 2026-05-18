# main.py
import os
from selenium import webdriver
from tools.browser_ops import extract_text, ExtractTextInput

def main():
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    driver = webdriver.Chrome(options=options)
    
    try:
        driver.get("https://www.google.com") # 或者你感兴趣的电影网站
        params = ExtractTextInput(selector="body")
        result = extract_text(driver, params)
        
        if result.success:
            print("成功抓取页面内容！")
            # 之后这里可以对接你的 LLM 进行语义分析
    finally:
        driver.quit()

if __name__ == "__main__":
    main()