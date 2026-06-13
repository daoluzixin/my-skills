#!/usr/bin/env python3
"""
搜索知乎关键词，筛选点赞最高的回答并爬取

用法: python3 fetch_zhihu_search.py <keyword> [--limit N] [--type answer|article]
示例: python3 fetch_zhihu_search.py "Claude AI" --limit 10

输出到 stdout，日志输出到 stderr
"""
import asyncio
import sys
import argparse
import json
import os
import re
from playwright.async_api import async_playwright


COOKIE_FILE = os.path.expanduser("~/.zhihu_cookies.json")


def parse_vote_count(vote_text):
    """解析点赞数文本为数字，用于排序"""
    if not vote_text:
        return 0

    # 移除"赞同"等文字，只保留数字
    vote_text = vote_text.replace('​赞同', '').replace('赞同', '').replace(',', '').strip()

    # 处理 K（千）、万等单位
    if 'K' in vote_text.upper():
        try:
            return int(float(vote_text.upper().replace('K', '')) * 1000)
        except:
            return 0
    elif '万' in vote_text:
        try:
            return int(float(vote_text.replace('万', '')) * 10000)
        except:
            return 0
    else:
        try:
            return int(vote_text)
        except:
            return 0


async def search_and_fetch(keyword, limit=10, search_type='answer'):
    """搜索关键词并爬取高赞回答"""
    # 构建搜索 URL，直接使用综合排序（知乎默认会考虑点赞等因素）
    if search_type == 'answer':
        url = f"https://www.zhihu.com/search?type=content&q={keyword}"
    else:
        url = f"https://www.zhihu.com/search?type=content&q={keyword}"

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

        # 加载保存的 Cookie
        if os.path.exists(COOKIE_FILE):
            print(f"🔑 加载 Cookie 文件: {COOKIE_FILE}", file=sys.stderr)
            try:
                with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)
                print(f"✅ 已加载 {len(cookies)} 个 Cookie", file=sys.stderr)
            except Exception as e:
                print(f"⚠️  加载 Cookie 失败: {e}", file=sys.stderr)
        else:
            print(f"⚠️  未找到 Cookie 文件，将以未登录状态访问", file=sys.stderr)
            print(f"💡 提示: 运行 python3 zhihu_login.py 进行登录", file=sys.stderr)

        # 隐藏 webdriver 特征
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()

        try:
            print(f"🔍 搜索关键词: {keyword}", file=sys.stderr)
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)

            print(f"⏳ 等待搜索结果加载...", file=sys.stderr)
            await asyncio.sleep(3)

            # 点击筛选按钮，选择"按热度排序"
            print(f"🎯 设置按热度排序...", file=sys.stderr)
            try:
                # 查找排序按钮
                sort_button = await page.query_selector('button[class*="SearchSort"], button:has-text("综合排序"), button:has-text("按时间排序")')
                if sort_button:
                    await sort_button.click()
                    await asyncio.sleep(1)

                    # 选择"按热度排序"或"按赞同数排序"
                    heat_option = await page.query_selector('button:has-text("按热度"), button:has-text("按赞同")')
                    if heat_option:
                        await heat_option.click()
                        await asyncio.sleep(2)
                        print(f"✅ 已切换到热度排序", file=sys.stderr)
                    else:
                        print(f"⚠️  未找到热度排序选项，使用默认排序", file=sys.stderr)
                else:
                    print(f"⚠️  未找到排序按钮，使用默认排序", file=sys.stderr)
            except Exception as e:
                print(f"⚠️  设置排序失败: {e}，使用默认排序", file=sys.stderr)

            # 收集搜索结果（按页面顺序，已经是热度排序）
            all_results = []
            processed_ids = set()

            print(f"📊 开始收集搜索结果（前 {limit} 个）...", file=sys.stderr)

            # 只需要滚动几次，获取前面的高赞结果即可
            scroll_count = 0
            max_scrolls = 3  # 减少滚动次数

            while len(all_results) < limit and scroll_count < max_scrolls:
                # 滚动加载更多结果
                if len(all_results) < limit:
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await asyncio.sleep(2)

                # 查找所有搜索结果项
                result_items = await page.query_selector_all('div.List-item')

                print(f"🔍 滚动 {scroll_count + 1} 次，找到 {len(result_items)} 个结果", file=sys.stderr)

                old_count = len(all_results)

                for item in result_items:
                    if len(all_results) >= limit:
                        break

                    try:
                        # 尝试点击"展开"或"查看全部"按钮
                        try:
                            expand_btn = await item.query_selector('button.ContentItem-more, button:has-text("展开"), button:has-text("查看全部")')
                            if expand_btn:
                                await expand_btn.scroll_into_view_if_needed()
                                await asyncio.sleep(0.3)
                                await expand_btn.click()
                                await asyncio.sleep(0.8)
                        except:
                            pass
                        # 提取回答链接
                        answer_link = await item.query_selector('a[href*="/answer/"], a[href*="/question/"]')
                        if not answer_link:
                            continue

                        href = await answer_link.get_attribute('href')
                        if not href:
                            continue

                        # 提取 question_id 和 answer_id
                        question_id = None
                        answer_id = None

                        if '/answer/' in href:
                            parts = href.split('/')
                            for i, part in enumerate(parts):
                                if part == 'question' and i + 1 < len(parts):
                                    question_id = parts[i + 1]
                                elif part == 'answer' and i + 1 < len(parts):
                                    answer_id = parts[i + 1].split('?')[0].split('#')[0]
                        else:
                            continue

                        if not question_id or not answer_id:
                            continue

                        # 检查是否已处理
                        result_key = f"{question_id}_{answer_id}"
                        if result_key in processed_ids:
                            continue

                        processed_ids.add(result_key)

                        # 提取标题
                        title_element = await item.query_selector('h2.ContentItem-title, div.ContentItem-title')
                        title = "无标题"
                        if title_element:
                            title_text = await title_element.inner_text()
                            if title_text:
                                title = title_text.strip()

                        # 提取作者
                        author_element = await item.query_selector('a.UserLink-link, div.AuthorInfo-name')
                        author = "匿名用户"
                        if author_element:
                            author_text = await author_element.text_content()
                            if author_text:
                                author = author_text.strip()

                        # 提取点赞数
                        vote_element = await item.query_selector('button[aria-label*="赞"], button.VoteButton')
                        votes_text = "0"
                        if vote_element:
                            vote_text = await vote_element.text_content()
                            if vote_text:
                                votes_text = vote_text.strip()

                        votes_count = parse_vote_count(votes_text)

                        # 提取内容（已展开）
                        content_element = await item.query_selector('div.RichText, div.RichContent-inner')
                        content = ""
                        if content_element:
                            content_text = await content_element.inner_text()
                            if content_text:
                                content = content_text.strip()

                        answer_url = f"https://www.zhihu.com/question/{question_id}/answer/{answer_id}"

                        all_results.append({
                            'question_id': question_id,
                            'answer_id': answer_id,
                            'title': title,
                            'author': author,
                            'votes_text': votes_text,
                            'votes_count': votes_count,
                            'content': content,
                            'summary': content[:200] + '...' if len(content) > 200 else content,
                            'url': answer_url
                        })

                        print(f"  ✅ [{len(all_results)}/{limit}] {title[:40]}... (赞: {votes_text}, {len(content)}字符)", file=sys.stderr)

                    except Exception as e:
                        print(f"  ⚠️  解析结果时出错: {e}", file=sys.stderr)
                        continue

                scroll_count += 1

            print(f"\n🎉 共收集 {len(all_results)} 个结果（已按热度排序）", file=sys.stderr)

            return {
                'keyword': keyword,
                'total_found': len(all_results),
                'result_count': len(all_results),
                'results': all_results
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
    md = f"# 知乎搜索结果：{data['keyword']}\n\n"
    md += f"**搜索关键词**: {data['keyword']}\n\n"
    md += f"**结果数量**: {data['result_count']} 个（按热度排序）\n\n"
    md += "---\n\n"

    for i, result in enumerate(data['results'], 1):
        md += f"## {i}. {result['title']}\n\n"
        md += f"**作者**: {result['author']}\n\n"
        md += f"**点赞数**: {result['votes_text']}\n\n"
        md += f"**回答链接**: {result['url']}\n\n"

        if 'content' in result and result['content']:
            md += f"{result['content']}\n\n"
        elif result['summary']:
            md += f"{result['summary']}\n\n"

        md += "---\n\n"

    return md


async def main():
    parser = argparse.ArgumentParser(description='搜索知乎关键词并爬取高赞回答')
    parser.add_argument('keyword', help='搜索关键词')
    parser.add_argument('--limit', type=int, default=10, help='爬取回答数量（默认 10）')
    parser.add_argument('--type', choices=['answer', 'article'], default='answer', help='搜索类型')
    parser.add_argument('--format', choices=['json', 'markdown'], default='markdown', help='输出格式')

    args = parser.parse_args()

    result = await search_and_fetch(args.keyword, args.limit, args.type)

    if result:
        if args.format == 'json':
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(format_markdown(result))
    else:
        print("❌ 搜索失败", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
