import sqlite3
import ast
import random

# --- 1. DB에서 데이터를 불러오는 도구들 ---

def load_category_map():
    """DB에서 카테고리-키워드 맵을 가져와 딕셔너리로 복원"""
    conn = sqlite3.connect('category_map.db')
    cursor = conn.cursor()
    cursor.execute("SELECT sub_category, keywords FROM category_keywords")
    rows = cursor.fetchall()
    conn.close()
    # "단어1,단어2" 문자열을 다시 ['단어1', '단어2'] 리스트로 변환
    return {row[0]: row[1].split(',') for row in rows}

def get_quiz(q_type, category_name):
    """DB에서 조건에 맞는 퀴즈를 랜덤으로 하나 추출"""
    conn = sqlite3.connect('economy_quiz.db')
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
            "options": ast.literal_eval(row[1]), # 문자열 리스트 복원
            "answer": row[2],
            "explanation": row[3]
        }
    return None

# --- 2. 메인 분석 로직 ---

def analyze_news(news_text):
    category_map = load_category_map()
    total_scores = {cat: 0 for cat in category_map.keys()}
    analysis_details = {} # 각 소분류별로 발견된 {단어: 횟수} 저장

    for cat, keywords in category_map.items():
        found_in_this_cat = {}
        for word in keywords:
            count = news_text.count(word)
            if count > 0:
                found_in_this_cat[word] = count
                total_scores[cat] += count
        
        # 단어가 하나라도 발견된 소분류만 저장
        if found_in_this_cat:
            analysis_details[cat] = found_in_this_cat

    # 점수가 하나도 없을 경우 처리
    max_score = max(total_scores.values()) if total_scores else 0
    if max_score == 0:
        return "ROOT_MODE", random.choice(['경제', '금융', '증권', '기업', '부동산'])

    # 최고 점수 소분류들 (n개)
    best_categories = [cat for cat, score in total_scores.items() if score == max_score]

    # --- 여기서부터 출력부 ---
    print("\n📊 [기사 분석 상세 리포트]")
    print("=" * 60)
    
    # 1. 모든 감지된 소분류와 단어 빈도 출력
    for cat, words in analysis_details.items():
        # 단어들을 '단어(n회)' 형태로 합치기
        word_details = ", ".join([f"'{w}'({c}회)" for w, c in words.items()])
        
        # 채택된 소분류에는 별표(⭐) 표시
        marker = "⭐ [채택]" if cat in best_categories else "   [후보]"
        print(f"{marker} {cat:<10} | 총점: {total_scores[cat]:>2}점 | 발견: {word_details}")

    print("=" * 60)
    print(f"✅ 최종적으로 {len(best_categories)}개의 카테고리 퀴즈를 출제합니다.\n")
    
    return "SUB_MODE", best_categories


# --- 3. 실행부 ---

def main():
    news_content = """
    지난해 하반기 지역 경기가 호남권을 제외한 모든 권역에서 소폭 개선된 것으로 나타났다.

    28일 한국은행이 발표한 지역경제보고서에 따르면, 수도권, 동남권, 충청권, 대경권, 강원권, 제주권 경기가 상반기보다 소폭 개선됐다. 호남권은 보합세를 보였다. 지난해 하반기 소비심리 개선과 소비쿠폰 등 정부의 소비 진작 정책에 힘입어 서비스업 생산이 증가했다. 다만 건설업 생산은 대부분 권역에서 감소했다.

    권역별 경기를 살펴보면, 수도권은 반도체 업황 호조 속에 증시 활황 등으로 금융·보험업 생산이 증가해 상반기에 이어 하반기도 개선세를 이어갔다. 동남권은 상반기 중 건설 생산 감소에 부진했지만 하반기 들어 선박 생산 호조, 관광객 증가에 따른 숙박·음식점업과 운수업 부문 생산 증가 덕분에 소폭 개선으로 전환됐다."
    충청권은 메모리 반도체와 프리미엄 디스플레이 생산 확대 등으로, 대경권은 아시아태평양경제협력체(APEC) 개최 파급 효과, 디스플레이 부문 성장 등으로 각각 소폭 개선세를 보였다. 강원권과 제주권은 의약품, 반도체 등 제조업 성장과 함께 관광객 증가에 따른 서비스업 생산 증가로 경기가 개선됐다.

    반면 호남권은 석유화학, 철강 등의 부진이 이어지는 가운데 도소매업, 운수업 등 서비스업이 회복세를 보여 하반기 보합을 기록했다.

    주택매매가격의 경우 수도권은 상승 폭이 확대됐고, 동남권과 호남권은 상승 전환, 충청권과 대경권, 강원권, 제주권은 하락 폭 축소를 각각 나타냈다.

    한은은 올해 상반기 지역 경제도 소폭 개선될 것으로 내다봤다. 한은은 “반도체 등 주요 제조업의 견조한 성장과 정부의 확장 재정 등에 힘입어 대부분 권역에서 소폭 개선되거나 강보합세를 보일 것”이라고 전망했다. 정민수 한은 지역경제조사팀장은 “지난해 하반기 정부 소비쿠폰 효과가 전 권역에서 나타났다”며 “(올해도) 정부 확장 재정이 성장을 조금 더 개선하는 효과가 전국적으로 나타날 것”이라고 설명했다.
    """ 

    mode, targets = analyze_news(news_content)
    
    quizzes_to_solve = []

    if mode == "SUB_MODE":
        # 동점인 모든 소분류에 대해 각각 퀴즈 1개씩 추출
        for cat in targets:
            q = get_quiz('sub', cat)
            if q: quizzes_to_solve.append(q)
    else:
        # 근본 퀴즈 모드
        q = get_quiz('root', targets)
        if q: quizzes_to_solve.append(q)


    if not quizzes_to_solve:
        print("❌ 출제할 퀴즈가 없습니다.")
        return

    print(f"\n📝 총 {len(quizzes_to_solve)}개의 문제가 준비되었습니다. 파이팅! 🔥")
    
    score_count = 0  # 맞춘 개수 카운트

    for i, quiz in enumerate(quizzes_to_solve, 1):
        print("-" * 50)
        print(f"[문제 {i}] {quiz['question']}")
        for opt in quiz['options']:
            print(opt)
        
        # 1. 사용자 입력 받기
        try:
            user_input = input("\n정답 번호를 입력하세요 (예: 1): ").strip()
            
            # 숫자가 아닌 것을 입력했을 때를 대비한 예외 처리
            user_answer = int(user_input)
            
            # 2. 정답 확인
            if user_answer == quiz['answer']:
                print("\n✅ 정답입니다! 정말 똑똑하시네요! 👏")
                score_count += 1
            else:
                print(f"\n❌ 아쉽게도 오답입니다... (선택: {user_answer} / 정답: {quiz['answer']})")
                print(f"💡 해설: {quiz['explanation']}")
                
        except ValueError:
            print("\n⚠️ 숫자(1, 2, 3, 4)만 입력해 주세요! 이번 문제는 무효 처리됩니다.")

    # 3. 최종 결과 리포트
    print("\n" + "=" * 50)
    print(f"🎊 모든 퀴즈 완료! 결과: {score_count} / {len(quizzes_to_solve)}")
    if score_count == len(quizzes_to_solve):
        print("🏆 만점입니다! 오늘 경제 뉴스 완벽 이해 완료!")
    else:
        print("📚 틀린 문제는 다시 한번 복습해 보세요!")
    print("=" * 50)

if __name__ == "__main__":
    main()


# 나중에 기사 DB에서 한 행을 읽어왔다고 가정하면
# news_row = {"title": "금리 동결 결정", "content": "한은이 이번에...", "category": "금융"}

# # 함수 호출 시 카테고리 정보를 함께 전달!
# today_quizzes = analyze_and_get_quizzes(news_row['content'], news_row['category'])