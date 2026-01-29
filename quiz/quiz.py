import sqlite3
import ast
import random
import os
import sys

# 1. 경로 설정 (부모 폴더의 모듈 참조용)
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

# 2. 다른 파편(모듈) 가져오기
from prompt import ai_processor

# --- [DB 데이터 로드 파편] ---

def get_news_list_from_db():
    db_path = os.path.join(parent_dir, 'news_storage.db')
    if not os.path.exists(db_path):
        print("❌ news_storage.db 파일이 없습니다. 수집기를 먼저 실행하세요.")
        return None

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        # pipeline.py에서 기대하는 (id, title, category, content) 순서
        cursor.execute("SELECT id, title, category, content FROM news_data ORDER BY id DESC LIMIT 10")
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        print(f"⚠️ DB 읽기 오류: {e}")
        return None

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

# --- [뉴스 분석 파편: 시현님 요청 반영 - 상세 리포트 기능] ---

def analyze_news(news_text, main_category):
    category_map = load_category_map()
    total_scores = {cat: 0 for cat in category_map.keys()}
    match_details = {} # 어떤 단어가 몇 번 나왔는지 저장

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
        print(f"⚠️ 매칭된 소분류 키워드가 없습니다. '{main_category}' 기초 퀴즈로 진행합니다.")
        print("-" * 60)
        return "ROOT_MODE", [main_category]

    best_categories = [cat for cat, score in total_scores.items() if score == max_score]
    
    # 분석 결과 출력 (시현님 요청 사항)
    for cat, words in match_details.items():
        word_str = ", ".join([f"{w}({c}회)" for w, c in words.items()])
        status = "⭐ [당첨]" if cat in best_categories else "   [후보]"
        print(f"{status} {cat:<10} | 총점: {total_scores[cat]:>2}점 | 키워드: {word_str}")

    print("-" * 60)
    print(f"✅ 최종 선정된 소분류 파편: {', '.join(best_categories)}")
    print("-" * 60)
    
    return "SUB_MODE", best_categories

# --- [LLM 검증 파편] ---

def verify_quizzes_with_llm(news_content, candidate_quizzes):
    if not candidate_quizzes: return []
    
    quiz_text = "\n".join([f"[{i}] {q['question']}" for i, q in enumerate(candidate_quizzes)])
    
    prompt = f"""
    아래 [기사 본문]을 읽고, 제공된 [퀴즈 목록] 중 기사 내용과 직접적으로 관련이 있는 퀴즈의 번호만 골라주세요.
    [기사 본문]
    {news_content[:1500]}
    
    [퀴즈 목록]
    {quiz_text}
    
    결과는 반드시 번호만 쉼표로 구분해서 답변하세요 (예: 0, 2). 없으면 'NONE'이라고 하세요.
    """
    
    try:
        response = ai_processor.client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model='llama-3.3-70b-versatile',
            temperature=0
        ).choices[0].message.content
        
        if "NONE" in response.upper(): return []
        
        valid_indices = [int(x.strip()) for x in response.split(",") if x.strip().isdigit()]
        return [candidate_quizzes[i] for i in valid_indices if i < len(candidate_quizzes)]
    except Exception as e:
        print(f"⚠️ AI 검증 실패: {e}")
        return candidate_quizzes # 에러 시 일단 후보 반환

# --- [퀴즈 세션 파편] ---

def start_quiz_session(mode, targets, news_content):
    candidate_quizzes = []

    if mode == "SUB_MODE":
        for cat in targets:
            q = get_quiz('sub', cat)
            if q: candidate_quizzes.append(q)
    else:
        q = get_quiz('root', targets[0] if isinstance(targets, list) else targets)
        if q: candidate_quizzes.append(q)

    print("\n🧐 AI가 기사와 퀴즈의 연관성을 2차 검증 중...")
    final_quizzes = verify_quizzes_with_llm(news_content, candidate_quizzes)

    if not final_quizzes:
        print("💡 적절한 소분류 퀴즈가 없어 기초 상식 퀴즈로 대체합니다.")
        fallback_cat = targets[0] if mode == "ROOT_MODE" else "경제"
        root_q = get_quiz('root', fallback_cat)
        if root_q: final_quizzes = [root_q]

    if not final_quizzes:
        print("❌ 출제 가능한 퀴즈가 없습니다.")
        return

    print(f"\n📝 총 {len(final_quizzes)}개의 퀴즈를 시작합니다!")
    score = 0
    for i, q in enumerate(final_quizzes, 1):
        print(f"\n[문제 {i}] {q['question']}")
        for opt in q['options']: print(opt)
        
        try:
            ans = input("\n정답 입력: ").strip()
            if int(ans) == q['answer']:
                print("\n✅ 정답!")
                score += 1
            else:
                print(f"\n❌ 오답 (정답: {q['answer']})")
                print(f"💡 해설: {q['explanation']}")
        except:
            print("⚠️ 숫자만 입력하세요.")

    print(f"\n🏆 최종 결과: {score}/{len(final_quizzes)}")

# --- [메인 실행부] ---

if __name__ == "__main__":
    print("🎯 [퀴즈 단독 모드] 저장된 기사를 분석하여 퀴즈를 생성합니다.")
    db_path = os.path.join(parent_dir, 'news_storage.db')
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, title, category, content FROM news_data ORDER BY id DESC LIMIT 10")
        news_rows = cursor.fetchall()
        conn.close()

        if not news_rows:
            print("❌ DB에 기사가 없습니다.")
        else:
            for row in news_rows:
                print(f"[{row[0]}] ({row[2]}) {row[1]}")
            
            choice = int(input("\n진행할 기사 ID 입력: "))
            selected = next((r for r in news_rows if r[0] == choice), None)
            
            if selected:
                _, title, category, content = selected
                # 텍스트 분석 및 리포트 출력
                mode, targets = analyze_news(content, category)
                # 퀴즈 실행
                start_quiz_session(mode, targets, content)
                
    except Exception as e:
        print(f"❌ 실행 오류: {e}")