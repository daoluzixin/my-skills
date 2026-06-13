#!/usr/bin/env python3
"""
抓取知乎首页「大家都在搜」热搜词

用法: python3 fetch_zhihu_trending_searches.py [--limit N] [--format json|markdown]
示例: python3 fetch_zhihu_trending_searches.py --limit 20

输出到 stdout，日志输出到 stderr
"""
import asyncio
import sys
import argparse
import json
import os
from playwright.async_api import async_playwright


COOKIE_FILE = os.path.expanduser("~/.zhihu_cookies.json")


async def fetch_trending_searches(limit=20):
    """抓取知乎首页热搜词"""
    async with async_playwright() as p:
        print(f"🚀 启动浏览器...", file=sys.stderr)

        browser = await p.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080}
        )

        # 加载保存的 Cookie（可选）
        if os.path.exists(COOKIE_FILE):
            print(f"🔑 加载 Cookie 文件: {COOKIE_FILE}", file=sys.stderr)
            try:
                with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)
                print(f"✅ 已加载 {len(cookies)} 个 Cookie", file=sys.stderr)
            except Exception as e:
                print(f"⚠️  加载 Cookie 失败: {e}", file=sys.stderr)

        # 隐藏 webdriver 特征
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()

        try:
            print(f"🔍 访问知乎首页...", file=sys.stderr)
            await page.goto('https://www.zhihu.com', wait_until='domcontentloaded', timeout=30000)

            print(f"⏳ 等待页面加载...", file=sys.stderr)
            await asyncio.sleep(3)

            # 查找「大家都在搜」区域的所有搜索链接
            print(f"📊 抓取热搜词...", file=sys.stderr)

            # 尝试多种选择器
            searches = []

            # 方法1: 查找包含 /search 的链接
            search_links = await page.query_selector_all('a[href*="/search"]')

            results = []
            processed = set()

            for link in search_links:
                if len(results) >= limit:
                    break

                try:
                    text = await link.inner_text()
                    href = await link.get_attribute('href')

                    if not text or not text.strip():
                        continue

                    keyword = text.strip()

                    # 过滤掉非热搜词（太长或包含特殊字符）
                    if len(keyword) > 50 or keyword in processed:
                        continue

                    # 提取热度数值（如果有）
                    heat = ""
                    parent = await link.evaluate_handle('node => node.parentElement')
                    if parent:
                        parent_text = await parent.inner_text()
                        # 查找热度数字（格式：XXX 万）
                        import re
                        heat_match = re.search(r'(\d+)\s*万', parent_text)
                        if heat_match:
                            heat = f"{heat_match.group(1)} 万"

                    processed.add(keyword)

                    # 从 href 中提取搜索关键词（更准确）
                    if '/search?q=' in href:
                        from urllib.parse import unquote
                        q = href.split('q=')[1].split('&')[0]
                        keyword = unquote(q)

                    results.append({
                        'keyword': keyword,
                        'heat': heat,
                        'url': f"https://www.zhihu.com{href}" if href.startswith('/') else href
                    })

                    print(f"  ✅ [{len(results)}/{limit}] {keyword} ({heat})", file=sys.stderr)

                except Exception as e:
                    print(f"  ⚠️  解析链接时出错: {e}", file=sys.stderr)
                    continue

            print(f"\n🎉 共抓取 {len(results)} 个热搜词", file=sys.stderr)

            return {
                'total': len(results),
                'searches': results
            }

        except Exception as e:
            print(f"❌ 错误: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            return None

        finally:
            await context.close()
            await browser.close()


def format_markdown(data):
    """格式化为 Markdown"""
    md = "# 知乎热搜词（大家都在搜）\n\n"
    md += f"**抓取时间**: {data.get('timestamp', 'N/A')}\n\n"
    md += f"**热搜数量**: {data['total']}\n\n"
    md += "---\n\n"

    for i, item in enumerate(data['searches'], 1):
        heat_str = f" ({item['heat']})" if item['heat'] else ""
        md += f"{i}. **{item['keyword']}**{heat_str}\n"
        md += f"   - 搜索链接: {item['url']}\n\n"

    return md


async def main():
    parser = argparse.ArgumentParser(description='抓取知乎首页热搜词')
    parser.add_argument('--limit', type=int, default=20, help='抓取数量（默认 20）')
    parser.add_argument('--format', choices=['json', 'markdown'], default='markdown', help='输出格式')

    args = parser.parse_args()

    result = await fetch_trending_searches(args.limit)

    if result:
        # 添加时间戳
        from datetime import datetime
        result['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        if args.format == 'json':
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(format_markdown(result))
    else:
        print("❌ 抓取失败", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
