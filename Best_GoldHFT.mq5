#property strict
#include <Trade\Trade.mqh>
CTrade trade;

const double INITIAL_DEPOSIT = 10.0;
input int    MaxSpreadPoints = 35;
input double RiskPerTradePct = 15.0;
input int    MaxConcurrent   = 3;

enum ENUM_MARKET_REGIME { REGIME_TREND, REGIME_RANGE, REGIME_VOLATILE, REGIME_DEAD };

double lastTickPrice = 0;
ulong  lastTickTime  = 0;
int    tickVelocity  = 0;

int OnInit()
{
   trade.SetExpertMagicNumber(999888);
   trade.SetDeviationInPoints(10);
   trade.SetTypeFilling(ORDER_FILLING_IOC);
   return(INIT_SUCCEEDED);
}

ENUM_MARKET_REGIME DetectMarketRegime()
{
   double atr[];
   ArraySetAsSeries(atr, true);
   int hATR = iATR(_Symbol, PERIOD_M1, 14);
   if(CopyBuffer(hATR, 0, 0, 3, atr) < 3) { IndicatorRelease(hATR); return REGIME_DEAD; }
   IndicatorRelease(hATR);

   double spread = (double)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   if(spread > MaxSpreadPoints) return REGIME_DEAD;

   if(atr[0] > atr[1] * 1.35) return REGIME_VOLATILE;
   if(MathAbs(atr[0] - atr[2]) > _Point * 50) return REGIME_TREND;
   return REGIME_RANGE;
}

double CalculateCompoundingLot(int slPoints)
{
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   double equity  = AccountInfoDouble(ACCOUNT_EQUITY);
   double base    = MathMin(balance, equity);
   
   double tickVal = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(tickVal <= 0 || slPoints <= 0) return 0.01;

   double riskMoney = base * (RiskPerTradePct / 100.0);
   double lot = riskMoney / (slPoints * tickVal);
   
   double minLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double stepLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   
   lot = MathFloor(lot / stepLot) * stepLot;
   return MathMax(minLot, MathMin(maxLot, NormalizeDouble(lot, 2)));
}

void OnTick()
{
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   ulong  now = GetTickCount64();

   if(now - lastTickTime < 1000) tickVelocity++;
   else { tickVelocity = 1; lastTickTime = now; }

   ManageTrailingAndBreakeven(ask, bid);

   if(PositionsTotal() >= MaxConcurrent) return;

   ENUM_MARKET_REGIME regime = DetectMarketRegime();
   if(regime == REGIME_DEAD) return;

   double emaFast[], emaSlow[], rsi[];
   ArraySetAsSeries(emaFast, true);
   ArraySetAsSeries(emaSlow, true);
   ArraySetAsSeries(rsi, true);

   int hFast = iMA(_Symbol, PERIOD_M1, 3, 0, MODE_EMA, PRICE_CLOSE);
   int hSlow = iMA(_Symbol, PERIOD_M1, 8, 0, MODE_EMA, PRICE_CLOSE);
   int hRSI  = iRSI(_Symbol, PERIOD_M1, 5, PRICE_CLOSE);

   CopyBuffer(hFast, 0, 0, 2, emaFast);
   CopyBuffer(hSlow, 0, 0, 2, emaSlow);
   CopyBuffer(hRSI,  0, 0, 2, rsi);

   IndicatorRelease(hFast);
   IndicatorRelease(hSlow);
   IndicatorRelease(hRSI);

   int sl = 80;
   int tp = 120;
   double lot = CalculateCompoundingLot(sl);

   if(regime == REGIME_TREND || regime == REGIME_VOLATILE)
   {
      if(emaFast[0] > emaSlow[0] && emaFast[1] <= emaSlow[1] && tickVelocity >= 3 && rsi[0] < 75)
         trade.Buy(lot, _Symbol, ask, ask - sl * _Point, ask + tp * _Point, "Inst_Trend_Buy");
      else if(emaFast[0] < emaSlow[0] && emaFast[1] >= emaSlow[1] && tickVelocity >= 3 && rsi[0] > 25)
         trade.Sell(lot, _Symbol, bid, bid + sl * _Point, bid - tp * _Point, "Inst_Trend_Sell");
   }
   else if(regime == REGIME_RANGE)
   {
      if(rsi[0] < 20 && ask > lastTickPrice)
         trade.Buy(lot, _Symbol, ask, ask - sl * _Point, ask + tp * _Point, "Inst_Rev_Buy");
      else if(rsi[0] > 80 && bid < lastTickPrice)
         trade.Sell(lot, _Symbol, bid, bid + sl * _Point, bid - tp * _Point, "Inst_Rev_Sell");
   }

   lastTickPrice = (ask + bid) / 2.0;
}

void ManageTrailingAndBreakeven(double ask, double bid)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(PositionSelectByTicket(ticket))
      {
         double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
         double sl = PositionGetDouble(POSITION_SL);
         double tp = PositionGetDouble(POSITION_TP);
         long type = PositionGetInteger(POSITION_TYPE);

         if(type == POSITION_TYPE_BUY && bid - openPrice > 35 * _Point)
         {
            double newSL = NormalizeDouble(bid - 20 * _Point, _Digits);
            if(newSL > sl) trade.PositionModify(ticket, newSL, tp);
         }
         else if(type == POSITION_TYPE_SELL && openPrice - ask > 35 * _Point)
         {
            double newSL = NormalizeDouble(ask + 20 * _Point, _Digits);
            if(newSL < sl || sl == 0) trade.PositionModify(ticket, newSL, tp);
         }
      }
   }
}
