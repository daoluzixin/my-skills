#!/usr/bin/env python3
"""
测试：不连接本地浏览器，直接用 Playwright 启动浏览器爬取知乎
"""
import asyncio
import sys
from playwright.async_api import async_playwright


async def fetch_zhihu_answer_direct(question_id, answer_id):
    url = f"https://www.zhihu.com/question/{question_id}/answer/{answer_id}"

    async with async_playwright() as p:
        print(f"🚀 直接启动浏览器（不连接本地 Chrome）...", file=sys.stderr)

        # 方案1: 使用 chromium（非 headless）
        browser = await p.chromium.launch(
            headless=False,  # 非无头模式
            args=['--disable-blink-features=AutomationControlled']  # 隐藏自动化特征
        )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080}
        )

        # 隐藏 webdriver 特征
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()

        try:
            print(f"📥 正在访问: {url}", file=sys.stderr)
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)

            print(f"⏳ 等待内容加载...", file=sys.stderr)
            await asyncio.sleep(3)

            print(f"📜 滚动页面加载更多内容...", file=sys.stderr)
            await page.evaluate("() => { window.scrollBy(0, document.body.scrollHeight); }")
            await asyncio.sleep(2)

            print(f"📖 提取内容...", file=sys.stderr)

            selectors = [
                'div.RichContent-inner',
                'div[class*="RichContent"]',
                'article',
                'div.ContentItem-content'
            ]

            full_text = ""
            for selector in selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        text = await element.text_content()
                        if text and len(text.strip()) > 500:
                            full_text = text
                            print(f"✅ 使用选择器: {selector} (获取 {len(text)} 字符)", file=sys.stderr)
                            break
                except Exception:
                    pass

            if full_text:
                print(f"✅ 成功提取内容 ({len(full_text)} 字符)", file=sys.stderr)
                return full_text
            else:
                print(f"❌ 无法提取内容", file=sys.stderr)
                return None

        except Exception as e:
            print(f"❌ 错误: {e}", file=sys.stderr)
            return None

        finally:
            await context.close()
            await browser.close()


async def main():
    question_id = "2013721223121635074"
    answer_id = "2017173184848352884"

    content = await fetch_zhihu_answer_direct(question_id, answer_id)

    if content:
        print(content)
    else:
        print("❌ 获取内容失败", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
