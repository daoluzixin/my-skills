#!/usr/bin/env python3
"""
知乎登录工具 - 打开浏览器让用户扫码登录，然后保存 Cookie

用法: python3 zhihu_login.py
"""
import asyncio
import json
import os
from playwright.async_api import async_playwright


COOKIE_FILE = os.path.expanduser("~/.zhihu_cookies.json")


async def login_and_save_cookies():
    """打开浏览器，等待用户登录，然后保存 Cookie"""

    async with async_playwright() as p:
        print("🚀 启动浏览器...", flush=True)

        browser = await p.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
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
            print("📱 正在打开知乎登录页面...", flush=True)
            await page.goto("https://www.zhihu.com/signin", wait_until='domcontentloaded')

            print("\n" + "="*60)
            print("请在浏览器中完成登录操作（扫码或密码登录）")
            print("脚本将自动检测登录状态...")
            print("="*60 + "\n", flush=True)

            # 等待用户手动登录 - 检测 URL 变化或登录元素
            print("⏳ 等待登录完成（最多等待 120 秒）...", flush=True)

            # 方式1: 等待 URL 跳转到首页
            try:
                await page.wait_for_url("https://www.zhihu.com/**", timeout=120000)
                print("✅ 检测到页面跳转", flush=True)
            except:
                # 方式2: 等待登录后的元素出现
                try:
                    await page.wait_for_selector('button[aria-label*="消息"]', timeout=10000)
                    print("✅ 检测到登录元素", flush=True)
                except:
                    print("⚠️  未检测到明确的登录标识，尝试继续...", flush=True)

            await asyncio.sleep(2)

            # 检查是否登录成功
            print("🔍 检查登录状态...", flush=True)

            # 尝试访问个人主页，验证登录
            await page.goto("https://www.zhihu.com/", wait_until='domcontentloaded')
            await asyncio.sleep(2)

            # 检查是否有登录标识
            cookies = await context.cookies()

            # 查找关键 Cookie（知乎的登录 Cookie）
            has_login_cookie = any(
                cookie['name'] in ['z_c0', 'd_c0', '__zse_ck']
                for cookie in cookies
            )

            if not has_login_cookie:
                print("❌ 未检测到登录 Cookie，请确保已完成登录")
                return False

            # 保存 Cookie
            print(f"💾 保存 Cookie 到 {COOKIE_FILE}...", flush=True)

            with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)

            print(f"✅ 登录成功！Cookie 已保存")
            print(f"📝 共保存 {len(cookies)} 个 Cookie")

            # 显示关键 Cookie
            key_cookies = [c for c in cookies if c['name'] in ['z_c0', 'd_c0', '__zse_ck']]
            if key_cookies:
                print(f"\n🔑 关键 Cookie:")
                for cookie in key_cookies:
                    value_preview = cookie['value'][:20] + '...' if len(cookie['value']) > 20 else cookie['value']
                    print(f"  - {cookie['name']}: {value_preview}")

            return True

        except Exception as e:
            print(f"❌ 错误: {e}")
            import traceback
            traceback.print_exc()
            return False

        finally:
            print("\n⏳ 5 秒后关闭浏览器...")
            await asyncio.sleep(5)
            await browser.close()


async def main():
    success = await login_and_save_cookies()

    if success:
        print("\n" + "="*60)
        print("✅ 登录完成！现在可以使用 fetch_zhihu_question.py 爬取内容了")
        print("="*60)
    else:
        print("\n❌ 登录失败，请重试")
        exit(1)


if __name__ == "__main__":
    asyncio.run(main())
