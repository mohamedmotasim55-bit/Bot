//+------------------------------------------------------------------+
//|                     XAUUSD M1 Aggressive EA                     |
//|  5 independent entry systems: Trend, Range, Breakout, Liquidity   |
//|  Sweep, News Spike. Aggressive compounding, instant trailing.   |
//+------------------------------------------------------------------+
#property strict
#property script_show_inputs

//--- inputs
input double  RiskPct          =15;      // % of equity risked per trade
input int     MaxConcurrent    =3;       // max open positions
input int     MaxSpreadPoints  =35;      // max spread (points)
input int     TrailStartPoints =35;      // points profit before trailing
input int     TrailStepPoints  =20;      // trailing step (points)

//--- globals
#define MAGIC   999888
#define DEV     10
CTrade  tr;
double  LastMid=0;

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
  {
   tr.SetExpertMagicNumber(MAGIC);
   tr.SetDeviation(DEV);
   tr.SetTypeFillingBySymbol(_Symbol);   // required
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Calculate lot size with compounding                              |
//+------------------------------------------------------------------+
double CalcLot(int sl_points)
  {
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   double tick_val=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   if(tick_val<=0||sl_points<=0) return(0.01);
   double risk_money=equity*RiskPct/100.0;
   double lot=risk_money/(sl_points*_Point*tick_val);
   double min=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double max=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   lot=MathFloor(lot/step)*step;
   return(MathMax(min,MathMin(max,NormalizeDouble(lot,2))));
  }

//+------------------------------------------------------------------+
//| Send order (direction)                                           |
//+------------------------------------------------------------------+
bool SendOrder(bool buy,double lot,double price,double sl,double tp,string comment)
  {
   if(buy) return(tr.Buy(lot,_Symbol,price,sl,tp,comment));
   else    return(tr.Sell(lot,_Symbol,price,sl,tp,comment));
  }

//+------------------------------------------------------------------+
//| Trend entry (EMA cross)                                          |
//+------------------------------------------------------------------+
void TrendEntry()
  {
   int hFast=iMA(_Symbol,PERIOD_M1,3,0,MODE_EMA,PRICE_CLOSE);
   int hSlow=iMA(_Symbol,PERIOD_M1,8,0,MODE_EMA,PRICE_CLOSE);
   double fast[],slow[];
   ArraySetAsSeries(fast,true); ArraySetAsSeries(slow,true);
   if(CopyBuffer(hFast,0,0,2,fast)<2||CopyBuffer(hSlow,0,0,2,slow)<2)
      { IndicatorRelease(hFast); IndicatorRelease(hSlow); return; }
   IndicatorRelease(hFast); IndicatorRelease(hSlow);

   int sl=80,tp=120;
   double lot=CalcLot(sl);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(fast[0]>slow[0] && fast[1]<=slow[1])
        SendOrder(true,lot,ask,ask-sl*_Point,ask+tp*_Point,"TrendBuy");
   else if(fast[0]<slow[0] && fast[1]>=slow[1])
        SendOrder(false,lot,bid,bid+sl*_Point,bid-tp*_Point,"TrendSell");
  }

//+------------------------------------------------------------------+
//| Range entry (RSI bounce)                                        |
//+------------------------------------------------------------------+
void RangeEntry()
  {
   int hRSI=iRSI(_Symbol,PERIOD_M1,5,PRICE_CLOSE);
   double rsi[];
   ArraySetAsSeries(rsi,true);
   if(CopyBuffer(hRSI,0,0,2,rsi)<2){ IndicatorRelease(hRSI); return; }
   IndicatorRelease(hRSI);
   int sl=70,tp=110;
   double lot=CalcLot(sl);
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(rsi[0]<20) SendOrder(true,lot,ask,ask-sl*_Point,ask+tp*_Point,"RangeBuy");
   if(rsi[0]>80) SendOrder(false,lot,bid,bid+sl*_Point,bid-tp*_Point,"RangeSell");
  }

//+------------------------------------------------------------------+
//| Breakout entry (new high/low)                                    |
//+------------------------------------------------------------------+
void BreakoutEntry()
  {
   double high[],low[];
   ArraySetAsSeries(high,true); ArraySetAsSeries(low,true);
   if(CopyHigh(_Symbol,PERIOD_M1,0,2,high)<2||CopyLow(_Symbol,PERIOD_M1,0,2,low)<2) return;
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   int sl=90,tp=130;
   double lot=CalcLot(sl);
   if(ask>high[1]) SendOrder(true,lot,ask,ask-sl*_Point,ask+tp*_Point,"BreakBuy");
   if(bid<low[1])  SendOrder(false,lot,bid,bid+sl*_Point,bid-tp*_Point,"BreakSell");
  }

//+------------------------------------------------------------------+
//| Liquidity sweep (volume spike + pullback)                        |
//+------------------------------------------------------------------+
void LiquiditySweep()
  {
   long vol[];
   ArraySetAsSeries(vol,true);
   if(CopyTickVolume(_Symbol,PERIOD_M1,0,3,vol)<3) return;
   double avg=(vol[1]+vol[2])/2.0;
   if(vol[0]>avg*3) // volume spike
     {
      double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
      int sl=85,tp=115;
      double lot=CalcLot(sl);
      // price pullback after spike
      if(ask<Close[1]) SendOrder(true,lot,ask,ask-sl*_Point,ask+tp*_Point,"SweepBuy");
      if(bid>Close[1]) SendOrder(false,lot,bid,bid+sl*_Point,bid-tp*_Point,"SweepSell");
     }
  }

//+------------------------------------------------------------------+
//| News spike (sudden ATR increase)                                 |
//+------------------------------------------------------------------+
void NewsSpike()
  {
   int hATR=iATR(_Symbol,PERIOD_M1,14);
   double atr[];
   ArraySetAsSeries(atr,true);
   if(CopyBuffer(hATR,0,0,2,atr)<2){ IndicatorRelease(hATR); return; }
   IndicatorRelease(hATR);
   static double prevATR=0;
   if(prevATR>0 && atr[0]>prevATR*2.0) // ATR doubled -> possible news
     {
      double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
      int sl=100,tp=150;
      double lot=CalcLot(sl);
      if(ask>Close[1]) SendOrder(true,lot,ask,ask-sl*_Point,ask+tp*_Point,"NewsBuy");
      else            SendOrder(false,lot,bid,bid+sl*_Point,bid-tp*_Point,"NewsSell");
     }
   prevATR=atr[0];
  }

//+------------------------------------------------------------------+
//| Trailing stop (instant)                                          |
//+------------------------------------------------------------------+
void TrailManage()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong ticket=PositionGetTicket(i);
      if(!PositionSelectByTicket(ticket)) continue;
      double open=PositionGetDouble(POSITION_PRICE_OPEN);
      double sl  =PositionGetDouble(POSITION_SL);
      double cur=PositionGetDouble(POSITION_TYPE)==POSITION_TYPE_BUY?
                 SymbolInfoDouble(_Symbol,SYMBOL_BID):
                 SymbolInfoDouble(_Symbol,SYMBOL_ASK);
      if(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY)
        {
         if(cur-open>TrailStartPoints*_Point)
           {
            double newSL=NormalizeDouble(cur-TrailStepPoints*_Point,_Digits);
            if(newSL>sl) tr.PositionModify(ticket,newSL,0);
           }
        }
      else
        {
         if(open-cur>TrailStartPoints*_Point)
           {
            double newSL=NormalizeDouble(cur+TrailStepPoints*_Point,_Digits);
            if(newSL<sl || sl==0) tr.PositionModify(ticket,newSL,0);
           }
        }
     }
  }

//+------------------------------------------------------------------+
//| Tick handler                                                     |
//+------------------------------------------------------------------+
void OnTick()
  {
   // spread filter
   if(SymbolInfoInteger(_Symbol,SYMBOL_SPREAD)>MaxSpreadPoints) return;
   // limit concurrent positions
   if(PositionsTotal()>=MaxConcurrent) return;

   // entry engines
   TrendEntry();
   RangeEntry();
   BreakoutEntry();
   LiquiditySweep();
   NewsSpike();

   // trailing
   TrailManage();

   // store mid price for sweep logic
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   LastMid=(ask+bid)/2.0;
  }
//+------------------------------------------------------------------+