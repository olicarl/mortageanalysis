# Swiss Mortgage Analysis Tool

A comprehensive Python script for comparing the financial outcomes of **renting vs buying** a home in Switzerland over a 30-year period. Each run analyzes ONE scenario with THREE strategies calculated simultaneously, strictly following Swiss mortgage regulations and characteristics.

## How It Works

Each run of the script analyzes **ONE scenario** with **THREE strategies** calculated simultaneously:

### The Three Strategies

**1. Buying with Minimum Amortization:**
- Invest capital into property (down payment)
- Pay only mandatory amortization (second mortgage over 15 years)
- Wealth = Property equity (Property Value - Outstanding Mortgages)
- Benefit from property appreciation and leverage

**2. Buying with Maximum Amortization:**
- Same as Strategy 1, PLUS:
- Use surplus income (after living costs and housing) for accelerated mortgage payback
- Pays down mortgages faster, increasing equity buildup
- Wealth = Property equity with lower outstanding debt

**3. Renting and Investing:**
- Invest down payment amount in financial assets (ETFs, stocks, bonds)
- Invest surplus income (after living costs and rent) at same ratio as buyer
- Wealth = Investment portfolio at specified return rate
- Benefit from compound investment returns and flexibility

### Fair Comparison

All three strategies use:
- The **same household income** (calculated from affordability requirements)
- The **same cost of living** expenses
- The **same investment discipline ratio** (default 33% of surplus)

This ensures a pure apples-to-apples comparison of the financial outcomes over 30 years.

## Features

- **Swiss-Compliant Mortgage Modeling**
  - 20% minimum down payment requirement
  - First mortgage: up to 66.67% (2/3) of property value
  - Second mortgage: from 66.67% to 80% of property value
  - Mandatory 15-year amortization of second mortgage
  - 1% annual maintenance costs

- **Affordability Calculation**
  - Required household income based on Swiss banking rules
  - 33% affordability ratio (housing costs ≤ 33% of income)
  - Imputed interest rate stress testing (typically 5%)
  - Helps you understand if you can qualify for the mortgage

- **Surplus Income Analysis**
  - Calculates surplus after household income, living costs, and housing/rent
  - Models extra mortgage payments from surplus (accelerated payback)
  - Models investment contributions for renters
  - Uses same investment discipline for both scenarios (fair comparison)

- **Three-Strategy Analysis**
  - Strategy 1: Buying with minimum (mandatory) amortization
  - Strategy 2: Buying with maximum amortization (using surplus income)
  - Strategy 3: Renting and investing (using surplus income)
  - All three calculated automatically in each run

- **Comprehensive Analysis**
  - Year-by-year cost tracking
  - Net wealth calculations for both scenarios
  - Investment portfolio growth modeling
  - Property value appreciation
  - Consistent income and lifestyle assumptions

- **Return on Investment (ROI) Analysis**
  - Calculate net wealth per CHF spent (efficiency metric)
  - Compare ROI across all three scenarios
  - Identify which strategy delivers the best return on every franc invested
  - Shows both absolute wealth and capital efficiency

- **AI-Powered PDF Report Generation** ✨ NEW
  - Generate comprehensive analysis reports using OpenAI GPT-4
  - Includes executive summary, detailed analysis, and actionable insights
  - Professional PDF format with tables and formatting
  - Timestamped filenames for easy tracking
  - Swiss-specific financial recommendations
  - Optional feature (requires OpenAI API key)

- **Visual Output**
  - Cumulative costs comparison
  - Net wealth over time
  - Return on Investment (ROI) bar chart
  - Wealth advantage analysis
  - Asset and liability breakdown

## Installation

1. **Install dependencies:**
   ```bash
   pip install -e .
   ```

   Or manually install:
   ```bash
   pip install numpy matplotlib openai reportlab python-dotenv markdown
   ```

2. **Run the analysis:**
   ```bash
   python main.py
   # Or with uv (recommended):
   uv run main.py
   ```

   This will generate a PNG file with the analysis plots (e.g., `conservative_investment_returns.png`)

3. **Optional: Enable AI-Powered Report Generation:**
   
   To generate comprehensive PDF reports with AI analysis:
   
   **Method 1: Using .env file (Recommended)**
   
   ```bash
   # Copy the example file
   cp .env.example .env
   
   # Edit .env and add your OpenAI API key
   nano .env  # or use your preferred editor
   ```
   
   Your `.env` file should look like:
   ```
   OPENAI_API_KEY=sk-proj-your-actual-key-here
   GENERATE_AI_REPORT=true
   ```
   
   Then simply run:
   ```bash
   uv run main.py
   ```
   
   **Method 2: Using environment variables**
   
   ```bash
   # Set your OpenAI API key
   export OPENAI_API_KEY='your-api-key-here'
   
   # Enable report generation
   export GENERATE_AI_REPORT=true
   
   # Run the analysis
   uv run main.py
   ```
   
   **Output:**
   - A PNG plot file (e.g., `conservative_investment_returns.png`)
   - A timestamped PDF report (e.g., `mortgage_analysis_report_20250121_143052.pdf`)
   
   **Getting an OpenAI API key:**
   - Sign up at [platform.openai.com](https://platform.openai.com)
   - Navigate to API Keys section
   - Create a new secret key
   - Add credits to your account (report generation costs ~$0.05-0.15 per report)
   
   **Security Note:** The `.env` file is already in `.gitignore` and will not be committed to git. This keeps your API key safe.

## Input Parameters

The script accepts the following parameters via the `MortgageInputs` dataclass:

| Parameter | Description | Example |
|-----------|-------------|---------|
| `property_value` | Total value of the property (CHF) | 1,000,000 |
| `annual_rent` | Annual rent cost at start (CHF) | 24,000 |
| `down_payment_percent` | Down payment as % of property value (min 20%) | 20 |
| `interest_rate_first_mortgage` | Interest rate for 1st mortgage (%) | 2.0 |
| `interest_rate_second_mortgage` | Interest rate for 2nd mortgage (%) | 2.5 |
| `investment_return_rate` | Expected return on investments for renter (e.g., ETFs) (%) | 4.0 |
| `housing_appreciation_rate` | Annual property appreciation rate (%) | 2.0 |
| `annual_rent_increase_rate` | Annual rent increase rate (%) | 2.0 |
| `monthly_cost_of_living` | Monthly living expenses for household (CHF, 0 to disable) | 8000 |
| `maintenance_cost_percent` | Annual maintenance as % of property value (default 1%) | 1.0 |
| `affordability_ratio` | Max housing costs as % of gross income (default 33%) | 0.33 |
| `imputed_interest_rate` | Interest rate for affordability stress test (default 5%) | 5.0 |
| `extra_payment_ratio` | Ratio of surplus used for investments/extra payments (default 33%) | 0.33 |
| `years` | Analysis period | 30 |

## Usage Examples

### Running an Analysis

Each run analyzes ONE scenario with all THREE strategies automatically calculated:

```bash
python main.py
# Or with uv (recommended):
uv run main.py
```

This will:
1. Calculate buying with minimum amortization
2. Calculate buying with maximum amortization (using surplus)
3. Calculate renting and investing (using surplus)
4. Generate a comprehensive plot comparing all three strategies
5. Print detailed summary statistics

### Customizing Your Scenario

Edit the parameters in `main.py` to match your situation:

```python
# Open main.py and modify the inputs section:
inputs = MortgageInputs(
    property_value=1_760_000,           # CHF 1.76 million property
    annual_rent=48_000,                 # CHF 4,000 per month (initial)
    down_payment_percent=35,            # 35% down payment
    interest_rate_first_mortgage=1.5,   # 1.5% for first mortgage
    interest_rate_second_mortgage=2.0,  # 2.0% for second mortgage
    investment_return_rate=5.0,         # 5% annual return (for renter)
    housing_appreciation_rate=3.0,      # 3% annual property appreciation
    annual_rent_increase_rate=1.6,      # 1.6% annual rent increase
    monthly_cost_of_living=8000,        # CHF 8,000 monthly cost of living
    years=30,                           # 30-year analysis period
)
```

### Example Scenario Output

For the default scenario (CHF 1.76M property, 35% down):
- Required household income: ~CHF 227K/year
- Buyer surplus: ~CHF 56K/year → ~CHF 18K extra mortgage payments
- Renter surplus: ~CHF 89K/year → ~CHF 29K annual investments
- Demonstrates impact of disciplined surplus management on wealth across all three strategies

### Running Different Scenarios

To analyze a different scenario:
1. Edit the parameters in `main.py`
2. Run `python main.py` again
3. Each run generates fresh output files with all three strategies

## Understanding Swiss Mortgages

### Affordability Requirements

Swiss banks have strict affordability rules to ensure borrowers can handle mortgage payments:

**The 33% Rule:**
- Annual housing costs should not exceed **33-35% of gross household income**
- This is the maximum affordability ratio banks will accept

**Imputed Interest Rate (Stress Test):**
- Banks don't use your actual mortgage rate for affordability calculations
- They use a higher **imputed rate** (typically **5%**) to stress-test affordability
- This ensures you can still afford payments if rates rise

**Housing Costs for Affordability:**
```
Annual Housing Costs = Imputed Interest + Maintenance + Amortization
Required Income = Annual Housing Costs / Affordability Ratio
```

**Example:**
- Property: CHF 1,000,000
- Down payment: 20% (CHF 200,000)
- Mortgage: CHF 800,000
- Imputed interest (5%): CHF 40,000
- Maintenance (1%): CHF 10,000  
- Amortization: CHF 8,889
- **Total costs: CHF 58,889**
- **Required income: CHF 178,452** (58,889 / 0.33)
- **Monthly: CHF 14,871**

### Mortgage Structure

In Switzerland, mortgages are divided into two tranches:

- **First Mortgage (1st tranche)**: Up to 66.67% of property value
  - Typically lower interest rate
  - No mandatory amortization
  - Can be maintained for the life of the property

- **Second Mortgage (2nd tranche)**: From 66.67% to 80% of property value
  - Higher interest rate than first mortgage
  - **Must be amortized within 15 years** (or by retirement age)
  - Reduces outstanding debt over time

### Example Calculation

For a CHF 1,000,000 property with 20% down payment:

- Down payment: CHF 200,000 (20%)
- Total loan: CHF 800,000 (80%)
- First mortgage: CHF 666,667 (66.67%)
- Second mortgage: CHF 133,333 (13.33%)

The second mortgage must be paid down over 15 years:
- Annual amortization: CHF 133,333 / 15 = CHF 8,889

### Additional Costs

- **Maintenance**: ~1% of property value annually
- **Mortgage Interest**: Paid annually on outstanding balance
- **Property Tax**: Varies by canton (not included in base calculation)

## Detailed Calculation Methodology

### Affordability Calculation

Before analyzing the buying scenario, the tool calculates if you can afford the mortgage based on Swiss banking requirements.

**Formula:**
```
Annual Housing Costs = Imputed Interest + Maintenance + Amortization
Required Income = Annual Housing Costs / Affordability Ratio (typically 0.33)
```

**Key Points:**
1. **Imputed Interest**: Banks use a stress-test rate (typically 5%), NOT your actual mortgage rate
   - This ensures you can afford payments even if rates rise
   - Applied to total mortgage (first + second)
   
2. **Maintenance**: Typically 1% of property value annually
   - Swiss banks always include this in affordability calculations
   
3. **Amortization**: Annual repayment of second mortgage (over 15 years)
   - First mortgage doesn't require amortization
   - Only second mortgage (if any) is included

4. **Affordability Ratio**: Typically 33% (some banks allow up to 35%)
   - Your housing costs cannot exceed this % of gross income
   - Very strict rule in Switzerland

**Example Calculation:**
- Property: CHF 1,000,000, down payment: 20%
- Total mortgage: CHF 800,000 (1st: CHF 666,667, 2nd: CHF 133,333)
- Imputed interest (5%): CHF 800,000 × 0.05 = CHF 40,000
- Maintenance (1%): CHF 1,000,000 × 0.01 = CHF 10,000
- Amortization: CHF 133,333 / 15 = CHF 8,889
- **Total: CHF 58,889**
- **Required income: CHF 58,889 / 0.33 = CHF 178,452 annually** (CHF 14,871 monthly)

### Surplus Income Calculation (Both Scenarios)

When `monthly_cost_of_living` is set, both scenarios calculate surplus income consistently:

```
Required Income = Annual Housing Costs / Affordability Ratio (from affordability analysis)
Annual Cost of Living = Monthly Cost of Living × 12
Annual Surplus = Required Income - Cost of Living - Housing Costs (or Rent)
Annual Investment/Extra Payment = Surplus × Extra Payment Ratio (default 33%)
```

**For Buyer:**
- Housing Costs = Interest + Maintenance + Mandatory Amortization
- Surplus used for voluntary extra mortgage payments
- Pays down second mortgage first, then first mortgage

**For Renter:**
- Housing Costs = Rent
- Surplus used for investment contributions
- Compounds at investment_return_rate

This ensures **fair comparison** - both use same income, living costs, and investment discipline.

### Buying Scenario Calculations

The buying scenario models homeownership where **all capital goes into the property** (no separate investments).

The tool calculates **TWO buying strategies**:
1. **Minimum amortization** (baseline - only mandatory payments)
2. **Maximum amortization** (accelerated payback using surplus income)

#### 1. Initial Setup (Year 0)
- **Down Payment**: Paid upfront, calculated as `property_value × (down_payment_percent / 100)`
- **First Mortgage**: Covers up to 66.67% (2/3) of property value
  - If total loan ≤ 66.67%: all goes to first mortgage
  - If total loan > 66.67%: capped at 66.67% of property value
- **Second Mortgage**: Covers the gap between down payment and first mortgage
  - Only exists if down payment < 33.33%
  - Maximum total loan is 80% (minimum 20% down payment)

#### 2. Annual Calculations (Year 1-30)

**Property Appreciation**
```
Property Value(year) = Property Value(year-1) × (1 + housing_appreciation_rate / 100)
```

**Mortgage Interest Payments** (paid annually, NOT reducing the principal for first mortgage)
```
First Mortgage Interest = Outstanding First Mortgage × (interest_rate_first_mortgage / 100)
Second Mortgage Interest = Outstanding Second Mortgage × (interest_rate_second_mortgage / 100)
```

**Second Mortgage Amortization** (mandatory repayment over 15 years)
```
Annual Amortization = Initial Second Mortgage / 15 years
Outstanding Second Mortgage(year) = Outstanding Second Mortgage(year-1) - Annual Amortization
```
After year 15, second mortgage = 0, amortization payments stop.

**Maintenance Costs** (scales with property value)
```
Maintenance(year) = Current Property Value × maintenance_cost_percent
```

**Total Annual Cost for Homeowner**
```
Annual Cost = First Mortgage Interest + Second Mortgage Interest + Maintenance + Amortization Payment
```

**Extra Voluntary Payments** (optional, if monthly_cost_of_living > 0)
```
If Surplus > 0:
    Extra Payment = Surplus × Extra Payment Ratio
    Apply to: Second Mortgage first, then First Mortgage
```

**Net Wealth** (property equity - what you actually own)
```
Net Wealth = Property Value - Outstanding First Mortgage - Outstanding Second Mortgage
```

**Important**: Buyer has NO separate investment portfolio. All wealth is in property equity.

**Two Buying Strategies Calculated:**
- **Strategy 1 (minimum)**: Only mandatory amortization, no extra payments
- **Strategy 2 (maximum)**: Includes voluntary extra payments from surplus income

### Renting Scenario Calculations

The renting scenario models a renter who **invests the down payment and surplus income** in financial assets:

#### 1. Initial Setup (Year 0)
- **Initial Investment**: The full down payment amount is invested (opportunity cost)
  - Money that would have been used for down payment → investments
  - Starts earning returns at `investment_return_rate`
- **No mortgage debt**: Renter has no liabilities

#### 2. Annual Calculations (Year 1-30)

**Rent Payment** (increases at specified rate)
```
Annual Rent(year) = Annual Rent(year-1) × (1 + annual_rent_increase_rate / 100)
```
Note: Rent increases can be different from property appreciation (regulated markets, rent control, etc.)

**Surplus Income for Investment** (if monthly_cost_of_living > 0)
```
Required Income = (calculated from affordability analysis)
Annual Cost of Living = Monthly Cost of Living × 12
Annual Surplus = Required Income - Cost of Living - Annual Rent
Annual Investment = Surplus × Extra Payment Ratio (typically 33%)
```

**Investment Portfolio** (compounds annually with surplus invested)
```
Portfolio(year) = Portfolio(year-1) × (1 + investment_return_rate / 100) + Annual Investment
```
where:
  - Portfolio(year=0) = Down Payment Amount (initial capital)
  - Annual Investment from surplus added each year
  - Uses same income and investment ratio as buyer

**Net Wealth** (renter's wealth is only their investments)
```
Net Wealth = Investment Portfolio
```
No property asset, but also no mortgage debt.

**Key Insights**: 
- Renter uses **same household income** as buyer (fair comparison)
- Renter typically has **more surplus** (rent < ownership costs)
- Benefits from **compound investment returns** without debt
- Maintains **liquidity and flexibility**

**Why Separate Rent Increase Rate?**
- Rent increases don't always track property values
- Regulated markets may have rent control (lower increases)
- Hot markets may see rent spikes (higher increases)
- More realistic modeling of actual rental market conditions

### Cumulative Costs Tracking

For both scenarios, we track total money **spent** (cash outflows that don't build assets):

**Buying Scenario**
```
Cumulative Cost = Down Payment + Σ(Mortgage Interest + Maintenance + Amortization)
```
- Down payment: Goes into property equity (asset)
- Mortgage interest: Pure cost (paid to bank)
- Maintenance: Pure cost (keeps property functional)
- Amortization: Reduces debt (builds equity in property)

**Renting Scenario**
```
Cumulative Cost = Σ(Annual Rent)
```
- Rent: Pure cost (no asset built)

**Note**: Investment contributions (from down payment and surplus) are not counted as "costs" because they become assets in the portfolio.

### Worked Example: Year 1 Calculation

Let's work through Year 1 for both scenarios with these inputs:
- Property Value: CHF 1,000,000
- Down Payment: 20% (CHF 200,000)
- Annual Rent (initial): CHF 24,000
- First Mortgage Rate: 2.0%
- Second Mortgage Rate: 2.5%
- Investment Return Rate (for renter): 4.0%
- Housing Appreciation: 2.0%
- Rent Increase Rate: 2.0%

#### Buying Scenario - Year 1

**Starting Position:**
- First Mortgage: CHF 666,667
- Second Mortgage: CHF 133,333
- Property Value: CHF 1,000,000

**Year 1 Calculations:**

1. Property appreciates: `1,000,000 × 1.02 = CHF 1,020,000`

2. Interest payments:
   - First mortgage: `666,667 × 0.02 = CHF 13,333`
   - Second mortgage: `133,333 × 0.025 = CHF 3,333`

3. Maintenance: `1,020,000 × 0.01 = CHF 10,200`

4. Second mortgage amortization: `133,333 / 15 = CHF 8,889`

5. **Total annual cost: CHF 35,755**

6. Second mortgage reduced: `133,333 - 8,889 = CHF 124,444`

**End of Year 1:**
- Property Value: CHF 1,020,000
- First Mortgage: CHF 666,667 (unchanged)
- Second Mortgage: CHF 124,444
- **Net Wealth (Property Equity): 1,020,000 - 666,667 - 124,444 = CHF 228,889**
- **Cumulative Costs: 200,000 + 35,755 = CHF 235,755**

#### Renting Scenario - Year 1

**Starting Position:**
- Investment Portfolio: CHF 200,000 (down payment invested instead)

**Year 1 Calculations:**

1. Rent paid: CHF 24,000

2. Cost difference (what renter saves and can invest):
   - Buyer costs: CHF 35,755
   - Rent: CHF 24,000
   - **Savings: CHF 11,755**

3. Investments grow:
   - Starting: CHF 200,000
   - Grows by 4%: `200,000 × 1.04 = CHF 208,000`
   - Add savings: `208,000 + 11,755 = CHF 219,755`

**End of Year 1:**
- Investment Portfolio: CHF 219,755
- **Net Wealth: CHF 219,755**
- **Cumulative Costs: CHF 24,000**

#### Comparison After Year 1

- Buying Net Wealth: CHF 228,889 (property equity)
- Renting Net Wealth: CHF 219,755 (investments)
- **Advantage: Buying by CHF 9,134**

The buyer has slightly higher net wealth due to property appreciation (2%) on a CHF 1M asset. However, the renter benefits from lower monthly costs and invests the difference. The gap will change over time depending on relative returns.

## Output and Plot Explanations

The script generates **five comprehensive plots** comparing all three strategies, saved as a high-resolution PNG file (300 DPI):

**The Three Strategies Shown:**
- **Buying (minimum)** - Blue solid line: Only mandatory amortization
- **Buying (maximum)** - Dark blue dashed line: With extra payments from surplus
- **Renting** - Pink line: Investing down payment and surplus income

### Plot 1: Cumulative Costs Over Time (Top Left)

**What it shows**: Total money spent (cash outflow) over 30 years

**Calculation**:
- **Buying (minimum)** (blue, solid): Down payment + mortgage interest + maintenance + mandatory amortization
- **Buying (maximum)** (dark blue, dashed): Same as above + voluntary extra payments from surplus
- **Renting** (pink): Sum of all rent payments

**How to interpret**:
- Lower line = less money spent out-of-pocket
- Extra payments increase total costs but build equity faster
- Renting typically shows lowest costs (no down payment, no maintenance)
- Does NOT account for wealth accumulation (that's Plot 2)

**Important note**: Lower cumulative costs don't mean better financial outcome! You must consider net wealth (assets minus liabilities).

### Plot 2: Net Wealth Over Time (Top Right)

**What it shows**: Your actual wealth position (what you own minus what you owe)

**Calculation**:
- **Buying (minimum)** (blue, solid): Property Value - Mortgages (property equity)
- **Buying (maximum)** (dark blue, dashed): Property Value - Reduced Mortgages (higher equity from extra payments)
- **Renting** (pink): Investment Portfolio only

**How to interpret**:
- Higher line = better wealth position
- **This is the most important plot for financial comparison**
- Shows your net worth in each scenario
- Buyer: Wealth from property appreciation and debt paydown
- Buyer with extra: Faster debt paydown = higher equity
- Renter: Wealth from investment portfolio growth with surplus income
- The final value (year 30) shows which scenario leaves you financially better off

**Key insight**: This is what you'd have if you liquidated everything and paid off all debts. Pure apples-to-apples comparison with same income and lifestyle.

### Plot 3: Return on Investment (ROI) Comparison (Top Right)

**What it shows**: Efficiency of each strategy - how much net wealth you get per CHF spent

**Calculation**:
```
ROI = Final Net Wealth (Year 30) / Total Cumulative Costs (Year 30)
```

**Bars shown**:
- **Buy (minimum)** (blue): Net wealth per franc spent with only mandatory amortization
- **Buy (maximum)** (dark blue): Net wealth per franc spent with accelerated mortgage payback
- **Rent** (pink): Net wealth per franc spent on rent and investments

**How to interpret**:
- **Higher bar = more efficient strategy** - you get more wealth per franc invested
- ROI > 1.0: You got more wealth than you spent (good)
- ROI < 1.0: You lost money (below break-even line)
- Red dashed line at 1.0 = break-even point

**Key insights**:
- **Renting often has higher ROI** because:
  - Lower total costs (no down payment, no maintenance)
  - Investment returns compound on surplus income
  - More capital-efficient strategy
- **Buying may have lower ROI but higher absolute wealth** because:
  - Larger initial capital investment (down payment)
  - Higher total costs (interest, maintenance)
  - Leverage amplifies returns on property appreciation
- **Extra payments reduce ROI but increase equity**:
  - More money spent (higher denominator)
  - Accelerated debt paydown (more equity)
  - Trade capital efficiency for financial security

**Example interpretation**:
- Buy (minimum): CHF 1.57 → Every CHF 1.00 spent returns CHF 1.57 in wealth (57% return)
- Buy (maximum): CHF 1.49 → Every CHF 1.00 spent returns CHF 1.49 in wealth (49% return)
- Rent: CHF 2.45 → Every CHF 1.00 spent returns CHF 2.45 in wealth (145% return)

**Important distinction**:
- **ROI measures efficiency** (return per franc spent)
- **Net Wealth measures absolute outcome** (total wealth accumulated)
- Best ROI ≠ Most wealth! Check both metrics:
  - High ROI with low costs = efficient but modest wealth
  - Low ROI with high costs = less efficient but potentially high wealth

**Use cases**:
- Compare capital efficiency across strategies
- Understand which strategy gives "best bang for your buck"
- See the trade-off between efficiency and absolute wealth
- Evaluate if extra payments are worth the reduced ROI

### Plot 4: Wealth Advantage - Buying vs Renting (Middle Row)

**What it shows**: Year-by-year wealth difference between scenarios

**Calculation**:
```
Wealth Advantage(year) = Net Wealth(buying, year) - Net Wealth(renting, year)
```

**How to interpret**:

**If monthly_cost_of_living = 0** (simple comparison):
- Single set of bars showing buying vs renting
- Green bars (positive): Buying is ahead
- Red bars (negative): Renting is ahead

**If monthly_cost_of_living > 0** (full three-strategy analysis):
- Two sets of side-by-side bars
  - Left bars: Buying (minimum) vs Renting
  - Right bars: Buying (maximum) vs Renting
- Shows impact of using surplus for extra payments
- Compare how wealth advantage changes with accelerated payback

**Use cases**:
- Quickly see which scenario wins in each year
- Identify break-even year (when bars switch from red to green, or vice versa)
- Understand how the advantage changes over time
- See the impact of extra mortgage payments on wealth outcomes

### Plot 5: Mortgage Paydown Over Time (Bottom Row)

**What it shows**: Outstanding mortgage debt over 30 years, showing the impact of extra payments

**Lines shown**:

**If monthly_cost_of_living = 0** (no extra payments):
1. **First Mortgage (minimum)** (red, solid): Outstanding first mortgage balance
   - FLAT LINE in Swiss system (no mandatory amortization)
   - Remains constant at initial level
2. **Second Mortgage** (orange, solid): Outstanding second mortgage balance
   - Decreases linearly over 15 years (mandatory amortization)
   - Reaches zero at year 15

**If monthly_cost_of_living > 0** (full three-strategy analysis):
1. **First Mortgage (minimum)** (red, solid): Baseline - stays flat
2. **First Mortgage (maximum)** (dark red, dashed): With voluntary payments from surplus
   - Decreases over time as surplus income pays down debt
   - Shows dramatic debt reduction from disciplined extra payments
3. **Second Mortgage** (orange, solid): Same for both buying strategies
   - Paid off in 15 years (mandatory)

**How to interpret**:
- **Flat first mortgage line** = Swiss characteristic (no mandatory paydown)
- **Declining first mortgage (dashed)** = Impact of extra payments from surplus
- **Gap between lines** = How much faster you can pay off debt with discipline
- **Year debt reaches zero** = When you're mortgage-free

**Key insights**:
- Extra payments dramatically reduce debt over time
- Most impact after year 15 (when second mortgage is paid off)
- Debt-free earlier = more net equity sooner
- Shows power of using surplus for accelerated payback
- Compare final debt levels: baseline vs accelerated payback

### Quick Reference: What to Look At

When analyzing your results, focus on these key points:

1. **Check Plot 2 (Net Wealth) FIRST**
   - This tells you which scenario is financially better
   - Look at the final values (year 30)
   - Higher line = winner

2. **Check Plot 3 (ROI) for efficiency**
   - Shows which strategy gives best return per franc spent
   - Higher bar = more capital-efficient
   - Compare efficiency vs absolute wealth
   - Understand the trade-offs

3. **Look at Plot 4 (Wealth Advantage) for timing**
   - Green bars = buying strategies are winning
   - Red bars = renting is winning
   - Compare both buying strategies (minimum vs maximum) against renting
   - Find the crossover point (break-even year)

4. **Review Plot 1 (Cumulative Costs) for cash flow**
   - Shows how much money you'll spend
   - Important for budgeting, but don't use alone for decisions
   - Lower costs don't always mean better wealth outcome

5. **Study Plot 5 (Mortgage Paydown) to understand debt reduction**
   - See how mortgage debt decreases over time
   - Buyer: Watch second mortgage decrease to zero by year 15
   - Renter: See investment portfolio growth
   - Compare buyer's equity vs renter's portfolio visually

**Most Important Metric**: Final Net Wealth (Plot 2, year 30)

## Detailed Summary Statistics

The script prints comprehensive summary statistics including:

1. **Initial Mortgage Structure**
   - Breakdown of down payment, first mortgage, second mortgage
   - Shows how much debt you're taking on

2. **Interest Rates and Assumptions**
   - All key rates used in calculations
   - Allows you to verify inputs

3. **After 30 Years - Three Strategies**
   - **Buying (minimum)**: Baseline with only mandatory amortization
   - **Buying (maximum)**: With accelerated payback from surplus income
   - **Renting**: Investment portfolio from down payment + surplus
   - For each strategy: Total costs, net wealth, final property/portfolio values

4. **Return on Investment (ROI) Analysis**
   - Net wealth per CHF spent for each strategy
   - Capital efficiency comparison
   - Shows which strategy delivers best "bang for your buck"
   - Identifies the efficiency winner

5. **Final Verdict**
   - Which strategy leaves you wealthiest (absolute wealth)
   - Which strategy has best ROI (efficiency)
   - By how much (in CHF)
   - Break-even year (if applicable): when strategies cross over

## Interpreting Your Results

### When Does Buying Make Sense?

Buying typically works better when:
- **High property appreciation** > investment returns (real estate outperforms stocks/bonds)
- **Low mortgage rates** reduce cost of leverage
- **Long time horizon** (20+ years) allows property appreciation to compound
- **High down payment** reduces debt and interest costs
- **Rent is expensive** relative to ownership costs

### When Does Renting Make Sense?

Renting typically works better when:
- **High mortgage rates** make borrowing expensive
- **Low property appreciation** limits home value growth
- **High investment returns** on financial assets (stocks/bonds outperform real estate)
- **Low rent** relative to ownership costs (renter can invest more savings)
- **Short time horizon** (< 10 years) - transaction costs and illiquidity matter
- **Flexibility needed** for career/life changes

### Common Patterns in Results

1. **Early Years**: Results vary based on costs:
   - If rent << ownership costs: Renter often ahead due to larger invested savings
   - If property appreciates quickly: Buyer can be ahead from day 1
   - Large down payment creates initial wealth for buyer (property equity)
   - Renter starts with same amount but in liquid investments

2. **Middle Years (10-20)**: Crossover period where:
   - Property appreciation accumulates for buyer
   - Second mortgage gets paid off (after year 15), boosting buyer's equity
   - Renter's portfolio compounds continuously
   - Gap narrows or reverses depending on relative returns

3. **Later Years (20-30)**: Winner depends on returns:
   - If property appreciation > investment returns: Buyer typically ahead
   - If investment returns > property appreciation: Renter can be ahead
   - Buyer benefits from leveraged gains (small down payment, full property appreciation)
   - Renter benefits from no debt and full liquidity

### Understanding Return on Investment (ROI)

The **ROI metric** (Net Wealth / Total Costs) reveals capital efficiency - how much wealth you build per franc spent:

**High ROI (>2.0)**:
- Very capital-efficient strategy
- Getting significant wealth relative to money spent
- Often means lower upfront costs and good returns
- Example: Renting with high investment returns

**Medium ROI (1.3-2.0)**:
- Solid returns on capital deployed
- Typical for real estate with moderate appreciation
- Balance of leverage and costs
- Example: Buying with reasonable appreciation

**Low ROI (1.0-1.3)**:
- Less efficient but still profitable
- High costs relative to wealth gained
- May still accumulate significant absolute wealth
- Example: Buying with high interest rates

**Key Insight**: Don't confuse ROI with absolute wealth!
- Scenario A: CHF 100k spent → CHF 300k wealth = ROI 3.0 (efficient, but modest wealth)
- Scenario B: CHF 2M spent → CHF 4M wealth = ROI 2.0 (less efficient, but much more wealth)

**When ROI matters most**:
- Limited capital available
- Want to maximize efficiency
- Comparing alternative uses of money
- Evaluating opportunity cost

**When absolute wealth matters more**:
- Have capital to deploy
- Long-term wealth building is primary goal
- Can afford the strategy regardless of efficiency
- Want maximum final net worth

### Break-Even Analysis

The **break-even year** is when buying and renting strategies have equal net wealth. This tells you:
- How long you need to stay to make buying worthwhile
- Your commitment timeline
- Risk if you need to move early

**Example**: "Break-even year: 18" means:
- Years 1-17: Renting leaves you wealthier
- Year 18: Buying and renting are equal
- Years 19-30: Buying leaves you wealthier

Note: The analysis compares both buying strategies (minimum and maximum amortization) against renting separately.

### Sample Output

```
================================================================================
SWISS MORTGAGE ANALYSIS SUMMARY
================================================================================

Property Value: CHF 1,000,000
Down Payment: CHF 200,000 (20%)
First Mortgage: CHF 666,667
Second Mortgage: CHF 133,333
Annual Rent: CHF 24,000

-----------------------------RATES AND ASSUMPTIONS------------------------------
First Mortgage Rate: 2.00%
Second Mortgage Rate: 2.50%
Investment Return Rate (Renter): 4.00%
Housing Appreciation Rate: 2.00%
Annual Rent Increase Rate: 2.00%

-----------------------------AFFORDABILITY ANALYSIS-----------------------------
Imputed Interest Rate (Stress Test): 5.00%
Affordability Ratio: 33% of gross income

Annual Housing Costs (for affordability):
  Imputed Interest (5.00%): CHF 40,000
  Maintenance (1%): CHF 10,000
  Amortization: CHF 8,889
  Total: CHF 58,889

>>> REQUIRED MINIMUM GROSS HOUSEHOLD INCOME: CHF 178,452 <<<
    (Monthly: CHF 14,871)

-----------------------------EXTRA PAYMENT ANALYSIS-----------------------------
Monthly Cost of Living: CHF 8,000
Annual Cost of Living: CHF 96,000
Surplus (Income - Living - Housing): CHF 23,563
Extra Payment Ratio: 33%
Annual Extra Mortgage Payment: CHF 7,776
Total Extra Payments Over 30 Years: CHF 377,304

---------------------------------AFTER 30 YEARS---------------------------------

Buying Strategy (Minimum Amortization):
  Total Costs Paid: CHF 1,173,794
  Net Wealth (Property Equity): CHF 1,144,695
  Property Value: CHF 1,811,362
  Remaining 1st Mortgage: CHF 666,667
  Remaining 2nd Mortgage: CHF 0

Buying Strategy (Maximum Amortization):
  Total Costs Paid: CHF 1,551,098
  Net Wealth (Property Equity): CHF 1,521,999
  Property Value: CHF 1,811,362
  Remaining 1st Mortgage: CHF 289,363
  Remaining 2nd Mortgage: CHF 0
  Extra Payments Made: CHF 377,304
  Wealth Improvement vs Minimum: CHF 377,304

Renting Strategy:
  Total Costs Paid: CHF 973,634
  Net Wealth: CHF 2,856,421
  Investment Portfolio: CHF 2,856,421
  Annual Investment from Surplus: CHF 17,230
  Total Investments Over 30 Years: CHF 716,900
    (Initial: CHF 200,000 + Annual: CHF 516,900)

-------------------------RETURN ON INVESTMENT ANALYSIS--------------------------
Net Wealth per CHF Spent (Efficiency Metric):

Buying (Minimum Amortization):
  Net Wealth: CHF 1,144,695
  Total Costs: CHF 1,173,794
  >>> ROI: CHF 0.98 per CHF spent <<<

Buying (Maximum Amortization):
  Net Wealth: CHF 1,521,999
  Total Costs: CHF 1,551,098
  >>> ROI: CHF 0.98 per CHF spent <<<

Renting:
  Net Wealth: CHF 2,856,421
  Total Costs: CHF 973,634
  >>> ROI: CHF 2.93 per CHF spent <<<

-------------------------------EFFICIENCY WINNER--------------------------------
Best Return on Investment: Renting
  Returns CHF 2.93 of wealth for every CHF 1.00 spent
  193.4% return on total investment

----------------------------------FINAL VERDICT---------------------------------
ABSOLUTE WEALTH: Renting is better than buying (minimum) by: CHF 1,711,726
ABSOLUTE WEALTH: Renting is better than buying (maximum) by: CHF 1,334,422

Renting remains advantageous throughout the 30-year period
================================================================================
```

## AI-Powered PDF Report

When AI report generation is enabled (via `GENERATE_AI_REPORT=true`), the tool generates a comprehensive PDF report that includes:

### What's in the AI Report:

1. **Executive Summary**
   - High-level findings and key recommendations
   - Quick verdict on rent vs. buy for your scenario
   - Critical factors influencing the decision

2. **Methodology Overview**
   - Brief explanation of Swiss mortgage structure
   - Analysis assumptions and approach
   - ROI vs. absolute wealth comparison framework

3. **Detailed Strategy Analysis**
   - In-depth analysis of buying with minimum amortization
   - Analysis of buying with maximum amortization (accelerated payback)
   - Renting strategy with investment discipline
   - Year-by-year wealth trajectory insights

4. **ROI vs. Absolute Wealth Trade-offs**
   - Capital efficiency analysis
   - When efficiency matters vs. when absolute wealth matters
   - Opportunity cost considerations

5. **Wealth Trajectory Analysis**
   - Key inflection points over the 30-year period
   - Break-even analysis
   - Long-term wealth projections

6. **Investor Profile Recommendations**
   - Recommendations for risk-averse investors
   - Guidance for growth-focused investors
   - Advice for flexibility-seeking individuals

7. **Swiss-Specific Considerations**
   - Mortgage structure implications
   - Affordability stress testing insights
   - Amortization requirements impact
   - Market-specific factors

8. **Actionable Insights**
   - Concrete next steps based on your analysis
   - What to consider before making a decision
   - Alternative scenarios to explore

### Report Format:

- **Professional PDF layout** with styled headings and tables
- **Complete input parameters table** showing all analysis assumptions
- **Summary table** comparing all three strategies side-by-side
- **Markdown-formatted content** with proper headings, lists, bold, and italic text
- **Timestamped filename** for version tracking (e.g., `mortgage_analysis_report_20250121_143052.pdf`)
- **10-15 pages** of comprehensive analysis
- Generated using **OpenAI GPT-5** (most powerful model) for nuanced financial insights

### Cost:

- Approximately **CHF 0.05-0.15 per report** (varies based on analysis complexity)
- Uses OpenAI API (requires account with credits)
- One-time generation per scenario run

### Example Output:

When you run with `GENERATE_AI_REPORT=true`, you'll see:

```bash
================================================================================
GENERATING AI-POWERED REPORT
================================================================================

📊 Preparing analysis data...
🤖 Calling OpenAI API to generate report (this may take 10-20 seconds)...
📄 Creating PDF document...

✅ AI Report generated successfully!
   📁 Report saved as: mortgage_analysis_report_20250121_143052.pdf
   📈 Plot saved as: conservative_investment_returns.png
```

The PDF will be saved in your current directory with all the analysis insights.

## Assumptions and Limitations

- Rent increases are assumed to track housing market appreciation
- Property taxes vary by canton and are not included
- Imputed rental value (Eigenmietwert) taxation is not modeled
- Transaction costs (notary fees, land registry) are not included
- Assumes constant interest rates over the period
- Investment returns are assumed to be constant

## Customization

You can modify the script to:
- Add tax considerations (imputed rental value, wealth tax)
- Include transaction costs
- Model variable interest rates
- Add inflation adjustments
- Consider different amortization strategies

## Requirements

**Core Dependencies:**
- Python >= 3.11
- numpy >= 1.24.0
- matplotlib >= 3.7.0

**Optional (for AI Report Generation):**
- openai >= 1.0.0
- reportlab >= 4.0.0
- python-dotenv >= 1.0.0
- markdown >= 3.5.0
- OpenAI API key with credits

## License

This is a tool for educational and analytical purposes. Consult with a financial advisor for personal financial decisions.

## Contributing

Feel free to enhance the model with additional Swiss-specific considerations such as:
- Cantonal tax variations
- Imputed rental value (Eigenmietwert)
- Variable interest rate scenarios
- Renovation costs over time

