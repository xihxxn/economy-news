import sqlite3
import ast
import random
import os
import sys

# 1. 경로 설정 (다른 폴더의 config 등을 참조하기 위함)
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# --- [기존 로직: DB 데이터 로드] ---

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

# --- [뉴스 DB에서 기사 목록 가져오기] ---

def get_news_list_from_db():
    db_path = os.path.join(parent_dir, 'news_storage.db')
    if not os.path.exists(db_path):
        print("❌ news_storage.db 파일이 없습니다. 수집기를 먼저 실행하세요.")
        return None

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    # 최신 순으로 5개만 출력
    cursor.execute("SELECT id, title, category, content FROM news_data ORDER BY id DESC LIMIT 5")
    rows = cursor.fetchall()
    conn.close()
    return rows

# --- [기존 로직: 메인 분석 함수] ---

def analyze_news(news_text, main_category):
    category_map = load_category_map()
    total_scores = {cat: 0 for cat in category_map.keys()}
    analysis_details = {}

    for cat, keywords in category_map.items():
        found_in_this_cat = {}
        for word in keywords:
            count = news_text.count(word)
            if count > 0:
                found_in_this_cat[word] = count
                total_scores[cat] += count
        if found_in_this_cat:
            analysis_details[cat] = found_in_this_cat

    max_score = max(total_scores.values()) if total_scores else 0
    
    # 출력부
    print("\n📊 [기사 분석 상세 리포트]")
    print("=" * 60)
    
    # 0점일 경우: 기사의 원래 대분류 활용
    if max_score == 0:
        print(f"⚠️ 특정 키워드가 발견되지 않았습니다. '{main_category}' 대분류 퀴즈로 진행합니다.")
        print("=" * 60)
        return "ROOT_MODE", [main_category]

    best_categories = [cat for cat, score in total_scores.items() if score == max_score]
    
    for cat, words in analysis_details.items():
        word_details = ", ".join([f"'{w}'({c}회)" for w, c in words.items()])
        marker = "⭐ [채택]" if cat in best_categories else "   [후보]"
        print(f"{marker} {cat:<10} | 총점: {total_scores[cat]:>2}점 | 발견: {word_details}")

    print("=" * 60)
    return "SUB_MODE", best_categories

# --- [실행부: DB 연동 버전] ---

def main():
    # 1. DB에서 기사 선택
    news_rows = get_news_list_from_db()
    if not news_rows: return

    print("\n[ 📥 DB에 저장된 최신 뉴스 ]")
    for row in news_rows:
        print(f"[{row[0]}] ({row[2]}) {row[1]}")
    
    try:
        choice = int(input("\n퀴즈를 풀 기사 ID를 선택하세요: "))
        selected_news = next((r for r in news_rows if r[0] == choice), None)
        
        if not selected_news:
            print("❌ 잘못된 ID입니다.")
            return

        # 2. 분석 시작
        mode, targets = analyze_news(selected_news[3], selected_news[2])
        
        quizzes_to_solve = []
        if mode == "SUB_MODE":
            for cat in targets:
                q = get_quiz('sub', cat)
                if q: quizzes_to_solve.append(q)
        else:
            q = get_quiz('root', targets[0])
            if q: quizzes_to_solve.append(q)

        # 3. 퀴즈 진행 (기존 quiz.py 로직 동일)
        if not quizzes_to_solve:
            print("❌ 매칭되는 퀴즈가 없습니다.")
            return

        print(f"\n📝 총 {len(quizzes_to_solve)}개의 문제가 준비되었습니다. 파이팅! 🔥")
        score_count = 0

        for i, quiz in enumerate(quizzes_to_solve, 1):
            print("-" * 50)
            print(f"[문제 {i}] {quiz['question']}")
            for opt in quiz['options']:
                print(opt)
            
            user_input = input("\n정답 번호를 입력하세요: ").strip()
            if user_input.isdigit() and int(user_input) == quiz['answer']:
                print("\n✅ 정답입니다!")
                score_count += 1
            else:
                print(f"\n❌ 오답입니다. 정답은 {quiz['answer']}번!")
                print(f"💡 해설: {quiz['explanation']}")

        print("\n" + "=" * 50)
        print(f"🎊 완료! 최종 점수: {score_count} / {len(quizzes_to_solve)}")
        print("=" * 50)

    except ValueError:
        print("⚠️ 숫자를 입력해주세요.")

if __name__ == "__main__":
    main()