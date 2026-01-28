import summarize.prompts as prompts 
from groq import Groq
from summarize.config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

def run_analysis(news_text, level_code, category, interest):

    full_prompt = prompts.build_detailed_prompt(category, level_code, interest)
    
    completion = client.chat.completions.create(
        messages=[
            {"role": "system", "content": full_prompt},
            {"role": "user", "content": news_text}
        ],
        model='llama-3.3-70b-versatile',
        temperature=0.3, 
    )
    return completion.choices[0].message.content