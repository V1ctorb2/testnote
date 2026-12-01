import urllib.request
import urllib.parse
import json
import random
import re
import sys
import time
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def fetch_zhihu():
    url = "https://api.zhihu.com/topstory/hot-list?limit=50"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        items = data.get("data", [])
        res = []
        for i, item in enumerate(items[:30], 1):
            target = item.get("target", {})
            title = target.get("title", "")
            qid = target.get("id", "")
            qtype = target.get("type", "question")
            if qtype == "question" and qid:
                link = f"https://www.zhihu.com/question/{qid}"
            else:
                link = target.get("url", "").replace(
                    "api.zhihu.com/questions/", "www.zhihu.com/question/"
                )
            detail_text = item.get("detail_text", "")
            hot_short = detail_text.replace(" 热度", "").replace(" ", "")
            res.append({"rank": i, "title": title, "hot": hot_short, "url": link})
        return res


def get_weibo_visitor_cookie():
    url = "https://passport.weibo.com/visitor/genvisitor2"
    data = urllib.parse.urlencode(
        {
            "cb": "visitor_gray_callback",
            "ver": "20250916",
            "request_id": "1234567890",
            "tid": "",
            "from": "weibo",
            "webdriver": "false",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": HEADERS["User-Agent"],
            "Referer": "https://passport.weibo.com/",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        text = resp.read().decode("utf-8", errors="ignore")
        m = re.search(r'"sub"\s*:\s*"([^"]+)"', text)
        m2 = re.search(r'"subp"\s*:\s*"([^"]+)"', text)
        return (m.group(1) if m else ""), (m2.group(1) if m2 else "")


def fetch_weibo():
    sub, subp = get_weibo_visitor_cookie()
    url = "https://weibo.com/ajax/side/hotSearch"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": HEADERS["User-Agent"],
            "Cookie": f"SUB={sub}; SUBP={subp}",
            "Referer": "https://weibo.com/",
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        realtime = data.get("data", {}).get("realtime", [])
        res = []
        for i, item in enumerate(realtime[:30], 1):
            word = item.get("word") or item.get("note") or ""
            word_scheme = item.get("word_scheme") or f"#{word}#"
            num = item.get("num") or 0
            label = item.get("label_name", "")
            hot_short = f"{num / 10000:.1f}万" if isinstance(num, (int, float)) and num > 0 else ""
            if label:
                hot_short = f"{hot_short} {label}".strip()
            link = f"https://s.weibo.com/weibo?q={urllib.parse.quote(word_scheme)}"
            res.append({"rank": i, "title": word, "hot": hot_short, "url": link})
        return res


if __name__ == "__main__":
    if "--no-jitter" not in sys.argv:
        time.sleep(random.uniform(10, 90))
    out = {
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "zhihu": fetch_zhihu(),
        "weibo": fetch_weibo(),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
