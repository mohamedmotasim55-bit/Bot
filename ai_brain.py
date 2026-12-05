import os
import json
import time
import urllib.request
import urllib.error

MODEL = 'gemini-3.5-flash-lite'

def gemini_request(system_prompt, user_prompt, temperature=0.7):
    api_key = os.environ.get('GEMINI_KEY', '').strip()
    if not api_key:
        print("Error: GEMINI_KEY not set.")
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
                return ""
    except urllib.error.HTTPError as e:
        print(f"Gemini HTTP Error {e.code}: {e.read().decode('utf-8', 'ignore')[:200]}")
        if e.code == 429:
            print("Rate limit. Waiting 60s...")
            time.sleep(60)
        return ""
    except Exception as e:
        print(f"Request failed: {e}")
        return ""

def analyze_and_plan(report_data, best_profit, lessons):
    sys_prompt = (
        "You are an Elite Ultra-Aggressive Quant Analyst. "
        "Goal: Grow a FIXED $10 account to $50,000 on XAUUSD. Leverage 1:3000. "
        "Your strategy MUST double the profit every single week. "
        "Use Martingale, Grid, or extreme compounding. Target 500 trades/day. Be ruthless."
    )
    user_prompt = f"""
    Current Profit: {report_data['profit']} USD
    Best Profit (Must Double): {best_profit} USD 
    Total Trades: {report_data['trades']}
    Win Rate: {report_data['win_rate']}%
    Max Drawdown: {report_data['drawdown']}%
    
    Lessons Learned:
    {lessons}
    
    Report Details:
    {report_data['raw_text']}
    
    Why did we fail to double the profit? How can we increase lot sizes safely or find more trades?
    End with 'LESSON: [1 sentence]'
    """
    return gemini_request(sys_prompt, user_prompt, 0.7)

def generate_code(plan, lessons, base_code):
    sys_prompt = (
        "Master MQL5 Architect. 100% FREEDOM. "
        "Build a MASSIVE ultra-aggressive XAUUSD HFT bot for a $10 account with 1:3000 leverage. "
        "It MUST aim to double the profit from the previous week. "
        "CRITICAL FOR SPEED: Do NOT use Print(), Comment(), or ObjectCreate() inside OnTick. "
        "Initialize indicator handles ONLY in OnInit(). Do NOT call iCustom() in OnTick. "
        "Output ONLY raw MQL5 code, NO markdown."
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
