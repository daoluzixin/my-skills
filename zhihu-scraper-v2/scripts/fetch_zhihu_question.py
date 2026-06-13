#!/usr/bin/env python3
"""
爬取知乎问题下的前 N 个回答

用法: python3 fetch_zhihu_question.py <question_id> [--limit N]
示例: python3 fetch_zhihu_question.py 2016993095078684011 --limit 20

输出到 stdout，日志输出到 stderr
"""
import asyncio
import sys
import argparse
import json
import os
from playwright.async_api import async_playwright


COOKIE_FILE = os.path.expanduser("~/.zhihu_cookies.json")


async def fetch_question_answers(question_id, limit=20):
    """爬取问题下的前 N 个回答"""
    url = f"https://www.zhihu.com/question/{question_id}"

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

            # 获取问题标题
            title_element = await page.query_selector('h1.QuestionHeader-title')
            question_title = await title_element.text_content() if title_element else "未知标题"
            print(f"📌 问题: {question_title}", file=sys.stderr)

            answers = []
            processed_ids = set()
            scroll_count = 0
            max_scrolls = 20  # 增加滚动次数
            no_new_answers_count = 0  # 连续没有新回答的次数

            while len(answers) < limit and scroll_count < max_scrolls:
                # 滚动到底部，触发懒加载
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(3)  # 增加等待时间

                # 查找所有回答卡片
                answer_items = await page.query_selector_all('div.List-item')

                print(f"🔍 滚动 {scroll_count + 1} 次，找到 {len(answer_items)} 个元素", file=sys.stderr)

                old_count = len(answers)

                for item in answer_items:
                    if len(answers) >= limit:
                        break

                    try:
                        # 提取回答 ID（多种方式尝试）
                        answer_link = await item.query_selector('a[href*="/answer/"]')
                        if not answer_link:
                            continue

                        href = await answer_link.get_attribute('href')
                        if not href or '/answer/' not in href:
                            continue

                        answer_id = href.split('/answer/')[-1].split('?')[0].split('#')[0]

                        # 检查是否已经处理过
                        if answer_id in processed_ids:
                            continue

                        processed_ids.add(answer_id)

                        # 提取作者信息
                        author_element = await item.query_selector('a.AuthorInfo-name, div.AuthorInfo-name, meta[itemprop="name"]')
                        author = "匿名用户"
                        if author_element:
                            author_text = await author_element.text_content()
                            if author_text:
                                author = author_text.strip()
                            else:
                                # 尝试从 meta 标签获取
                                author_attr = await author_element.get_attribute('content')
                                if author_attr:
                                    author = author_attr.strip()

                        # 提取回答内容（先尝试展开"阅读全文"）
                        read_more_btn = await item.query_selector('button.ContentItem-more')
                        if read_more_btn:
                            try:
                                await read_more_btn.click()
                                await asyncio.sleep(0.5)
                            except:
                                pass

                        content_element = await item.query_selector('div.RichContent-inner span.RichText, div.RichContent-inner')
                        if not content_element:
                            continue

                        content = await content_element.inner_text()
                        if not content or len(content.strip()) < 20:
                            continue

                        content = content.strip()

                        # 提取点赞数
                        vote_element = await item.query_selector('button[aria-label*="赞同"], button.VoteButton--up')
                        votes = "0"
                        if vote_element:
                            vote_text = await vote_element.text_content()
                            if vote_text:
                                votes = vote_text.strip()

                        answers.append({
                            'answer_id': answer_id,
                            'author': author,
                            'votes': votes,
                            'content': content[:500] + ('...' if len(content) > 500 else ''),
                            'full_content': content
                        })

                        print(f"✅ 已获取 {len(answers)}/{limit} 个回答 (ID: {answer_id}, 作者: {author}, 赞: {votes})", file=sys.stderr)

                    except Exception as e:
                        print(f"⚠️  解析回答时出错: {e}", file=sys.stderr)
                        continue

                # 检查是否有新回答
                if len(answers) == old_count:
                    no_new_answers_count += 1
                    print(f"⚠️  本次滚动没有新回答 ({no_new_answers_count}/3)", file=sys.stderr)
                    if no_new_answers_count >= 3:
                        print(f"🛑 连续 3 次滚动没有新回答，停止爬取", file=sys.stderr)
                        break
                else:
                    no_new_answers_count = 0

                scroll_count += 1

            print(f"🎉 成功获取 {len(answers)} 个回答", file=sys.stderr)

            return {
                'question_id': question_id,
                'question_title': question_title,
                'question_url': url,
                'answer_count': len(answers),
                'answers': answers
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
    md = f"# {data['question_title']}\n\n"
    md += f"**问题链接**: {data['question_url']}\n\n"
    md += f"**回答数量**: {data['answer_count']}\n\n"
    md += "---\n\n"

    for i, answer in enumerate(data['answers'], 1):
        md += f"## 回答 {i}: {answer['author']}\n\n"
        md += f"**点赞数**: {answer['votes']}\n\n"
        md += f"**回答 ID**: {answer['answer_id']}\n\n"
        md += f"{answer['full_content']}\n\n"
        md += "---\n\n"

    return md


async def main():
    parser = argparse.ArgumentParser(description='爬取知乎问题下的回答')
    parser.add_argument('question_id', help='知乎问题 ID')
    parser.add_argument('--limit', type=int, default=20, help='爬取回答数量（默认 20）')
    parser.add_argument('--format', choices=['json', 'markdown'], default='markdown', help='输出格式')

    args = parser.parse_args()

    result = await fetch_question_answers(args.question_id, args.limit)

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
