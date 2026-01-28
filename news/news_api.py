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

# --- 1. DB 초기화 (title에 UNIQUE 제약 조건 추가) ---
def init_db():
    conn = sqlite3.connect('news_storage.db')
    cursor = conn.cursor()
    # title에 UNIQUE를 걸어서 중복 저장을 원천 차단합니다.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS news_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            title TEXT UNIQUE, 
            content TEXT,
            url TEXT,
            collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    return conn

# --- 2. 네이버 뉴스 본문 크롤러 ---
def get_content(url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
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
        print(f"\n📡 [{cat}] 카테고리 기사 수집 시작...")
        url = f"https://openapi.naver.com/v1/search/news.json?query={cat}&display=10&sort=sim"
        
        try:
            res = requests.get(url, headers=headers)
            items = res.json().get('items', [])
        except:
            print(f"❌ {cat} 검색 API 호출 실패")
            continue
        
        saved_count = 0
        for item in items:
            if saved_count >= 3: break 
            
            link = item['link']
            if "news.naver.com" in link:
                title = html.unescape(item['title'].replace('<b>', '').replace('</b>', ''))
                
                # 중복 체크 로직: DB에 이미 제목이 있는지 확인
                cursor.execute("SELECT id FROM news_data WHERE title = ?", (title,))
                if cursor.fetchone():
                    print(f"   ⏩ 건너뜀 (이미 저장된 기사): {title[:20]}...")
                    continue

                body = get_content(link)
                if body and len(body) > 200:
                    try:
                        cursor.execute(
                            "INSERT INTO news_data (category, title, content, url) VALUES (?, ?, ?, ?)",
                            (cat, title, body, link)
                        )
                        conn.commit() # 하나 저장할 때마다 바로 커밋
                        saved_count += 1
                        print(f"   ✅ 저장 성공: {title[:20]}...")
                        time.sleep(0.5) 
                    except sqlite3.IntegrityError:
                        # UNIQUE 제약 조건으로 인해 중복 발생 시 예외 처리
                        print(f"   ⏩ 중복 감지(DB): {title[:15]}...")
        
    conn.close()
    print("\n✨ 모든 수집 작업이 완료되었습니다!")

if __name__ == "__main__":
    collect_all_categories()