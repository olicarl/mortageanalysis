# Swiss Mortgage Analysis Tool

A comprehensive Python script for comparing the financial outcomes of **renting vs buying** a home in Switzerland over a 30-year period. This tool strictly follows Swiss mortgage regulations and characteristics.

## How It Works

This tool compares two wealth-building strategies:

**Buying Strategy:**
- Invest all capital into property (down payment + amortization payments)
- Wealth = Property equity (Property Value - Outstanding Mortgages)
- Benefit from property appreciation and leverage

**Renting Strategy:**
- Invest down payment amount in financial assets (ETFs, stocks, bonds)
- Each year, invest the cost savings (difference between ownership costs and rent)
- Wealth = Investment portfolio at specified return rate
- Benefit from compound investment returns and flexibility

The comparison shows which strategy builds more wealth over 30 years.

## Features

- **Swiss-Compliant Mortgage Modeling**
  - 20% minimum down payment requirement
  - First mortgage: up to 66.67% (2/3) of property value
  - Second mortgage: from 66.67% to 80% of property value
  - Mandatory 15-year amortization of second mortgage
  - 1% annual maintenance costs

- **Comprehensive Analysis**
  - Year-by-year cost tracking
  - Net wealth calculations for both scenarios
  - Investment portfolio growth modeling
  - Property value appreciation
  - Multiple scenario comparisons

- **Visual Output**
  - Cumulative costs comparison
  - Net wealth over time
  - Wealth advantage analysis
  - Asset and liability breakdown

## Installation

1. **Install dependencies:**
   ```bash
   pip install -e .
   ```

   Or manually install:
   ```bash
   pip install numpy matplotlib
   ```

2. **Run the analysis:**
   ```bash
   python main.py
   # Or with uv (recommended):
   uv run main.py
   ```

   This will generate a PNG file with the analysis plots (e.g., `conservative_investment_returns.png`)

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
| `maintenance_cost_percent` | Annual maintenance as % of property value | 1.0 |
| `years` | Analysis period | 30 |

## Usage Examples

### Default Scenario (Conservative)

The script comes with three pre-configured scenarios. By default, it runs the conservative scenario:

```python
python main.py
```

### Custom Scenario

Edit `main.py` and create your own scenario:

```python
custom_scenario = MortgageInputs(
    property_value=800_000,      # CHF 800k property
    annual_rent=20_000,          # CHF 20k annual rent (initial)
    down_payment_percent=25,     # 25% down payment
    interest_rate_first_mortgage=2.2,
    interest_rate_second_mortgage=2.7,
    investment_return_rate=5.0,  # Return for renter's investments
    housing_appreciation_rate=2.5,  # Property value increases
    annual_rent_increase_rate=2.0,  # Rent increases
)

analysis = SwissMortgageAnalysis(custom_scenario)
analysis.plot_comparison("custom_scenario.png")
```

### Multiple Scenarios

The script includes three scenarios you can uncomment in `main()`:

1. **Scenario 1: Conservative Returns**
   - CHF 1.76M property, 35% down payment
   - 2.0% / 2.5% mortgage rates
   - 4% investment returns (renter)
   - 4.57% housing appreciation
   - 2% rent increases

2. **Scenario 2: Optimistic Market Conditions**
   - CHF 1M property, 30% down payment
   - 1.5% / 2.0% mortgage rates
   - 6% investment returns (renter)
   - 3% housing appreciation
   - 2.5% rent increases

3. **Scenario 3: Higher Interest Rate Environment**
   - CHF 1.76M property, 35% down payment
   - 2.0% / 2.5% mortgage rates
   - 5% investment returns (renter)
   - 1.5% housing appreciation (slower market)
   - 3% rent increases (market tightening)

## Understanding Swiss Mortgages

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

### Buying Scenario Calculations

The buying scenario models homeownership where **all capital goes into the property** (no separate investments):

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

**Net Wealth** (property equity - what you actually own)
```
Net Wealth = Property Value - Outstanding First Mortgage - Outstanding Second Mortgage
```

**Important**: Buyer has NO separate investment portfolio. All wealth is in property equity.

### Renting Scenario Calculations

The renting scenario models a renter who **invests the down payment and cost savings** in financial assets:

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

**Cost Difference** (how much renter saves or pays extra)
```
Cost Difference(year) = Buyer Annual Cost(year) - Annual Rent(year)
```
- If positive: Renter pays less, invests the savings
- If negative: Renter pays more (this reduces investment capacity)

**Investment Portfolio** (compounds annually with cost difference added)
```
Portfolio(year) = Portfolio(year-1) × (1 + investment_return_rate / 100) + Cost Difference(year)
```
where:
  - Portfolio(year=0) = Down Payment Amount (initial capital)
  - Cost Difference added each year (can be positive or negative)

**Net Wealth** (renter's wealth is only their investments)
```
Net Wealth = Investment Portfolio
```
No property asset, but also no mortgage debt.

**Key Insight**: Renter benefits when investment returns exceed property appreciation, or when rent is significantly lower than ownership costs.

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

**Note**: For renter, the cost difference (savings vs buyer) automatically flows into investments, not counted as additional "cost".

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

The script generates **four comprehensive plots** saved as a high-resolution PNG file (300 DPI):

### Plot 1: Cumulative Costs Over Time (Top Left)

**What it shows**: Total money spent (cash outflow) over 30 years

**Calculation**:
- **Buying line (blue)**: Down payment + sum of all mortgage interest, maintenance, and amortization payments
- **Renting line (pink)**: Sum of all rent payments

**How to interpret**:
- If buying line is LOWER: you've paid less money out-of-pocket by buying
- If renting line is LOWER: you've paid less money by renting
- The gap shows how much more/less you've spent
- Does NOT account for wealth accumulation (that's Plot 2)

**Important note**: Lower cumulative costs don't mean better financial outcome! You must consider net wealth (assets minus liabilities).

### Plot 2: Net Wealth Over Time (Top Right)

**What it shows**: Your actual wealth position (what you own minus what you owe)

**Calculation**:
- **Buying line (blue)**: Property Value - First Mortgage - Second Mortgage (property equity)
- **Renting line (pink)**: Investment Portfolio only

**How to interpret**:
- Higher line = better wealth position
- **This is the most important plot for financial comparison**
- Shows your net worth in each scenario
- Buyer: Wealth comes from property appreciation and paying down mortgage
- Renter: Wealth comes from investment portfolio growth
- The final value (year 30) shows which scenario leaves you financially better off

**Key insight**: This is what you'd have if you liquidated everything and paid off all debts. Pure apples-to-apples comparison.

### Plot 3: Wealth Advantage - Buying vs Renting (Bottom Left)

**What it shows**: Year-by-year wealth difference between scenarios

**Calculation**:
```
Wealth Advantage(year) = Net Wealth(buying, year) - Net Wealth(renting, year)
```

**How to interpret**:
- **Green bars** (positive): Buying is ahead by this amount in that year
- **Red bars** (negative): Renting is ahead by this amount in that year
- Height of bar = magnitude of advantage
- Zero line = break-even point

**Use cases**:
- Quickly see which scenario wins in each year
- Identify break-even year (when bars switch from red to green, or vice versa)
- Understand how the advantage changes over time
- See if buying becomes more advantageous in later years (common pattern)

### Plot 4: Asset and Liability Breakdown - Buyer vs Renter (Bottom Right)

**What it shows**: Detailed financial components comparing buyer's property equity vs renter's investments

**Lines shown**:
1. **Buyer: Property Value** (green, solid): How much the property is worth
   - Grows with housing appreciation rate
   - This is the buyer's main asset

2. **Buyer: First Mortgage (debt)** (red, dashed): Outstanding balance on first mortgage
   - FLAT LINE in Swiss system (no mandatory amortization)
   - Remains constant unless voluntarily paid down
   - This is debt that must be subtracted from property value

3. **Buyer: Second Mortgage (debt)** (orange, dashed): Outstanding balance on second mortgage
   - Decreases linearly over 15 years (mandatory amortization)
   - Reaches zero at year 15
   - This is debt that reduces over time

4. **Renter: Investment Portfolio** (blue, solid): Renter's investment account
   - Grows through compound returns at investment_return_rate
   - Includes initial down payment + cost savings over time
   - This is the renter's total wealth

**How to interpret**:
- **Buyer's Net Equity** = Property Value - First Mortgage - Second Mortgage
  - Gap between green line and red/orange lines = actual equity owned
- **Renter's Net Wealth** = Investment Portfolio (blue line)
  - No debt to subtract, so blue line = total wealth
- After year 15: buyer only has first mortgage remaining (second is paid off)
- Compare the gap (buyer's equity) vs blue line (renter's portfolio) to see wealth comparison

**Key insights**:
- Buyer: Property value grows steadily, but large constant debt (first mortgage) reduces equity
- Buyer: Second mortgage disappears after 15 years, increasing equity
- Renter: Smooth portfolio growth through compound returns without debt drag
- The crossover points show when one strategy overtakes the other
- Final values at year 30 determine which strategy built more wealth

### Quick Reference: What to Look At

When analyzing your results, focus on these key points:

1. **Check Plot 2 (Net Wealth) FIRST**
   - This tells you which scenario is financially better
   - Look at the final values (year 30)
   - Higher line = winner

2. **Look at Plot 3 (Wealth Advantage) for timing**
   - Green bars = buying is winning
   - Red bars = renting is winning
   - Find the crossover point (break-even year)

3. **Review Plot 1 (Cumulative Costs) for cash flow**
   - Shows how much money you'll spend
   - Important for budgeting, but don't use alone for decisions
   - Lower costs don't always mean better wealth outcome

4. **Study Plot 4 (Breakdown) to understand the mechanics**
   - Buyer: See how property equity builds (gap between property value and mortgages)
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

3. **After 30 Years - Buying Scenario**
   - Total costs paid: All money spent over 30 years
   - Net wealth: Your final net worth
   - Property value: What your home is worth
   - Investment portfolio: Your savings/investments
   - Remaining mortgages: Outstanding debt

4. **After 30 Years - Renting Scenario**
   - Total costs paid: All rent paid over 30 years
   - Net wealth: Your final net worth
   - Investment portfolio: All your wealth (no property)

5. **Final Verdict**
   - Which scenario leaves you wealthier
   - By how much (in CHF)
   - Break-even year (if applicable): when the scenarios cross over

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

### Break-Even Analysis

The **break-even year** is when buying and renting scenarios have equal net wealth. This tells you:
- How long you need to stay to make buying worthwhile
- Your commitment timeline
- Risk if you need to move early

**Example**: "Break-even year: 18" means:
- Years 1-17: Renting leaves you wealthier
- Year 18: Both scenarios equal
- Years 19-30: Buying leaves you wealthier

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

---------------------------------AFTER 30 YEARS---------------------------------

Buying Scenario:
  Total Costs Paid: CHF 1,173,794
  Net Wealth (Property Equity): CHF 1,144,695
  Property Value: CHF 1,811,362
  Remaining 1st Mortgage: CHF 666,667
  Remaining 2nd Mortgage: CHF 0

Renting Scenario:
  Total Costs Paid: CHF 973,634
  Net Wealth: CHF 798,862
  Investment Portfolio: CHF 798,862

----------------------------------FINAL VERDICT---------------------------------
Buying is better by: CHF 345,833
Buying is advantageous from year 1
================================================================================
```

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

- Python >= 3.11
- numpy >= 1.24.0
- matplotlib >= 3.7.0

## License

This is a tool for educational and analytical purposes. Consult with a financial advisor for personal financial decisions.

## Contributing

Feel free to enhance the model with additional Swiss-specific considerations such as:
- Cantonal tax variations
- Imputed rental value (Eigenmietwert)
- Variable interest rate scenarios
- Renovation costs over time

