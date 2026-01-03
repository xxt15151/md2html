import re
import sys
import markdown
from bs4 import BeautifulSoup
import os

def parse_markdown_to_slides(md_content):
    """
    将Markdown内容解析为幻灯片页面
    以# 一级标题为分页符
    """
    slides = []
    current_slide = []
    lines = md_content.split('\n')
    
    for line in lines:
        # 检测一级标题（新幻灯片开始）
        if line.startswith('# ') and len(line.strip()) > 2:
            if current_slide:  # 保存前一页
                slides.append('\n'.join(current_slide))
                current_slide = []
            # 移除开头的#，但作为标题保留
            title = line[2:].strip()
            current_slide.append(f"# {title}")
        else:
            if line.strip() or current_slide:  # 避免开头的空行
                current_slide.append(line)
    
    if current_slide:  # 添加最后一页
        slides.append('\n'.join(current_slide))
    
    return slides

def convert_markdown_to_html(md_text):
    """
    将Markdown文本转换为HTML
    使用markdown扩展支持表格等语法
    """
    extensions = [
        'markdown.extensions.extra',  # 包含表格、代码块等
        'markdown.extensions.tables',  # 表格支持
        'markdown.extensions.fenced_code',  # 代码块
        'markdown.extensions.nl2br',  # 换行转<br>
    ]
    
    html = markdown.markdown(md_text, extensions=extensions)
    
    # 美化表格样式
    soup = BeautifulSoup(html, 'html.parser')
    
    # 为表格添加CSS类
    for table in soup.find_all('table'):
        table['class'] = table.get('class', []) + ['ppt-table']
    
    return str(soup)

def generate_ppt_html(slides_html):
    """
    生成完整的PPT HTML文件
    """
    html_template = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Markdown PPT Presentation</title>
    <style>
        /* 重置样式 */
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        /* 全屏容器 */
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #2d3748 0%, #4a5568 100%);
            color: #333;
            height: 100vh;
            overflow: hidden;
            cursor: default;
        }}

        /* PPT容器 */
        .ppt-container {{
            width: 100vw;
            height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            perspective: 1000px;
        }}

        /* 幻灯片包裹器 */
        .slides-wrapper {{
            width: 90vw;
            height: 90vh;
            position: relative;
            transform-style: preserve-3d;
            transition: transform 0.5s cubic-bezier(0.4, 0, 0.2, 1);
        }}

        /* 单张幻灯片 */
        .slide {{
            position: absolute;
            width: 100%;
            height: 100%;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            padding: 60px;
            overflow-y: auto;
            opacity: 0;
            transform: translateX(100%) scale(0.8);
            transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
        }}

        /* 当前活动幻灯片 */
        .slide.active {{
            opacity: 1;
            transform: translateX(0) scale(1);
            z-index: 10;
        }}

        /* 前一张幻灯片 */
        .slide.prev {{
            opacity: 0.3;
            transform: translateX(-100%) scale(0.8);
            z-index: 5;
        }}

        /* 幻灯片内容区域 */
        .slide-content {{
            height: 100%;
            display: flex;
            flex-direction: column;
        }}

        /* 标题样式 */
        .slide h1, .slide h2, .slide h3, .slide h4 {{
            color: #2d3748;
            margin-bottom: 30px;
            font-weight: 600;
        }}

        .slide h1 {{
            font-size: 3.5rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            border-bottom: 3px solid #667eea;
            padding-bottom: 20px;
        }}

        .slide h2 {{
            font-size: 2.5rem;
            color: #4a5568;
        }}

        .slide h3 {{
            font-size: 2rem;
            color: #718096;
        }}

        /* 段落和列表样式 */
        .slide p {{
            font-size: 1.4rem;
            line-height: 1.6;
            margin-bottom: 20px;
            color: #4a5568;
        }}

        .slide ul, .slide ol {{
            font-size: 1.4rem;
            line-height: 1.6;
            margin-left: 30px;
            margin-bottom: 20px;
            color: #4a5568;
        }}

        .slide li {{
            margin-bottom: 10px;
        }}

        /* 代码块样式 */
        .slide pre {{
            background: #2d3748;
            color: #e2e8f0;
            padding: 20px;
            border-radius: 10px;
            overflow-x: auto;
            margin: 20px 0;
            font-family: 'Courier New', monospace;
            font-size: 1.1rem;
        }}

        .slide code {{
            background: #edf2f7;
            color: #c53030;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: 'Courier New', monospace;
        }}

        /* 表格样式 */
        .ppt-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            font-size: 1.2rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            border-radius: 10px;
            overflow: hidden;
        }}

        .ppt-table th {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            font-weight: 600;
            padding: 15px;
            text-align: left;
        }}

        .ppt-table td {{
            padding: 15px;
            border-bottom: 1px solid #e2e8f0;
        }}

        .ppt-table tr:nth-child(even) {{
            background-color: #f7fafc;
        }}

        .ppt-table tr:hover {{
            background-color: #edf2f7;
        }}

        /* 引用块样式 */
        .slide blockquote {{
            border-left: 4px solid #667eea;
            padding-left: 20px;
            margin: 20px 0;
            font-style: italic;
            color: #4a5568;
            font-size: 1.3rem;
        }}

        /* 页码指示器 */
        .page-indicator {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: rgba(255, 255, 255, 0.9);
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 1rem;
            color: #4a5568;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            z-index: 100;
        }}

        /* 导航提示 */
        .nav-hint {{
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(255, 255, 255, 0.9);
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 1rem;
            color: #4a5568;
            display: flex;
            gap: 10px;
            z-index: 100;
        }}

        .nav-hint .key {{
            background: #667eea;
            color: white;
            padding: 2px 8px;
            border-radius: 4px;
        }}

        /* 进度条 */
        .progress-bar {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 4px;
            background: rgba(255, 255, 255, 0.3);
            z-index: 100;
        }}

        .progress {{
            height: 100%;
            background: linear-gradient(90deg, #667eea, #764ba2);
            width: 0%;
            transition: width 0.3s ease;
        }}

        /* 点击区域指示 */
        .click-hint {{
            position: fixed;
            top: 0;
            height: 100vh;
            width: 50vw;
            z-index: 50;
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 4rem;
            color: rgba(255, 255, 255, 0.1);
            user-select: none;
        }}

        .click-hint.left {{
            left: 0;
        }}

        .click-hint.right {{
            right: 0;
        }}

        .click-hint:hover {{
            opacity: 1;
        }}

        /* 响应式设计 */
        @media (max-width: 768px) {{
            .slide {{
                padding: 30px;
            }}

            .slide h1 {{
                font-size: 2.5rem;
            }}

            .slide h2 {{
                font-size: 2rem;
            }}

            .slide p, .slide ul, .slide ol {{
                font-size: 1.2rem;
            }}

            .nav-hint {{
                display: none;
            }}
        }}

        /* 动画效果 */
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        .slide-content > * {{
            animation: fadeIn 0.5s ease-out;
        }}

        .slide-content > *:nth-child(2) {{ animation-delay: 0.1s; }}
        .slide-content > *:nth-child(3) {{ animation-delay: 0.2s; }}
        .slide-content > *:nth-child(4) {{ animation-delay: 0.3s; }}
        .slide-content > *:nth-child(5) {{ animation-delay: 0.4s; }}
    </style>
</head>
<body>
    <div class="progress-bar">
        <div class="progress" id="progress"></div>
    </div>

    <div class="click-hint left">‹</div>
    <div class="click-hint right">›</div>

    <div class="ppt-container">
        <div class="slides-wrapper" id="slidesWrapper">
            {slides_html}
        </div>
    </div>

    <div class="page-indicator" id="pageIndicator">
        <span id="currentPage">1</span> / <span id="totalPages">{len(slides_html)}</span>
    </div>

    <div class="nav-hint">
        <span><span class="key">←</span> 上一页</span>
        <span><span class="key">→</span> 下一页</span>
        <span><span class="key">F</span> 全屏</span>
        <span><span class="key">ESC</span> 退出</span>
    </div>

    <script>
        class PPTPresenter {{
            constructor() {{
                this.currentSlide = 0;
                this.slides = document.querySelectorAll('.slide');
                this.totalSlides = this.slides.length;
                this.slidesWrapper = document.getElementById('slidesWrapper');
                this.progressBar = document.getElementById('progress');
                this.currentPageElement = document.getElementById('currentPage');
                this.totalPagesElement = document.getElementById('totalPages');
                
                this.init();
            }}

            init() {{
                // 初始化第一张幻灯片
                this.updateSlide();
                
                // 事件监听
                document.addEventListener('click', (e) => this.handleClick(e));
                document.addEventListener('keydown', (e) => this.handleKeydown(e));
                document.addEventListener('fullscreenchange', () => this.handleFullscreenChange());
                
                // 更新总页数
                this.totalPagesElement.textContent = this.totalSlides;
                
                // 初始更新进度条
                this.updateProgress();
            }}

            handleClick(e) {{
                const clickX = e.clientX;
                const windowWidth = window.innerWidth;
                
                if (clickX < windowWidth / 2) {{
                    this.prevSlide();
                }} else {{
                    this.nextSlide();
                }}
            }}

            handleKeydown(e) {{
                switch(e.key) {{
                    case 'ArrowLeft':
                    case 'PageUp':
                        this.prevSlide();
                        break;
                    case 'ArrowRight':
                    case 'PageDown':
                    case ' ':
                        this.nextSlide();
                        break;
                    case 'Home':
                        this.goToSlide(0);
                        break;
                    case 'End':
                        this.goToSlide(this.totalSlides - 1);
                        break;
                    case 'f':
                    case 'F':
                        this.toggleFullscreen();
                        break;
                    case 'Escape':
                        if (document.fullscreenElement) {{
                            document.exitFullscreen();
                        }}
                        break;
                }}
            }}

            nextSlide() {{
                if (this.currentSlide < this.totalSlides - 1) {{
                    this.currentSlide++;
                    this.updateSlide();
                }}
            }}

            prevSlide() {{
                if (this.currentSlide > 0) {{
                    this.currentSlide--;
                    this.updateSlide();
                }}
            }}

            goToSlide(index) {{
                if (index >= 0 && index < this.totalSlides) {{
                    this.currentSlide = index;
                    this.updateSlide();
                }}
            }}

            updateSlide() {{
                // 更新所有幻灯片的状态
                this.slides.forEach((slide, index) => {{
                    slide.classList.remove('active', 'prev');
                    
                    if (index === this.currentSlide) {{
                        slide.classList.add('active');
                    }} else if (index === this.currentSlide - 1) {{
                        slide.classList.add('prev');
                    }}
                }});
                
                // 更新页码指示器
                this.currentPageElement.textContent = this.currentSlide + 1;
                
                // 更新进度条
                this.updateProgress();
                
                // 滚动到顶部
                const activeSlide = this.slides[this.currentSlide];
                if (activeSlide) {{
                    activeSlide.scrollTop = 0;
                }}
            }}

            updateProgress() {{
                const progress = ((this.currentSlide + 1) / this.totalSlides) * 100;
                this.progressBar.style.width = `${{progress}}%`;
            }}

            toggleFullscreen() {{
                if (!document.fullscreenElement) {{
                    document.documentElement.requestFullscreen().catch(err => {{
                        console.log(`全屏请求失败: ${{err}}`);
                    }});
                }} else {{
                    document.exitFullscreen();
                }}
            }}

            handleFullscreenChange() {{
                // 全屏变化时的处理
                console.log('全屏状态变化');
            }}
        }}

        // 初始化PPT
        document.addEventListener('DOMContentLoaded', () => {{
            window.presenter = new PPTPresenter();
            
            // 添加触摸滑动支持
            let touchStartX = 0;
            let touchStartY = 0;
            
            document.addEventListener('touchstart', (e) => {{
                touchStartX = e.changedTouches[0].screenX;
                touchStartY = e.changedTouches[0].screenY;
            }});
            
            document.addEventListener('touchend', (e) => {{
                const touchEndX = e.changedTouches[0].screenX;
                const touchEndY = e.changedTouches[0].screenY;
                const deltaX = touchEndX - touchStartX;
                const deltaY = touchEndY - touchStartY;
                
                // 水平滑动距离大于垂直滑动距离，且大于阈值
                if (Math.abs(deltaX) > Math.abs(deltaY) && Math.abs(deltaX) > 50) {{
                    if (deltaX > 0) {{
                        window.presenter.prevSlide();
                    }} else {{
                        window.presenter.nextSlide();
                    }}
                }}
            }});
        }});
    </script>
</body>
</html>'''
    
    return html_template

def main():
    """主函数"""
    if len(sys.argv) != 2:
        print("使用方法: python md_to_ppt.py input.md")
        print("将会生成 input.html 文件")
        sys.exit(1)
    
    input_file = sys.argv[1]
    
    if not input_file.endswith('.md'):
        print("错误: 请输入一个 .md 文件")
        sys.exit(1)
    
    # 读取Markdown文件
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            md_content = f.read()
    except FileNotFoundError:
        print(f"错误: 找不到文件 {input_file}")
        sys.exit(1)
    
    # 解析为幻灯片
    slides = parse_markdown_to_slides(md_content)
    
    if not slides:
        print("错误: 没有找到幻灯片内容")
        print("提示: 请确保使用 # 标题 作为幻灯片分页符")
        sys.exit(1)
    
    print(f"找到 {len(slides)} 张幻灯片")
    
    # 将每张幻灯片转换为HTML
    slides_html_list = []
    for i, slide_md in enumerate(slides, 1):
        slide_html = convert_markdown_to_html(slide_md)
        slides_html_list.append(f'''
            <div class="slide" id="slide-{i}">
                <div class="slide-content">
                    {slide_html}
                </div>
            </div>
        ''')
    
    # 生成完整的HTML
    all_slides_html = '\n'.join(slides_html_list)
    full_html = generate_ppt_html(all_slides_html)
    
    # 输出HTML文件
    output_file = input_file.replace('.md', '.html')
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(full_html)
    
    print(f"✅ 转换完成！")
    print(f"📁 输出文件: {output_file}")
    print(f"📊 幻灯片数: {len(slides)}")
    print(f"🎯 使用说明:")
    print(f"   - 双击 {output_file} 在浏览器中打开")
    print(f"   - 点击左侧区域：上一页")
    print(f"   - 点击右侧区域：下一页")
    print(f"   - 键盘方向键：切换幻灯片")
    print(f"   - 按 F 键：切换全屏")
    print(f"   - 按 ESC 键：退出全屏")

if __name__ == "__main__":
    main()