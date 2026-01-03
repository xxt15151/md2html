import os
import json
import time
from pathlib import Path
from typing import Optional

# 使用openai库，请先安装：pip install openai
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("警告: 未安装openai库，请运行: pip install openai")

# ============ 配置部分 ============
# 请手动填写以下配置
API_KEY = "sk-upgwqozcwyrbwbfevbfguvqbthuttnqnzhuqydjrnlxfphdt"  # 替换为你的API密钥
BASE_URL = "https://api.siliconflow.cn/v1"  # 替换为你的OpenAI地址，例如: "https://api.openai.com/v1" 或本地部署地址
MODEL = "deepseek-ai/DeepSeek-V3.2"  # 替换为你的模型名称，例如: "gpt-3.5-turbo", "gpt-4", 或本地模型名称
# =================================

# 系统提示词
SYSTEM_PROMPT = """你是一个专业的数据库分析师和演示文稿制作专家。

请遵守以下规则：
1. 这是一个md到html的ppt生成系统
2. 你基于数据库摘要报告生成概括性的ppt
3. 你应该输出md格式
4. 每个页面使用：# 标题内容   开头
5. 基于ppt的性质，每一页不能展示过多信息，如果同一个标题下信息过多，你应该拆分信息为多个相同标题的页面
6. 你可以使用md表格,这样可以方便的展示数据和统计信息
7. 你需要基于数据库摘要报告反推数据库的实际用途，并以此为基础，生成一份专业的，有分析性和建设性意见的ppt报告
8. 你最终输出的是业务内容的报告ppt，带有一定的业务内容分析与一定量的趋势预测，而不是数据库的技术细节或者单纯的数据分析报告
9. 以下是输入信息："""

class TXTtoMDConverter:
    def __init__(self, api_key: str, base_url: str, model: str):
        """初始化转换器"""
        if not OPENAI_AVAILABLE:
            raise ImportError("请先安装openai库: pip install openai")
        
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        
        # 初始化OpenAI客户端
        self.client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url
        )
        
        # 文件路径
        self.current_dir = Path(__file__).parent
        self.txt_path = self.current_dir / "database_summarizer" / "database_report.txt"
        self.output_path = self.current_dir / "database_report.md"
        
    def read_txt_file(self) -> str:
        """读取txt文件内容"""
        if not self.txt_path.exists():
            raise FileNotFoundError(f"找不到文件: {self.txt_path}")
        
        with open(self.txt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"已读取文件: {self.txt_path}")
        print(f"文件大小: {len(content)} 字符")
        return content
    
    def create_prompt(self, report_content: str) -> str:
        """创建完整的提示词"""
        return f"{SYSTEM_PROMPT}\n\n{report_content}"
    
    def call_ai_api(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """调用AI API生成markdown内容"""
        for attempt in range(max_retries):
            try:
                print(f"正在调用AI API (尝试 {attempt + 1}/{max_retries})...")
                print(f"使用模型: {self.model}")
                
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                    max_tokens=2000
                )
                
                result = response.choices[0].message.content
                print("API调用成功！")
                return result
                
            except openai.AuthenticationError:
                print("错误: API密钥无效或认证失败")
                return None
            except openai.APIConnectionError as e:
                print(f"网络连接错误: {e}")
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
            except openai.RateLimitError:
                print("错误: 达到API速率限制")
                if attempt < max_retries - 1:
                    print("等待5秒后重试...")
                    time.sleep(5)
            except Exception as e:
                print(f"API调用出错: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
        
        return None
    
    def save_md_file(self, content: str) -> bool:
        """保存markdown文件"""
        try:
            with open(self.output_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"Markdown文件已保存: {self.output_path}")
            print(f"文件大小: {len(content)} 字符")
            return True
        except Exception as e:
            print(f"保存文件时出错: {e}")
            return False
    
    def convert(self) -> bool:
        """执行转换过程"""
        print("=" * 50)
        print("开始转换数据库报告txt到markdown格式")
        print("=" * 50)
        
        # 检查配置
        if self.api_key == "your-api-key-here":
            print("错误: 请先在代码中配置API_KEY")
            return False
        
        # 读取txt文件
        try:
            report_content = self.read_txt_file()
        except FileNotFoundError as e:
            print(f"错误: {e}")
            print("请确保database_summarizer/database_report.txt文件存在")
            return False
        
        # 创建完整提示词
        prompt = self.create_prompt(report_content)
        
        # 调用AI API
        md_content = self.call_ai_api(prompt)
        if not md_content:
            print("错误: 无法从AI获取响应")
            return False
        
        # 保存结果
        if self.save_md_file(md_content):
            print("\n转换完成！")
            print(f"生成的markdown文件: {self.output_path}")
            return True
        return False
    
    def preview_md(self, lines: int = 20):
        """预览生成的markdown文件的前几行"""
        if not self.output_path.exists():
            print("错误: markdown文件不存在")
            return
        
        with open(self.output_path, 'r', encoding='utf-8') as f:
            content = f.readlines()
        
        print("\n" + "=" * 50)
        print(f"Markdown文件预览 (前{lines}行):")
        print("=" * 50)
        for i, line in enumerate(content[:lines]):
            print(f"{i+1:3}: {line.rstrip()}")


def main():
    """主函数"""
    # 检查openai库是否可用
    if not OPENAI_AVAILABLE:
        print("错误: 请先安装openai库")
        print("运行: pip install openai")
        return
    
    # 创建转换器实例
    try:
        converter = TXTtoMDConverter(
            api_key=API_KEY,
            base_url=BASE_URL,
            model=MODEL
        )
    except Exception as e:
        print(f"初始化转换器失败: {e}")
        return
    
    # 执行转换
    if converter.convert():
        # 预览结果
        converter.preview_md()
        
        print("\n" + "=" * 50)
        print("下一步操作建议:")
        print("1. 使用浏览器打开生成的markdown文件查看效果")
        print("2. 可以使用Markdown预览工具或转换为PPT")
        print("3. 如需调整输出，可以修改系统提示词")
        print("=" * 50)
    else:
        print("\n转换失败，请检查以上错误信息")


if __name__ == "__main__":
    main()