#!/usr/bin/env python3
"""
爬取知乎用户的文章列表

用法: python3 fetch_zhihu_user_posts.py <user_id> [--limit N]
示例: python3 fetch_zhihu_user_posts.py xule.null --limit 10

输出到 stdout，日志输出到 stderr
"""
import asyncio
import sys
import argparse
import json
import os
from playwright.async_api import async_playwright


COOKIE_FILE = os.path.expanduser("~/.zhihu_cookies.json")


async def fetch_user_posts(user_id, limit=10, fetch_full_content=False):
    """爬取用户的前 N 篇文章"""
    url = f"https://www.zhihu.com/people/{user_id}/posts"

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
            print(f"📥 正在访问: {url}", file=sys.stderr)
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)

            print(f"⏳ 等待页面加载...", file=sys.stderr)
            await asyncio.sleep(3)

            # 获取用户信息
            user_name_element = await page.query_selector('span.ProfileHeader-name, div.ProfileHeader-name')
            user_name = await user_name_element.text_content() if user_name_element else user_id
            user_name = user_name.strip() if user_name else user_id
            print(f"👤 用户: {user_name}", file=sys.stderr)

            articles = []
            processed_ids = set()
            scroll_count = 0
            max_scrolls = 15
            no_new_articles_count = 0

            while len(articles) < limit and scroll_count < max_scrolls:
                # 滚动到底部，触发懒加载
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(3)

                # 查找所有文章卡片
                article_items = await page.query_selector_all('div.List-item')

                print(f"🔍 滚动 {scroll_count + 1} 次，找到 {len(article_items)} 个元素", file=sys.stderr)

                old_count = len(articles)

                for item in article_items:
                    if len(articles) >= limit:
                        break

                    try:
                        # 提取文章链接
                        article_link = await item.query_selector('a[href*="/p/"]')
                        if not article_link:
                            continue

                        href = await article_link.get_attribute('href')
                        if not href or '/p/' not in href:
                            continue

                        # 提取文章 ID
                        article_id = href.split('/p/')[-1].split('?')[0].split('#')[0]

                        # 检查是否已经处理过
                        if article_id in processed_ids:
                            continue

                        processed_ids.add(article_id)

                        # 提取文章标题
                        title_element = await item.query_selector('h2.ContentItem-title a, div.ContentItem-title a')
                        title = "无标题"
                        if title_element:
                            title_text = await title_element.text_content()
                            if title_text:
                                title = title_text.strip()

                        # 提取点赞数
                        vote_element = await item.query_selector('button[aria-label*="赞"], button.VoteButton')
                        votes = "0"
                        if vote_element:
                            vote_text = await vote_element.text_content()
                            if vote_text:
                                votes = vote_text.strip()

                        # 提取评论数
                        comment_element = await item.query_selector('button[aria-label*="条评论"], button.ContentItem-action')
                        comments = "0"
                        if comment_element:
                            comment_text = await comment_element.text_content()
                            if comment_text and '评论' in comment_text:
                                comments = comment_text.replace('条评论', '').strip()

                        article_url = f"https://zhuanlan.zhihu.com/p/{article_id}"

                        # 如果需要完整内容，点击"阅读全文"展开
                        full_content = None
                        if fetch_full_content:
                            try:
                                # 查找"阅读全文"按钮
                                read_more_btn = await item.query_selector('button.ContentItem-more, button[class*="expandButton"]')
                                if read_more_btn:
                                    # 滚动到按钮可见
                                    await read_more_btn.scroll_into_view_if_needed()
                                    await asyncio.sleep(0.5)
                                    # 点击展开
                                    await read_more_btn.click()
                                    await asyncio.sleep(1.5)  # 等待内容加载
                                    print(f"  📖 已展开文章内容", file=sys.stderr)

                                # 提取完整内容
                                content_element = await item.query_selector('div.RichText.ztext, div.RichContent-inner')
                                if content_element:
                                    full_content = await content_element.inner_text()
                                    if full_content:
                                        full_content = full_content.strip()
                                        print(f"  ✅ 获取完整内容 ({len(full_content)} 字符)", file=sys.stderr)
                            except Exception as e:
                                print(f"  ⚠️  展开内容失败: {e}", file=sys.stderr)

                        # 如果没有完整内容，提取摘要
                        if not full_content:
                            summary_element = await item.query_selector('div.RichText span, div.ContentItem-meta span')
                            summary = ""
                            if summary_element:
                                summary_text = await summary_element.text_content()
                                if summary_text:
                                    summary = summary_text.strip()
                            full_content = summary

                        articles.append({
                            'article_id': article_id,
                            'title': title,
                            'summary': full_content[:200] + '...' if len(full_content) > 200 else full_content,
                            'full_content': full_content,
                            'url': article_url,
                            'votes': votes,
                            'comments': comments
                        })

                        print(f"✅ 已获取 {len(articles)}/{limit} 篇文章 (ID: {article_id}, 标题: {title[:30]}...)", file=sys.stderr)

                    except Exception as e:
                        print(f"⚠️  解析文章时出错: {e}", file=sys.stderr)
                        continue

                # 检查是否有新文章
                if len(articles) == old_count:
                    no_new_articles_count += 1
                    print(f"⚠️  本次滚动没有新文章 ({no_new_articles_count}/3)", file=sys.stderr)
                    if no_new_articles_count >= 3:
                        print(f"🛑 连续 3 次滚动没有新文章，停止爬取", file=sys.stderr)
                        break
                else:
                    no_new_articles_count = 0

                scroll_count += 1

            print(f"🎉 成功获取 {len(articles)} 篇文章", file=sys.stderr)

            return {
                'user_id': user_id,
                'user_name': user_name,
                'user_url': url,
                'article_count': len(articles),
                'articles': articles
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
    md = f"# {data['user_name']} 的文章列表\n\n"
    md += f"**用户主页**: {data['user_url']}\n\n"
    md += f"**文章数量**: {data['article_count']}\n\n"
    md += "---\n\n"

    for i, article in enumerate(data['articles'], 1):
        md += f"## {i}. {article['title']}\n\n"
        md += f"**文章链接**: {article['url']}\n\n"
        md += f"**点赞数**: {article['votes']} | **评论数**: {article['comments']}\n\n"

        # 如果有完整内容，显示完整内容；否则显示摘要
        if 'full_content' in article and article['full_content']:
            md += f"{article['full_content']}\n\n"
        elif article['summary']:
            md += f"**摘要**: {article['summary']}\n\n"

        md += "---\n\n"

    return md


async def main():
    parser = argparse.ArgumentParser(description='爬取知乎用户的文章列表')
    parser.add_argument('user_id', help='知乎用户 ID（从用户主页 URL 获取）')
    parser.add_argument('--limit', type=int, default=10, help='爬取文章数量（默认 10）')
    parser.add_argument('--format', choices=['json', 'markdown'], default='markdown', help='输出格式')
    parser.add_argument('--full-content', action='store_true', help='爬取文章完整内容（会更慢）')

    args = parser.parse_args()

    result = await fetch_user_posts(args.user_id, args.limit, fetch_full_content=args.full_content)

    if result:
        if args.format == 'json':
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(format_markdown(result))
    else:
        print("❌ 获取内容失败", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
