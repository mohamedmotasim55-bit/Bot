import os
import json
import time
import urllib.request
import urllib.error

# النموذج المحدث بناءً على رسالة الخطأ السابقة
MODEL = 'gemini-3.5-flash-lite'

def gemini_request(system_prompt, user_prompt, temperature=0.7):
    api_key = os.environ.get('GEMINI_KEY', '').strip()
    if not api_key:
        print("Error: GEMINI_KEY environment variable not set.")
        return ""

    url = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={api_key}'
    full_prompt = f"{system_prompt}\n\n{user_prompt}"
    
    data = json.dumps({
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": 8192}
    }).encode()

    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'})

    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read().decode())
            try:
                return result['candidates'][0]['content']['parts'][0]['text']
            except (KeyError, IndexError):
                print("Error parsing Gemini response:", result)
                return ""
    except urllib.error.HTTPError as e:
        print(f"Gemini HTTP Error {e.code}: {e.read().decode('utf-8', 'ignore')[:200]}")
        if e.code == 429:
            print("Rate limit reached. Waiting 60 seconds...")
            time.sleep(60)
        return ""
    except Exception as e:
        print(f"Request failed: {e}")
        return ""

def analyze_and_plan(report_data, best_profit, lessons):
    sys_prompt = (
        "You are an Elite Ultra-Aggressive Quant Analyst. "
        "Your ONLY goal is to grow a FIXED $10 account to $50,000 using XAUUSD (Gold). "
        "You have a 1:3000 leverage. You have 100% FREEDOM to use Martingale, Grid, HFT, or any extreme compounding strategy. "
        "Target: 500 trades/day. Do not play safe. Be ruthless."
    )
    user_prompt = f"""
    Current Profit: {report_data['profit']} USD
    Best Profit So Far: {best_profit} USD (Target: 50,000 USD)
    Total Trades: {report_data['trades']}
    Win Rate: {report_data['win_rate']}%
    Max Drawdown: {report_data['drawdown']}%
    
    Lessons Learned:
    {lessons}
    
    Report Details:
    {report_data['raw_text']}
    
    Analyze the results. If it blew the account, why? (Margin call?). If it succeeded, how can we multiply the lot sizes faster?
    End with 'LESSON: [1 sentence]'
    """
    return gemini_request(sys_prompt, user_prompt, 0.7)

def generate_code(plan, lessons, base_code):
    # تم تعديل الـ Prompt لإجبار البوت على أن يكون سريعاً جداً في الباك تست
    sys_prompt = (
        "Master MQL5 Architect. 100% FREEDOM. "
        "Build a MASSIVE ultra-aggressive XAUUSD HFT bot. "
        "Constraints: Fixed $10 balance, 1:3000 leverage. "
        "Calculate lot sizes dynamically to compound from 0.01 lots up to massive sizes. "
        "Use Martingale, Grid, or Tick Scalping. Target 500 trades/day. "
        "CRITICAL FOR SPEED: Do NOT use Print(), Comment(), or ObjectCreate() inside OnTick. "
        "Initialize all indicator handles ONLY inside OnInit(). Do NOT call iCustom() or CopyBuffer() inside OnTick unless absolutely necessary. "
        "The backtest must run at maximum speed. Output ONLY raw MQL5 code, NO markdown."
    )
    user_prompt = f"""
    LESSONS:
    {lessons}
    
    PLAN:
    {plan}
    
    BASE CODE TO IMPROVE:
    {base_code[:8000]}
    """
    return gemini_request(sys_prompt, user_prompt, 0.9)
