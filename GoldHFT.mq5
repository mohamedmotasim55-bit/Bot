#include <Trade\Trade.mqh>

CTrade tr;
input double  RiskPct     = 15.0;
input int     MaxOrders   = 10;
input int     SlPoints    = 50;
input int     TpPoints    = 150;
input int     TrailStart  = 30;
input int     TrailStep   = 15;
input double  LeverageF   = 1.5;

bool g_trendBuy = false, g_trendSell = false;
bool g_rangeBuy = false, g_rangeSell = false;
bool g_breakBuy = false, g_breakSell = false;
bool g_liqBuy   = false, g_liqSell   = false;
bool g_newsBuy  = false, g_newsSell  = false;

double g_prevClose = 0;
double g_high15 = 0, g_low15 = 0;
datetime g_lastBar = 0;

double CalcLot()
{
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double eq  = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk = MathMin(bal, eq) * (RiskPct / 100.0);
   double tickV = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickS = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tickV <= 0 || tickS <= 0 || SlPoints <= 0) return SYMBOL_VOLUME_MIN;
   
   double slVal = SlPoints * _Point / tickS * tickV;
   double lot = risk / slVal;
   
   // Compounding boost
   if(bal > 100.0) lot *= LeverageF;
   
   double minL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double stepL = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   
   lot = MathFloor(lot / stepL) * stepL;
   return MathMax(minL, MathMin(maxL, NormalizeDouble(lot, 2)));
}

void CheckBar()
{
   datetime curBar = iTime(_Symbol, PERIOD_M1, 0);
   if(curBar == g_lastBar) return;
   g_lastBar = curBar;
   
   // Reset flags
   g_trendBuy = g_trendSell = g_rangeBuy = g_rangeSell = g_breakBuy = g_breakSell = g_liqBuy = g_liqSell = g_newsBuy = g_newsSell = false;
   
   double opens[], highs[], lows[], closes[];
   double emaFast[], emaSlow[];
   ArraySetAsSeries(opens,true); ArraySetAsSeries(highs,true); ArraySetAsSeries(lows,true); ArraySetAsSeries(closes,true);
   ArraySetAsSeries(emaFast,true); ArraySetAsSeries(emaSlow,true);
   
   CopyOpen(_Symbol, PERIOD_M1, 0, 6, opens);
   CopyHigh(_Symbol, PERIOD_M1, 0, 6, highs);
   CopyLow(_Symbol, PERIOD_M1, 0, 6, lows);
   CopyClose(_Symbol, PERIOD_M1, 0, 6, closes);
   
   int hF = iMA(_Symbol, PERIOD_M1, 5, 0, MODE_EMA, PRICE_CLOSE);
   int hS = iMA(_Symbol, PERIOD_M1, 20, 0, MODE_EMA, PRICE_CLOSE);
   if(hF != INVALID_HANDLE && hS != INVALID_HANDLE)
   {
      CopyBuffer(hF, 0, 0, 2, emaFast);
      CopyBuffer(hS, 0, 0, 2, emaSlow);
      IndicatorRelease(hF);
      IndicatorRelease(hS);
      
      // 1. Trend
      if(emaFast[0] > emaSlow[0] && closes[0] > closes[1]) g_trendBuy = true;
      if(emaFast[0] < emaSlow[0] && closes[0] < closes[1]) g_trendSell = true;
   }
   
   // 2. Range (Reversal)
   if(closes[0] < closes[1] && closes[0] < closes[2] && g_trendSell) g_rangeBuy = true;
   if(closes[0] > closes[1] && closes[0] > closes[2] && g_trendBuy) g_rangeSell = true;
   
   // 3. Breakout (High/Low of last 5 closed bars)
   if(highs[0] > highs[1] && highs[0] > highs[2] && highs[0] > highs[3]) g_breakBuy = true;
   if(lows[0] < lows[1] && lows[0] < lows[2] && lows[0] < lows[3]) g_breakSell = true;
   
   // 4. Liquidity Sweep (Wick into previous range, close back)
   if(g_prevClose > 0)
   {
      if(lows[0] < g_prevClose && closes[0] > g_prevClose) g_liqBuy = true;
      if(highs[0] > g_prevClose && closes[0] < g_prevClose) g_liqSell = true;
   }
   g_prevClose = closes[0];
   
   // 5. News Spike (Volume/Range anomaly - approx by ATR expansion)
   double range = highs[0] - lows[0];
   if(range > _Point * 100) // Arbitrary high range for M1 Gold spike
   {
      if(closes[0] > opens[0]) g_newsBuy = true;
      else g_newsSell = true;
   }
}

void ManageTrailing(double bid, double ask)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(!PositionSelectByTicket(ticket)) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      
      double op = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl = PositionGetDouble(POSITION_SL);
      double tp = PositionGetDouble(POSITION_TP);
      long pt = PositionGetInteger(POSITION_TYPE);
      
      if(pt == POSITION_TYPE_BUY)
      {
         if(bid - op >= TrailStart * _Point)
         {
            double newSl = NormalizeDouble(bid - TrailStep * _Point, _Digits);
            if(newSl > sl + _Point) tr.PositionModify(ticket, newSl, tp);
         }
      }
      else if(pt == POSITION_TYPE_SELL)
      {
         if(op - ask >= TrailStart * _Point)
         {
            double newSl = NormalizeDouble(ask + TrailStep * _Point, _Digits);
            if(sl == 0 || newSl < sl - _Point) tr.PositionModify(ticket, newSl, tp);
         }
      }
   }
}

int OnInit()
{
   tr.SetExpertMagicNumber(999888);
   tr.SetTypeFillingBySymbol(_Symbol);
   return INIT_SUCCEEDED;
}

void OnTick()
{
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)) return;
   
   CheckBar();
   
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   
   ManageTrailing(bid, ask);
   
   if(PositionsTotal() >= MaxOrders) return;
   
   // Aggressive Entry Logics
   double lot = CalcLot();
   double slP = SlPoints * _Point;
   double tpP = TpPoints * _Point;
   
   if(g_trendBuy)
      tr.Buy(lot, _Symbol, ask, ask - slP, ask + tpP, "Trend_B");
   else if(g_trendSell)
      tr.Sell(lot, _Symbol, bid, bid + slP, bid - tpP, "Trend_S");
      
   if(g_rangeBuy && !g_trendSell)
      tr.Buy(lot, _Symbol, ask, ask - slP, ask + tpP, "Range_B");
   else if(g_rangeSell && !g_trendBuy)
      tr.Sell(lot, _Symbol, bid, bid + slP, bid - tpP, "Range_S");
      
   if(g_breakBuy)
      tr.Buy(lot, _Symbol, ask, ask - slP, ask + tpP, "Break_B");
   else if(g_breakSell)
      tr.Sell(lot, _Symbol, bid, bid + slP, bid - tpP, "Break_S");
      
   if(g_liqBuy)
      tr.Buy(lot, _Symbol, ask, ask - slP, ask + tpP, "Liq_B");
   else if(g_liqSell)
      tr.Sell(lot, _Symbol, bid, bid + slP, bid - tpP, "Liq_S");
      
   if(g_newsBuy)
      tr.Buy(lot, _Symbol, ask, ask - slP, ask + tpP, "News_B");
   else if(g_newsSell)
      tr.Sell(lot, _Symbol, bid, bid + slP, bid - tpP, "News_S");
}