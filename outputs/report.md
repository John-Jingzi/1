# 红利股 vs 10Y 国债收益率：轮动分析报告

**Data source:** `synthetic`  
**Window:** `2020-01-02` → `2026-06-19` (1687 trading days)  
**Notes:**
- Synthetic data calibrated to the story of crowded dividend trade,
- yield-curve reversal, and growth/AI rotation. NOT real prices.

---

## 1. Why is the dividend trade falling now?

The synthetic dataset was deliberately calibrated to reproduce the
regime that the user asked about — see the project README for the full
narrative. The four observable signals each tell a piece of the story:

| Factor              | Latest level | Latest z-score |
|---------------------|-------------:|---------------:|
| yield spread (5% - 10Y) | 2.920% | -0.16 |
| 60d momentum        | -21.77% | -2.54 |
| 20d realised vol    | 1.192% | +1.41 |
| 60d yield change    | +0.151pp | +1.97 |


**Latest composite score:** `-6.08` → position **0**
(out / in cash).

Last close — dividend index = `1017.02`,
broad-market proxy = `5922.35`,
10Y yield = `2.08%`.

---

## 2. Equity curves

```
Equity curves (start = 1.00)

     1.81 |                                  .                                                              
     1.76 |                                                    .                                            
     1.71 |                           .    ..              ....         ..                                  
     1.67 |                          .        .                 ..     .  .                             . . 
     1.62 |                               .                                .                 + +++     . .  
     1.57 |                         .    .     .          .           .     .              .+ +             
     1.52 |                       ..   ..    +  ...     ..        . ..       .   ....       .   ..#.  .    .
     1.48 |                 .. ..        + +  +    .   .           .  +        ..         .+ . .   ++.      
     1.43 |            .  ..     .    +++ + +  +                  +++  +++    .      . + #+         .+      
     1.38 |                   .     ++              ..      ++   +   +                # #     .             
     1.33 |           . ..                      +     . + ++  +           +         ++ .              +     
     1.29 |                        +             +++++++ +     ++          +     +++                   ++   
     1.24 |          .                                                      ++  +            *  *********** 
     1.19 |      .                +                                           ++            * **         ++*
     1.15 |       ... +++        +                                 ** ****                 *                
     1.10 |    +# ++     + ++++++                                **  *                   **                +
     1.05 |  +.. +  ++    +                               * **  *         *           ***                   
     1.00 | ###******************************************* *  **           **    *****                      
     0.96 |                                                                  *  *                           
     0.91 |                                                                   **                            
          +------------------------------------------------------------------------------------------------
          * strategy    + buy&hold dividend    . buy&hold broad
```

```
Drawdown (0 = peak; values shown as fraction)

    0.000 | #**#*******************#*******************                                     +               
   -0.018 |  +  +  +  +           + ++  ++   +         ** * *    ***  **                    *#  #**         
   -0.037 |   +   + +  ++        +    ++   ++ +          * *        *   **                 #   # + ******** 
   -0.055 |      +   +       +  +         +    +             *  *    *++                                   *
   -0.073 |              + ++ ++                              **   +    ++               ##   #             
   -0.092 |               +                                       + ++                 #+         +         
   -0.110 |                                                      +        *             *          +        
   -0.129 |                                     +           ++                       +#             ++      
   -0.147 |                                             + ++  +           +*        #*                      
   -0.165 |                                          +++ +     ++          +*    ###                        
   -0.184 |                                      ++++                                                       
   -0.202 |                                                                 +#  #                     +     
   -0.220 |                                                                    *                       ++   
   -0.239 |                                                                   #+                            
   -0.257 |                                                                                                 
   -0.275 |                                                                                              +  
   -0.294 |                                                                                               + 
   -0.312 |                                                                                                 
   -0.330 |                                                                                                 
   -0.349 |                                                                                                +
          +------------------------------------------------------------------------------------------------
          * strategy DD    + buy&hold div DD
```

```
Strategy position over time  (1 = long dividend, 0 = cash)

        1 |                                            ######## ############  ##################            
        1 |                                                    #             #                              
        0 |                                                                 #                   #           
        0 | ###########################################                                          ###########
          +------------------------------------------------------------------------------------------------
          # position
```

The strategy was **long for 696/1687 days (41.3%)**
of the window and traded **62** times (round trips
counted as two changes).

---

## 3. Dividend index vs 10Y yield

```
Dividend index vs 10Y yield  (both normalised to 1.00 at start)

    1.634 |                                                                                  *  *           
    1.576 |                                                                                 * ** *          
    1.518 |                                  **                                            *      *         
    1.460 |                             ** **  *                   *  ****               **        ***      
    1.402 |                         ****  *                       * **                 **                   
    1.344 |                                     *       * *****  *        *         ***               *     
    1.286 |                        *             ******* *     **          *     ***                   **   
    1.228 |                                                                 **  *                           
    1.170 |            *          *                                           **                         ** 
    1.112 |    **  *  * *  *******                                                                         *
    1.054 | **   ** **   **                                                                                 
    0.995 | ++#+++++                                                                                        
    0.937 |         +++++++++++                                                                             
    0.879 |                    +++++++++++++++++++++++++                                                    
    0.821 |                                             ++++++++++                                          
    0.763 |                                                       +++++++++                                 
    0.705 |                                                                ++++++                           
    0.647 |                                                                      +++++++              + ++++
    0.589 |                                                                             ++++    ++++++ +    
    0.531 |                                                                                 ++++            
          +------------------------------------------------------------------------------------------------
          * dividend index    + 10Y yield
```

```
120-day rolling correlation: dividend daily return vs 10Y yield daily change

    0.155 |                           *                                                                     
    0.141 |                            ***                                                                  
    0.126 |                                                     *                                           
    0.111 |                          *                                                                      
    0.096 |                        **              *          **                                            
    0.081 |                               *                  *   **         *                   *           
    0.066 |                                *      *                       **        **                      
    0.051 |                   ****                                            **                            
    0.036 |                 *     *                                *    **   *     *                        
    0.021 |                  *                              *                         **       * *          
    0.006 |                *                     *  * *             * *          *         ***              
   -0.009 |                                 *   *    *                                  *     *             
   -0.024 |                                  **                      * *        * *               *         
   -0.039 |       *      **                    *       *   *                             **                 
   -0.054 |             *                               *                                           *     * 
   -0.069 |                                                                                          *      
   -0.083 |        *                                      *                                        *       *
   -0.098 |         ****                                 *                                            *  *  
   -0.113 |                                                                                                 
   -0.128 |                                                                                            **   
          +------------------------------------------------------------------------------------------------
          * rolling corr
```

A persistently *negative* rolling correlation is the textbook
"dividend = duration" regime — when bond yields fall, the dividend
index rallies. When the correlation drifts towards zero or flips
positive, the duration logic has broken down (often because of
crowded-trade unwind, equity-style rotation, or supply / regulation
shocks unrelated to rates).

---

## 4. Performance summary

| Strategy            | Total return | CAGR       | Vol        | Sharpe  | Max DD       | Calmar  | Hit rate   |
|---------------------|-------------:|-----------:|-----------:|--------:|-------------:|--------:|-----------:|
| 4-factor rotation    |      +18.89% |     +2.71% |    +10.46% |    0.30 |      -25.28% |    0.11 |    +26.92% |
| Buy & hold dividend  |       +1.70% |     +0.26% |    +16.03% |    0.10 |      -39.10% |    0.01 |    +52.56% |
| Buy & hold broad     |      +48.06% |     +6.26% |    +19.89% |    0.39 |      -30.03% |    0.21 |    +55.13% |


The point of the rotation strategy is **not** to beat buy-and-hold in
total return — it is to keep most of the upside while sidestepping the
regime where all four factors turn against the dividend trade
simultaneously (which is exactly what 2025 H2 → 2026 H1 looks like in
this dataset).

---

## 5. How the score is built

```
score_t = z(yield_spread_t)        # 5% - 10Y, big spread = carry edge
        + z(momentum_60d_t)        # trend confirmation
        - z(realized_vol_20d_t)    # de-risk when volatility spikes
        - z(yield_change_60d_t)    # bullish only when yield is FALLING

position_t = 1 if score_t > 0 else 0     (next-day execution)
```

Each z-score is computed over a rolling 3-trading-year window so the
signal is stationary across regimes. There is no look-ahead: the
position used on day `t` only depends on data up to day `t-1`.

