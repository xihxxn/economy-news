import sqlite3
import os
import ai_processor  # 아까 수정한 ai_processor

def get_news_from_db():
    # 1. DB 연결 (경로 주의!)
    base_path = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(os.path.dirname(base_path), 'news_storage.db')
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 2. 저장된 기사 목록 불러오기
    cursor.execute("SELECT id, category, title, content FROM news_data ORDER BY id DESC LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        print("❌ DB에 저장된 기사가 없습니다. 수집기를 먼저 돌려주세요!")
        return None

    print("\n[ 📥 DB에서 불러온 최신 뉴스 ]")
    for row in rows:
        print(f"[{row[0]}] ({row[1]}) {row[2]}")
    
    selected_id = int(input("\n분석할 기사의 ID 번호를 입력하세요: "))
    
    # 3. 선택한 기사의 본문 반환
    for row in rows:
        if row[0] == selected_id:
            return {
                "category": row[1],
                "title": row[2],
                "content": row[3]
            }
    return None

def main():
    # 기사 가져오기
    news_item = get_news_from_db()
    
    if news_item:
        print(f"\n🚀 '{news_item['title']}' 기사를 분석합니다...")
        
        # 난이도와 관심사 설정 (테스트용)
        level = 3
        interest = "투자 기회"
        
        # 4. AI 프로세서 호출 (news_item['content']를 넘김!)
        result = ai_processor.run_analysis(
            news_item['content'], 
            level, 
            news_item['category'], 
            interest
        )
        
        print("\n" + "="*50)
        print(f"✨ AI 분석 결과 (난이도: {level})")
        print("-" * 50)
        print(result)
        print("="*50)

if __name__ == "__main__":
    main()