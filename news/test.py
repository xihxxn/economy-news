import sqlite3
import feedparser
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth

# --- [1. 브라우저 설정 및 본문 추출] ---
def get_full_article_stealth(url):
    options = Options()
    options.add_argument("--headless") # 창 안 띄움
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    # 봇 감지 우회 설정 (이게 없으면 차단당합니다)
    stealth(driver,
        languages=["ko-KR", "ko"],
        vendor="Google Inc.",
        platform="Win32",
        webgl_vendor="Intel Inc.",
        renderer="Intel Iris OpenGL Engine",
        fix_hairline=True,
    )

    try:
        driver.get(url)
        time.sleep(3) # 페이지가 완전히 로딩될 때까지 대기

        # 1. AI 요약 박스 같은 불필요한 요소는 스크립트로 강제 제거
        driver.execute_script("""
            var suspects = ['.ai_summary', '.summary_area', '.view_summary', '.ai_area'];
            suspects.forEach(s => {
                var el = document.querySelector(s);
                if(el) el.remove();
            });
        """)

        # 2. 진짜 본문이 있는 영역에서 텍스트 추출
        # 매경은 .news_cnt 가 가장 확실한 본문 영역입니다.
        selectors = ['.news_cnt', '.art_txt', '#article_body', '.view_txt']
        content = ""
        for s in selectors:
            try:
                element = driver.find_element(By.CSS_SELECTOR, s)
                if element and len(element.text.strip()) > 200:
                    content = element.text.strip()
                    break
            except:
                continue
        
        driver.quit()
        
        # 말투가 기자 말투(~다.)인지 검사 (이모티콘 섞인 요약본 거르기)
        if content and ("요." in content[-5:] or "🏘️" in content):
            return None
            
        return content if len(content) > 100 else None
    except:
        driver.quit()
        return None

# --- [2. DB 초기화 및 수집 로직] ---
def init_db():
    conn = sqlite3.connect('news_archive.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT, title TEXT UNIQUE, content TEXT, link TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def collect_and_save():
    RSS_FEEDS = {
        "경제": "https://www.mk.co.kr/rss/30100041/",
        "부동산": "https://www.mk.co.kr/rss/50300009/",
        "증권": "https://www.mk.co.kr/rss/30200030/"
    }
    init_db()
    conn = sqlite3.connect('news_archive.db')
    cursor = conn.cursor()
    
    print("🚜 실제 브라우저(Stealth)로 수집을 시작합니다...")

    for category, rss_url in RSS_FEEDS.items():
        print(f"\n📂 [{category}] 섹션 확인 중...")
        feed = feedparser.parse(rss_url)
        for entry in feed.entries[:5]:
            if any(w in entry.title for w in ["[표]", "[포토]"]): continue
            
            content = get_full_article_stealth(entry.link)
            if content:
                try:
                    cursor.execute('INSERT INTO news (category, title, content, link) VALUES (?, ?, ?, ?)', 
                                 (category, entry.title, content, entry.link))
                    print(f"✅ 저장 성공: {entry.title[:20]}...")
                except sqlite3.IntegrityError:
                    print(f"⏭️ 중복 패스: {entry.title[:20]}...")
            else:
                print(f"❌ 수집 실패 (본문 없음/보안차단): {entry.title[:20]}...")
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    while True:
        print(f"\n🔔 {time.strftime('%H:%M:%S')} 수집 시작")
        collect_and_save()
        print("💤 1시간 동안 대기합니다...")
        time.sleep(3600)