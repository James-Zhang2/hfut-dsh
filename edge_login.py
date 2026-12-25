import sys


def edge_login(browser, base, origin="https://webvpn.hfut.edu.cn"):
    from urllib.parse import urlsplit

    endpoint = origin + base + "/v1/chat/completions"
    context = browser.new_context()
    page = context.new_page()
    page.goto(endpoint, wait_until="domcontentloaded", timeout=60000)
    # Probe only the fixed destination. Do not follow a login redirect.
    for _ in range(300):
        if page.is_closed():
            break
        check = context.request.get(endpoint, max_redirects=0, timeout=15000)
        try:
            if check.status == 405 and "MethodNotAllowed" in check.text():
                value = "; ".join(
                    item["name"] + "=" + item["value"]
                    for item in context.cookies([endpoint])
                    if item["domain"].lstrip(".") == urlsplit(origin).hostname
                )
                if value:
                    return value
        finally:
            check.dispose()
        page.wait_for_timeout(3000)
    sys.exit("WebVPN 登录未完成")
