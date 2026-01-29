import time
import os
import sys

# 1. 모듈 임포트 (스크린샷 구조 반영)
from news import news_api as collect_news
from prompt import ai_processor
from quiz import quiz as quiz_logic

def run_total_pipeline():
    # STEP 1: 뉴스 수집
    print("🚀 [STEP 1] 최신 뉴스 수집을 시작합니다...")
    collect_news.collect_all_categories()
    
    # STEP 2: 기사 선택
    print("\n🚀 [STEP 2] 분석할 기사를 선택하세요...")
    # quiz_logic 내부의 get_news_list_from_db 함수 사용
    # 만약 함수명이 다르면 quiz.py의 실제 함수명을 확인해주세요!
    news_rows = quiz_logic.get_news_list_from_db() 
    
    if not news_rows:
        print("❌ 분석할 뉴스가 없습니다.")
        return

    for row in news_rows:
        print(f"[{row[0]}] ({row[2]}) {row[1]}")
    
    try:
        choice = int(input("\n분석 및 퀴즈를 진행할 ID 입력: "))
        selected = next((r for r in news_rows if r[0] == choice), None)
        if not selected: return
        
        news_id, title, category, content = selected

        # STEP 3: 레벨 1로만 요약 (토큰 절약 버전)
        print(f"\n🚀 [STEP 3] '{title}' 기사를 유치원 선생님(LEVEL 1) 버전으로 요약합니다...")
        
        # 관심분야(interest)는 카테고리와 동일하게 전달
        summary = ai_processor.run_analysis(content, 1, category, category)
        
        print(f"\n[🍭 LEVEL 1 요약 결과]")
        print("-" * 30)
        print(summary)
        print("-" * 30)

        # STEP 4: 분석 및 퀴즈 세션
        print("\n🚀 [STEP 4] 기사 분석 및 퀴즈를 시작합니다...")
        mode, targets = quiz_logic.analyze_news(content, category)
        
        # quiz.py의 메인 퀴즈 풀이 로직 실행
        quiz_logic.start_quiz_session(mode, targets, content)

    except Exception as e:
        print(f"❌ 파이프라인 중단: {e}")

if __name__ == "__main__":
    run_total_pipeline()