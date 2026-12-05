import os
import json
import time
import urllib.request
import urllib.error

# استخدام نموذج Gemini 1.5 Flash (سريع ومجاني وحدود عالية)
# يمكنك تغييره إلى 'gemini-1.5-pro' إذا أردت ذكاءً أعلى (لكن حدود الطلبات أقل)
MODEL = 'gemini-1.5-flash'

def gemini_request(system_prompt, user_prompt, temperature=0.7):
    """يرسل طلب إلى Google Gemini API ويعيد الرد"""
    api_key = os.environ.get('GEMINI_KEY', '').strip()
    if not api_key:
        print("Error: GEMINI_KEY environment variable not set.")
        return ""

    # رابط Gemini API
    url = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={api_key}'
    
    # دمج رسالة النظام ورسالة المستخدم لأن Gemini يستخدم هيكل مختلف قليلاً
    full_prompt = f"{system_prompt}\n\n{user_prompt}"
    
    data = json.dumps({
        "contents": [{
            "parts": [{"text": full_prompt}]
        }],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 8192,
        }
    }).encode()

    req = urllib.request.Request(url, data=data, headers={
        'Content-Type': 'application/json',
        'User-Agent': 'Mozilla/5.0'
    })

    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read().decode())
            # استخراج النص من رد Gemini
            try:
                return result['candidates'][0]['content']['parts'][0]['text']
            except (KeyError, IndexError):
                print("Error parsing Gemini response:", result)
                return ""
                
    except urllib.error.HTTPError as e:
        error_msg = e.read().decode('utf-8', 'ignore')
        print(f"Gemini HTTP Error {e.code}: {error_msg[:200]}")
        if e.code == 429:
            print("Rate limit reached. Waiting 60 seconds...")
            time.sleep(60)
        return ""
    except Exception as e:
        print(f"Request failed: {e}")
        return ""

def analyze_and_plan(report_data, best_profit, lessons):
    """يحلل نتائج الباك تست ويقترح خطة تطوير"""
    sys_prompt = "You are an Elite Quant Analyst. Your goal is to push net profit infinitely higher on a 10 USD account. Target: 500 trades/day, 24/5 operation. Be concise."
    user_prompt = f"""
    Current Profit: {report_data['profit']} USD
    Best Profit So Far: {best_profit} USD
    Total Trades: {report_data['trades']}
    Win Rate: {report_data['win_rate']}%
    Max Drawdown: {report_data['drawdown']}%
    
    Lessons Learned:
    {lessons}
    
    Report Details:
    {report_data['raw_text']}
    
    Analyze the results. If it failed, explain why. If it succeeded, suggest how to make it more aggressive.
    End with 'LESSON: [1 sentence]'
    """
    return gemini_request(sys_prompt, user_prompt, 0.7)

def generate_code(plan, lessons, base_code):
    """يولد كود MQL5 جديد بناءً على الخطة"""
    sys_prompt = "Master MQL5 Architect. 100% FREEDOM. Build a MASSIVE multi-regime, high-frequency XAUUSD bot. Merge Tick Velocity, Breakout, Liquidity Sweep, Trend Following, Mean Reversion, News Scalping. Target 500 trades/day. Output ONLY raw MQL5 code, NO markdown, no explanations, just the code."
    user_prompt = f"""
    LESSONS:
    {lessons}
    
    PLAN:
    {plan}
    
    BASE CODE TO IMPROVE:
    {base_code[:8000]}
    """
    return gemini_request(sys_prompt, user_prompt, 0.9)
