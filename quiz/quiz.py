import sqlite3
import ast
import random
import os
import sys

# 1. 경로 설정
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

# --- [DB 데이터 로드] ---

def load_category_map():
    conn = sqlite3.connect(os.path.join(parent_dir, 'category_map.db'))
    cursor = conn.cursor()
    cursor.execute("SELECT sub_category, keywords FROM category_keywords")
    rows = cursor.fetchall()
    conn.close()
    return {row[0]: row[1].split(',') for row in rows}

def get_quiz(q_type, category_name):
    conn = sqlite3.connect(os.path.join(parent_dir, 'economy_quiz.db'))
    cursor = conn.cursor()
    cursor.execute('''
        SELECT question, options, answer, explanation 
        FROM quiz_pool 
        WHERE type = ? AND category = ? 
        ORDER BY RANDOM() LIMIT 1
    ''', (q_type, category_name))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "question": row[0],
            "options": ast.literal_eval(row[1]),
            "answer": row[2],
            "explanation": row[3]
        }
    return None

def get_news_list_from_db():
    db_path = os.path.join(parent_dir, 'news_storage.db')
    if not os.path.exists(db_path):
        print("❌ news_storage.db 파일이 없습니다.")
        return None
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, category, content FROM news_data ORDER BY id DESC LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    return rows

# --- [뉴스 분석: 키워드 카운트 기반] ---

def analyze_news(news_text, main_category):
    category_map = load_category_map()
    total_scores = {cat: 0 for cat in category_map.keys()}
    match_details = {}

    for cat, keywords in category_map.items():
        found_words = {}
        for word in keywords:
            count = news_text.count(word.strip())
            if count > 0:
                found_words[word.strip()] = count
                total_scores[cat] += count
        if found_words:
            match_details[cat] = found_words

    max_score = max(total_scores.values()) if total_scores else 0
    
    print("\n📊 [기사 키워드 분석 리포트]")
    print("-" * 60)
    
    if max_score == 0:
        print(f"⚠️ 매칭된 키워드 없음 -> '{main_category}' 퀴즈 진행")
        return "ROOT_MODE", [main_category]

    best_categories = [cat for cat, score in total_scores.items() if score == max_score]
    
    for cat, words in match_details.items():
        word_str = ", ".join([f"{w}({c}회)" for w, c in words.items()])
        status = "⭐ [선택]" if cat in best_categories else "   [후보]"
        print(f"{status} {cat:<10} | 총점: {total_scores[cat]:>2}점 | 키워드: {word_str}")

    print("-" * 60)
    return "SUB_MODE", best_categories

# --- [퀴즈 세션: AI 없이 바로 실행] ---

def start_quiz_session(mode, targets, news_content=None): # news_content는 이제 쓰지 않지만 인자 호환성을 위해 유지
    final_quizzes = []

    if mode == "SUB_MODE":
        # 키워드 점수가 가장 높은 소분류들에 대해 퀴즈 추출
        for cat in targets:
            q = get_quiz('sub', cat)
            if q: final_quizzes.append(q)
    else:
        # 대분류 퀴즈 추출
        q = get_quiz('root', targets[0])
        if q: final_quizzes.append(q)

    if not final_quizzes:
        print("❌ 출제 가능한 퀴즈가 없습니다.")
        return

    print(f"\n📝 {', '.join(targets)} 관련 퀴즈를 시작합니다!")
    score = 0
    for i, q in enumerate(final_quizzes, 1):
        print(f"\n[문제 {i}] {q['question']}")
        for opt in q['options']: print(opt)
        
        try:
            ans = input("\n정답 입력: ").strip()
            if int(ans) == q['answer']:
                print("✅ 정답!")
                score += 1
            else:
                print(f"❌ 오답 (정답: {q['answer']})")
                print(f"💡 해설: {q['explanation']}")
        except:
            print("⚠️ 숫자만 입력하세요.")

    print(f"\n🏆 최종 결과: {score}/{len(final_quizzes)}")

# --- [메인 실행부] ---
# DB에서 갖고오기 version
if __name__ == "__main__":
    news_rows = get_news_list_from_db()
    if news_rows:
        for row in news_rows:
            print(f"[{row[0]}] {row[1]}")
        
        choice = int(input("\n기사 ID 입력: "))
        selected = next((r for r in news_rows if r[0] == choice), None)
        
        if selected:
            mode, targets = analyze_news(selected[3], selected[2])
            start_quiz_session(mode, targets)

# 기사 하드코딩 version
# if __name__ == "__main__":
#     # --- [테스트용 데이터 설정] ---
#     test_title = "삼성전자, 기관 매수세에 힘입어 국내증시 반등 견인"
#     test_category = "경제"
#     test_content = """
#     한국은행의 기준 금리 인상 결정은 향후 통화 긴축 기조를 명확히 보여주었습니다. (금리/통화 +2점)
#     이에 대응해 삼성전자는 경영 효율화를 선언하고 분기 실적 개선에 총력을 다하고 있습니다. (실적/경영 +2점)
#     이 소식이 전해지자 국내증시 시장에서는 기관 매수세가 몰리며 지수가 반등했습니다. (국내증시 +2점)
#     """

#     print("🧪 [테스트 모드] DB 연결 없이 직접 입력한 기사로 로직을 검증합니다.")
#     print(f"📰 제목: {test_title}")
#     print("-" * 60)

#     # 1. 시현님의 키워드 카운트 분석 실행
#     mode, targets = analyze_news(test_content, test_category)
    
#     # 2. 분석 결과에 따른 퀴즈 세션 시작
#     # (이미 만들어둔 start_quiz_session 함수를 그대로 호출)
#     start_quiz_session(mode, targets)
 