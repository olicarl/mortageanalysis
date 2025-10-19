"""
Swiss Mortgage vs Rent Analysis Tool

This script compares the financial outcomes of renting vs buying a home in Switzerland
over a 30-year period, following Swiss mortgage regulations and characteristics.
"""

import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class MortgageInputs:
    """Input parameters for the mortgage vs rent analysis"""
    property_value: float  # Total value of the property
    annual_rent: float  # Annual rent cost (initial year)
    down_payment_percent: float  # Percentage of property value as down payment (min 20% in Switzerland)
    interest_rate_first_mortgage: float  # Interest rate for first mortgage (up to 2/3 of property value)
    interest_rate_second_mortgage: float  # Interest rate for second mortgage (from 2/3 to 80% of property value)
    investment_return_rate: float  # Expected return on investments for renter (e.g., ETFs)
    housing_appreciation_rate: float  # Annual appreciation rate of property value
    annual_rent_increase_rate: float  # Annual rent increase rate (can differ from property appreciation)
    maintenance_cost_percent: float = 0.01  # Annual maintenance cost as % of property value (typically 1% in CH)
    years: int = 30  # Analysis period


class SwissMortgageAnalysis:
    """
    Analyzes and compares renting vs buying scenarios in Switzerland.
    
    Swiss Mortgage Characteristics:
    - Minimum 20% down payment required
    - First mortgage: up to 66.67% (2/3) of property value, typically not amortized
    - Second mortgage: from 66.67% to 80% of property value, must be amortized within 15 years
    - Maintenance costs: approximately 1% of property value annually
    
    Comparison Approach:
    - Buyer: Invests all money in property (down payment + amortization), wealth = property equity
    - Renter: Invests down payment amount + cost savings in financial assets at investment_return_rate
    - Cost savings = (buyer's annual costs - rent), invested each year
    """
    
    def __init__(self, inputs: MortgageInputs):
        self.inputs = inputs
        self.validate_inputs()
        
    def validate_inputs(self):
        """Validate that inputs meet Swiss mortgage requirements"""
        if self.inputs.down_payment_percent < 20:
            raise ValueError("Down payment must be at least 20% in Switzerland")
        if self.inputs.down_payment_percent > 100:
            raise ValueError("Down payment cannot exceed 100%")
            
    def calculate_mortgage_structure(self) -> Tuple[float, float, float]:
        """
        Calculate the mortgage structure following Swiss regulations.
        
        Returns:
            Tuple of (down_payment, first_mortgage, second_mortgage)
        """
        down_payment = self.inputs.property_value * (self.inputs.down_payment_percent / 100)
        
        # First mortgage: up to 66.67% (2/3) of property value
        first_mortgage_limit = self.inputs.property_value * (2/3)
        
        # Loan amount is property value minus down payment
        total_loan = self.inputs.property_value - down_payment
        
        # Calculate first and second mortgage
        if total_loan <= first_mortgage_limit:
            first_mortgage = total_loan
            second_mortgage = 0
        else:
            first_mortgage = first_mortgage_limit
            second_mortgage = total_loan - first_mortgage_limit
            
        return down_payment, first_mortgage, second_mortgage
    
    def calculate_buying_scenario(self) -> Tuple[np.ndarray, np.ndarray, dict]:
        """
        Calculate year-by-year costs and wealth for buying scenario.
        
        Buyer puts all money into the property (down payment + amortization).
        No separate investment portfolio.
        
        Returns:
            Tuple of (cumulative_costs, net_wealth, details, annual_costs_array)
        """
        years = self.inputs.years
        down_payment, first_mortgage, second_mortgage = self.calculate_mortgage_structure()
        
        # Arrays to track values over time
        cumulative_costs = np.zeros(years)
        property_values = np.zeros(years)
        outstanding_first_mortgage = np.zeros(years)
        outstanding_second_mortgage = np.zeros(years)
        annual_costs_array = np.zeros(years)  # Track annual costs for renter comparison
        
        # Initial values
        current_property_value = self.inputs.property_value
        current_first_mortgage = first_mortgage
        current_second_mortgage = second_mortgage
        total_costs = down_payment  # Initial cost is the down payment
        
        # Second mortgage amortization period (max 15 years in Switzerland)
        amortization_years = min(15, years)
        annual_second_mortgage_payment = second_mortgage / amortization_years if second_mortgage > 0 else 0
        
        for year in range(years):
            # Property appreciation
            current_property_value *= (1 + self.inputs.housing_appreciation_rate / 100)
            property_values[year] = current_property_value
            
            # Interest payments
            first_mortgage_interest = current_first_mortgage * (self.inputs.interest_rate_first_mortgage / 100)
            second_mortgage_interest = current_second_mortgage * (self.inputs.interest_rate_second_mortgage / 100)
            
            # Maintenance costs
            maintenance_cost = current_property_value * self.inputs.maintenance_cost_percent
            
            # Amortization of second mortgage (for first 15 years)
            if year < amortization_years and current_second_mortgage > 0:
                amortization_payment = annual_second_mortgage_payment
                current_second_mortgage = max(0, current_second_mortgage - amortization_payment)
            else:
                amortization_payment = 0
            
            # Total annual cost for home ownership
            annual_cost = (first_mortgage_interest + second_mortgage_interest + 
                          maintenance_cost + amortization_payment)
            
            total_costs += annual_cost
            cumulative_costs[year] = total_costs
            annual_costs_array[year] = annual_cost
            
            # Track mortgage balances
            outstanding_first_mortgage[year] = current_first_mortgage
            outstanding_second_mortgage[year] = current_second_mortgage
        
        # Calculate net wealth: property value - outstanding mortgages (buyer has no separate investments)
        net_wealth = property_values - outstanding_first_mortgage - outstanding_second_mortgage
        
        details = {
            'property_values': property_values,
            'outstanding_first_mortgage': outstanding_first_mortgage,
            'outstanding_second_mortgage': outstanding_second_mortgage,
            'annual_costs': annual_costs_array,
            'down_payment': down_payment,
            'initial_first_mortgage': first_mortgage,
            'initial_second_mortgage': second_mortgage
        }
        
        return cumulative_costs, net_wealth, details
    
    def calculate_renting_scenario(self, buyer_annual_costs: np.ndarray) -> Tuple[np.ndarray, np.ndarray, dict]:
        """
        Calculate year-by-year costs and wealth for renting scenario.
        
        Renter invests the down payment and any cost savings (difference between 
        what buyer pays and rent) at the investment_return_rate.
        
        Args:
            buyer_annual_costs: Array of annual costs for the buyer scenario
        
        Returns:
            Tuple of (cumulative_costs, net_wealth, details)
        """
        years = self.inputs.years
        down_payment, _, _ = self.calculate_mortgage_structure()
        
        cumulative_costs = np.zeros(years)
        investment_portfolio = np.zeros(years)
        annual_investments = np.zeros(years)  # Track what gets invested each year
        
        # Start with down payment amount invested (money that would have been used for down payment)
        current_investments = down_payment
        total_costs = 0
        
        # Rent starts at initial value and increases with annual_rent_increase_rate
        current_rent = self.inputs.annual_rent
        
        for year in range(years):
            # Rent payment
            total_costs += current_rent
            cumulative_costs[year] = total_costs
            
            # Cost difference: if buyer pays more, renter can invest this difference
            # If renter pays more (rent > buyer cost), this will be negative
            cost_difference = buyer_annual_costs[year] - current_rent
            annual_investments[year] = cost_difference
            
            # Investment growth: portfolio grows by return rate, plus we add the cost difference
            current_investments = current_investments * (1 + self.inputs.investment_return_rate / 100) + cost_difference
            investment_portfolio[year] = current_investments
            
            # Rent increases at specified annual rate
            current_rent *= (1 + self.inputs.annual_rent_increase_rate / 100)
        
        # Net wealth is just the investment portfolio for renters
        net_wealth = investment_portfolio
        
        details = {
            'investment_portfolio': investment_portfolio,
            'annual_investments': annual_investments
        }
        
        return cumulative_costs, net_wealth, details
    
    def plot_comparison(self, output_filename: str = "mortgage_analysis.png"):
        """Generate comprehensive comparison plots and save to file"""
        # Calculate both scenarios
        buy_costs, buy_wealth, buy_details = self.calculate_buying_scenario()
        rent_costs, rent_wealth, rent_details = self.calculate_renting_scenario(buy_details['annual_costs'])
        
        years_array = np.arange(1, self.inputs.years + 1)
        
        # Create figure with subplots
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Swiss Mortgage Analysis: Renting vs Buying Over 30 Years', 
                    fontsize=16, fontweight='bold')
        
        # Plot 1: Cumulative Costs
        ax1 = axes[0, 0]
        ax1.plot(years_array, buy_costs / 1000, label='Buying', linewidth=2, color='#2E86AB')
        ax1.plot(years_array, rent_costs / 1000, label='Renting', linewidth=2, color='#A23B72')
        ax1.set_xlabel('Years', fontsize=11)
        ax1.set_ylabel('Cumulative Costs (CHF 1000s)', fontsize=11)
        ax1.set_title('Cumulative Costs Over Time', fontsize=12, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Net Wealth
        ax2 = axes[0, 1]
        ax2.plot(years_array, buy_wealth / 1000, label='Buying', linewidth=2, color='#2E86AB')
        ax2.plot(years_array, rent_wealth / 1000, label='Renting', linewidth=2, color='#A23B72')
        ax2.set_xlabel('Years', fontsize=11)
        ax2.set_ylabel('Net Wealth (CHF 1000s)', fontsize=11)
        ax2.set_title('Net Wealth Over Time', fontsize=12, fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Wealth Difference (Buying - Renting)
        ax3 = axes[1, 0]
        wealth_difference = (buy_wealth - rent_wealth) / 1000
        colors = ['#27AE60' if x >= 0 else '#E74C3C' for x in wealth_difference]
        ax3.bar(years_array, wealth_difference, color=colors, alpha=0.7)
        ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
        ax3.set_xlabel('Years', fontsize=11)
        ax3.set_ylabel('Wealth Difference (CHF 1000s)', fontsize=11)
        ax3.set_title('Wealth Advantage: Buying vs Renting\n(Positive = Buying Better)', 
                     fontsize=12, fontweight='bold')
        ax3.grid(True, alpha=0.3, axis='y')
        
        # Plot 4: Asset and Liability Breakdown (Both Scenarios)
        ax4 = axes[1, 1]
        ax4.plot(years_array, buy_details['property_values'] / 1000, 
                label='Buyer: Property Value', linewidth=2, color='#27AE60')
        ax4.plot(years_array, buy_details['outstanding_first_mortgage'] / 1000, 
                label='Buyer: 1st Mortgage (debt)', linewidth=2, color='#E74C3C', linestyle='--')
        ax4.plot(years_array, buy_details['outstanding_second_mortgage'] / 1000, 
                label='Buyer: 2nd Mortgage (debt)', linewidth=2, color='#F39C12', linestyle='--')
        ax4.plot(years_array, rent_details['investment_portfolio'] / 1000, 
                label='Renter: Investment Portfolio', linewidth=2, color='#3498DB')
        ax4.set_xlabel('Years', fontsize=11)
        ax4.set_ylabel('Value (CHF 1000s)', fontsize=11)
        ax4.set_title('Asset and Liability Breakdown: Buyer vs Renter', 
                     fontsize=12, fontweight='bold')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Save the figure
        plt.savefig(output_filename, dpi=300, bbox_inches='tight')
        print(f"\n✓ Plot saved to: {output_filename}")
        plt.close(fig)
        
        # Print summary statistics
        self._print_summary(buy_costs, buy_wealth, rent_costs, rent_wealth, 
                           buy_details, rent_details)
    
    def _print_summary(self, buy_costs, buy_wealth, rent_costs, rent_wealth, 
                      buy_details, rent_details):
        """Print summary statistics"""
        print("\n" + "="*80)
        print("SWISS MORTGAGE ANALYSIS SUMMARY")
        print("="*80)
        
        print(f"\nProperty Value: CHF {self.inputs.property_value:,.0f}")
        print(f"Down Payment: CHF {buy_details['down_payment']:,.0f} "
              f"({self.inputs.down_payment_percent}%)")
        print(f"First Mortgage: CHF {buy_details['initial_first_mortgage']:,.0f}")
        print(f"Second Mortgage: CHF {buy_details['initial_second_mortgage']:,.0f}")
        print(f"Annual Rent: CHF {self.inputs.annual_rent:,.0f}")
        
        print(f"\n{'RATES AND ASSUMPTIONS':-^80}")
        print(f"First Mortgage Rate: {self.inputs.interest_rate_first_mortgage:.2f}%")
        print(f"Second Mortgage Rate: {self.inputs.interest_rate_second_mortgage:.2f}%")
        print(f"Investment Return Rate (Renter): {self.inputs.investment_return_rate:.2f}%")
        print(f"Housing Appreciation Rate: {self.inputs.housing_appreciation_rate:.2f}%")
        print(f"Annual Rent Increase Rate: {self.inputs.annual_rent_increase_rate:.2f}%")
        
        print(f"\n{'AFTER 30 YEARS':-^80}")
        print(f"\nBuying Scenario:")
        print(f"  Total Costs Paid: CHF {buy_costs[-1]:,.0f}")
        print(f"  Net Wealth (Property Equity): CHF {buy_wealth[-1]:,.0f}")
        print(f"  Property Value: CHF {buy_details['property_values'][-1]:,.0f}")
        print(f"  Remaining 1st Mortgage: CHF {buy_details['outstanding_first_mortgage'][-1]:,.0f}")
        print(f"  Remaining 2nd Mortgage: CHF {buy_details['outstanding_second_mortgage'][-1]:,.0f}")
        
        print(f"\nRenting Scenario:")
        print(f"  Total Costs Paid: CHF {rent_costs[-1]:,.0f}")
        print(f"  Net Wealth: CHF {rent_wealth[-1]:,.0f}")
        print(f"  Investment Portfolio: CHF {rent_details['investment_portfolio'][-1]:,.0f}")
        
        wealth_diff = buy_wealth[-1] - rent_wealth[-1]
        print(f"\n{'FINAL VERDICT':-^80}")
        if wealth_diff > 0:
            print(f"Buying is better by: CHF {wealth_diff:,.0f}")
        else:
            print(f"Renting is better by: CHF {abs(wealth_diff):,.0f}")
        
        # Break-even analysis
        if buy_wealth[0] < rent_wealth[0] and buy_wealth[-1] > rent_wealth[-1]:
            # Find break-even year
            for year in range(len(buy_wealth)):
                if buy_wealth[year] >= rent_wealth[year]:
                    print(f"Break-even year: {year + 1}")
                    break
        elif buy_wealth[0] > rent_wealth[0]:
            print("Buying is advantageous from year 1")
        else:
            print("Renting remains advantageous throughout the 30-year period")
        
        print("="*80 + "\n")


def run_scenario(scenario_name: str, inputs: MortgageInputs, output_filename: str = None):
    """Run a single scenario analysis"""
    print(f"\nRunning scenario: {scenario_name}")
    print("-" * 80)
    
    # Generate filename from scenario name if not provided
    if output_filename is None:
        output_filename = scenario_name.lower().replace(" ", "_") + ".png"
    
    analysis = SwissMortgageAnalysis(inputs)
    analysis.plot_comparison(output_filename)


def main():
    """
    Main function demonstrating various scenarios for Swiss mortgage analysis.
    
    Modify the parameters below to run different scenarios.
    """
    
    # Scenario 1: Conservative Investment Returns
    scenario_1 = MortgageInputs(
        property_value=1_760_000,  # CHF 1.76 million property
        annual_rent=42_000,  # CHF 3,500 per month
        down_payment_percent=35,  # 35% down payment
        interest_rate_first_mortgage=2.0,  # 2.0% for first mortgage
        interest_rate_second_mortgage=2.5,  # 2.5% for second mortgage (typically higher)
        investment_return_rate=6.0,  # 4% annual return on investments (for renter)
        housing_appreciation_rate=4.57,  # 4.57% annual property appreciation
        annual_rent_increase_rate=1.6,  # 2% annual rent increase
    )
    
    # Scenario 2: Optimistic Market Conditions
    scenario_2 = MortgageInputs(
        property_value=1_000_000,
        annual_rent=24_000,
        down_payment_percent=30,  # Higher down payment
        interest_rate_first_mortgage=1.5,  # Lower interest rates
        interest_rate_second_mortgage=2.0,
        investment_return_rate=6.0,  # Higher investment returns (for renter)
        housing_appreciation_rate=3.0,  # Higher appreciation
        annual_rent_increase_rate=2.5,  # 2.5% annual rent increase
    )
    
    # Scenario 3: Higher Interest Rate Environment
    scenario_3 = MortgageInputs(
        property_value=1_760_000,
        annual_rent=42_000,
        down_payment_percent=35,
        interest_rate_first_mortgage=2.0,  # Mortgage rates
        interest_rate_second_mortgage=2.5,
        investment_return_rate=5.0,  # Investment returns (for renter)
        housing_appreciation_rate=1.5,  # Lower appreciation
        annual_rent_increase_rate=3.0,  # Higher rent increase (regulated market loosening)
    )
    
    # Run scenarios (comment out scenarios you don't want to run)
    print("\n" + "="*80)
    print("SWISS MORTGAGE VS RENT ANALYSIS")
    print("="*80)
    
    # Run Scenario 1
    run_scenario("Conservative Investment Returns", scenario_1)
    
    # Uncomment to run additional scenarios:
    # run_scenario("Optimistic Market Conditions", scenario_2)
    # run_scenario("Higher Interest Rate Environment", scenario_3)
    
    print("\n✓ Analysis complete!")
    print("\nTo run different scenarios, modify the parameters in main() function")
    print("or create your own MortgageInputs configuration.\n")


if __name__ == "__main__":
    main()
