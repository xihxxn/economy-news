import sqlite3
import html
import time
import requests
from bs4 import BeautifulSoup
import sys
import os

# 상위 폴더 config 가져오기
sys.path.append(os.path.dirname(os.path.abspath(os.path.dirname(__file__))))
import config

# --- 1. DB 초기화 함수 ---
def init_db():
    conn = sqlite3.connect('news_storage.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS news_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            title TEXT,
            content TEXT,
            url TEXT,
            collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    return conn

# --- 2. 네이버 뉴스 본문 크롤러 ---
def get_content(url):
    headers = {"User-Agent": "Mozilla/5.0..."}
    try:
        if "naver.com" not in url: return None
        res = requests.get(url, headers=headers)
        soup = BeautifulSoup(res.text, 'html.parser')
        content = soup.select_one('#newsct_article') or soup.select_one('#articleBodyContents')
        if content:
            for junk in content(['script', 'style', 'span', 'em']): junk.decompose()
            return content.get_text("\n", strip=True)
    except: return None
    return None

# --- 3. 카테고리별 수집 로직 ---
def collect_all_categories():
    categories = ["경제", "금융", "기업", "증권", "부동산"]
    conn = init_db()
    cursor = conn.cursor()
    
    headers = {
        "X-Naver-Client-Id": config.NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": config.NAVER_CLIENT_SECRET
    }

    for cat in categories:
        print(f"📡 [{cat}] 카테고리 기사 수집 중...")
        url = f"https://openapi.naver.com/v1/search/news.json?query={cat}&display=10&sort=sim"
        
        res = requests.get(url, headers=headers)
        items = res.json().get('items', [])
        
        saved_count = 0
        for item in items:
            if saved_count >= 3: break # 카테고리당 3개만!
            
            link = item['link']
            # 네이버 뉴스 링크만 골라내기
            if "n.news.naver.com" in link or "news.naver.com" in link:
                body = get_content(link)
                
                if body and len(body) > 200: # 본문이 너무 짧은 건 패스
                    title = html.unescape(item['title'].replace('<b>', '').replace('</b>', ''))
                    
                    cursor.execute(
                        "INSERT INTO news_data (category, title, content, url) VALUES (?, ?, ?, ?)",
                        (cat, title, body, link)
                    )
                    saved_count += 1
                    print(f"   ✅ 저장 성공: {title[:20]}...")
                    time.sleep(0.5) # 서버 부하 방지용 매너 타임
        
    conn.commit()
    conn.close()
    print("\n✨ 모든 수집 작업이 완료되었습니다!")

if __name__ == "__main__":
    collect_all_categories()