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
    monthly_cost_of_living: float = 0  # Monthly cost of living for family (optional, set to 0 to disable)
    maintenance_cost_percent: float = 0.01  # Annual maintenance cost as % of property value (typically 1% in CH)
    affordability_ratio: float = 0.33  # Max housing costs as % of income (typically 33% in CH)
    imputed_interest_rate: float = 5.0  # Interest rate used for affordability calculation (stress test, typically 5%)
    extra_payment_ratio: float = 0.33  # Ratio of surplus income used for extra mortgage payments (default 1/3)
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
    
    def calculate_required_income(self) -> Tuple[float, float, dict]:
        """
        Calculate the minimum required household income based on Swiss affordability rules.
        
        Swiss banks typically require:
        - Annual housing costs ≤ 33-35% of gross household income
        - Use imputed interest rate (typically 5%) for stress testing, not actual rates
        - Housing costs = Imputed Interest + Maintenance + Amortization
        
        Returns:
            Tuple of (required_income, annual_housing_costs, details)
        """
        down_payment, first_mortgage, second_mortgage = self.calculate_mortgage_structure()
        total_mortgage = first_mortgage + second_mortgage
        
        # Calculate annual housing costs using IMPUTED interest rate (stress test)
        imputed_interest = total_mortgage * (self.inputs.imputed_interest_rate / 100)
        
        # Maintenance costs (on property value)
        maintenance = self.inputs.property_value * self.inputs.maintenance_cost_percent
        
        # Amortization (second mortgage over 15 years)
        amortization_years = min(15, self.inputs.years)
        amortization = second_mortgage / amortization_years if second_mortgage > 0 else 0
        
        # Total annual housing costs for affordability calculation
        annual_housing_costs = imputed_interest + maintenance + amortization
        
        # Required income based on affordability ratio
        required_income = annual_housing_costs / self.inputs.affordability_ratio
        
        details = {
            'total_mortgage': total_mortgage,
            'imputed_interest': imputed_interest,
            'maintenance': maintenance,
            'amortization': amortization,
            'annual_housing_costs': annual_housing_costs,
            'affordability_ratio_percent': self.inputs.affordability_ratio * 100
        }
        
        return required_income, annual_housing_costs, details
    
    def calculate_buying_scenario(self, with_extra_payments: bool = False) -> Tuple[np.ndarray, np.ndarray, dict]:
        """
        Calculate year-by-year costs and wealth for buying scenario.
        
        Buyer puts all money into the property (down payment + amortization).
        Optionally includes extra payments from surplus income.
        
        Args:
            with_extra_payments: If True, uses surplus income for accelerated payback
        
        Returns:
            Tuple of (cumulative_costs, net_wealth, details)
        """
        years = self.inputs.years
        down_payment, first_mortgage, second_mortgage = self.calculate_mortgage_structure()
        
        # Calculate extra payment amount if enabled
        extra_payment_per_year = 0
        if with_extra_payments and self.inputs.monthly_cost_of_living > 0:
            required_income, _, _ = self.calculate_required_income()
            annual_cost_of_living = self.inputs.monthly_cost_of_living * 12
            
            # Calculate first year housing costs for surplus calculation
            first_year_housing = (
                first_mortgage * (self.inputs.interest_rate_first_mortgage / 100) +
                second_mortgage * (self.inputs.interest_rate_second_mortgage / 100) +
                self.inputs.property_value * self.inputs.maintenance_cost_percent +
                (second_mortgage / min(15, years) if second_mortgage > 0 else 0)
            )
            
            # Surplus = Income - Cost of Living - Housing Costs
            surplus = required_income - annual_cost_of_living - first_year_housing
            if surplus > 0:
                extra_payment_per_year = surplus * self.inputs.extra_payment_ratio
        
        # Arrays to track values over time
        cumulative_costs = np.zeros(years)
        property_values = np.zeros(years)
        outstanding_first_mortgage = np.zeros(years)
        outstanding_second_mortgage = np.zeros(years)
        annual_costs_array = np.zeros(years)
        extra_payments_array = np.zeros(years)
        
        # Initial values
        current_property_value = self.inputs.property_value
        current_first_mortgage = first_mortgage
        current_second_mortgage = second_mortgage
        total_costs = down_payment
        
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
            
            # Mandatory amortization of second mortgage (for first 15 years)
            if year < amortization_years and current_second_mortgage > 0:
                amortization_payment = annual_second_mortgage_payment
                current_second_mortgage = max(0, current_second_mortgage - amortization_payment)
            else:
                amortization_payment = 0
            
            # Extra voluntary payment (goes to first mortgage after second is paid)
            extra_payment = 0
            if with_extra_payments and extra_payment_per_year > 0:
                if current_second_mortgage > 0:
                    # Pay down second mortgage first
                    extra_payment = min(extra_payment_per_year, current_second_mortgage)
                    current_second_mortgage -= extra_payment
                elif current_first_mortgage > 0:
                    # Then pay down first mortgage
                    extra_payment = min(extra_payment_per_year, current_first_mortgage)
                    current_first_mortgage -= extra_payment
            
            extra_payments_array[year] = extra_payment
            
            # Total annual cost for home ownership
            annual_cost = (first_mortgage_interest + second_mortgage_interest + 
                          maintenance_cost + amortization_payment + extra_payment)
            
            total_costs += annual_cost
            cumulative_costs[year] = total_costs
            annual_costs_array[year] = annual_cost
            
            # Track mortgage balances
            outstanding_first_mortgage[year] = current_first_mortgage
            outstanding_second_mortgage[year] = current_second_mortgage
        
        # Calculate net wealth: property value - outstanding mortgages
        net_wealth = property_values - outstanding_first_mortgage - outstanding_second_mortgage
        
        details = {
            'property_values': property_values,
            'outstanding_first_mortgage': outstanding_first_mortgage,
            'outstanding_second_mortgage': outstanding_second_mortgage,
            'annual_costs': annual_costs_array,
            'extra_payments': extra_payments_array,
            'total_extra_payments': np.sum(extra_payments_array),
            'down_payment': down_payment,
            'initial_first_mortgage': first_mortgage,
            'initial_second_mortgage': second_mortgage
        }
        
        return cumulative_costs, net_wealth, details
    
    def calculate_renting_scenario(self, buyer_annual_costs: np.ndarray = None) -> Tuple[np.ndarray, np.ndarray, dict]:
        """
        Calculate year-by-year costs and wealth for renting scenario.
        
        Renter invests the down payment plus surplus income (Income - Living Costs - Rent)
        at the investment_return_rate. Uses the same household income and investment ratio
        as the buying scenario for fair comparison.
        
        Args:
            buyer_annual_costs: Not used in current implementation (kept for compatibility)
        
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
        
        # Calculate annual investment amount from surplus income
        annual_investment_from_surplus = 0
        if self.inputs.monthly_cost_of_living > 0:
            required_income, _, _ = self.calculate_required_income()
            annual_cost_of_living = self.inputs.monthly_cost_of_living * 12
            annual_rent = self.inputs.annual_rent
            
            # Surplus = Income - Cost of Living - Rent
            surplus = required_income - annual_cost_of_living - annual_rent
            if surplus > 0:
                # Use the same ratio as buying scenario for investments
                annual_investment_from_surplus = surplus * self.inputs.extra_payment_ratio
        
        # Rent starts at initial value and increases with annual_rent_increase_rate
        current_rent = self.inputs.annual_rent
        
        for year in range(years):
            # Rent payment
            total_costs += current_rent
            cumulative_costs[year] = total_costs
            
            # Annual investment from surplus income
            annual_investments[year] = annual_investment_from_surplus
            
            # Investment growth: portfolio grows by return rate, plus we add the annual investment
            current_investments = (current_investments * (1 + self.inputs.investment_return_rate / 100) + 
                                  annual_investment_from_surplus)
            investment_portfolio[year] = current_investments
            
            # Rent increases at specified annual rate
            current_rent *= (1 + self.inputs.annual_rent_increase_rate / 100)
        
        # Net wealth is just the investment portfolio for renters
        net_wealth = investment_portfolio
        
        details = {
            'investment_portfolio': investment_portfolio,
            'annual_investments': annual_investments,
            'total_investments': np.sum(annual_investments) + down_payment
        }
        
        return cumulative_costs, net_wealth, details
    
    def plot_comparison(self, output_filename: str = "mortgage_analysis.png"):
        """Generate comprehensive comparison plots and save to file"""
        # Calculate all scenarios
        buy_costs, buy_wealth, buy_details = self.calculate_buying_scenario(with_extra_payments=False)
        
        # Check if we should calculate scenario with extra payments
        include_extra_payments = self.inputs.monthly_cost_of_living > 0
        if include_extra_payments:
            buy_extra_costs, buy_extra_wealth, buy_extra_details = self.calculate_buying_scenario(with_extra_payments=True)
        
        # Calculate renting scenario (no longer needs buyer's annual costs)
        rent_costs, rent_wealth, rent_details = self.calculate_renting_scenario()
        
        years_array = np.arange(1, self.inputs.years + 1)
        
        # Create figure with subplots (add extra subplot for ROI comparison)
        fig = plt.figure(figsize=(18, 14))
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        ax1 = fig.add_subplot(gs[0, 0])  # Top left
        ax2 = fig.add_subplot(gs[0, 1])  # Top middle
        ax_roi = fig.add_subplot(gs[0, 2])  # Top right - NEW ROI chart
        ax3 = fig.add_subplot(gs[1, :])  # Middle row spanning all columns
        ax4 = fig.add_subplot(gs[2, :])  # Bottom row spanning all columns
        
        fig.suptitle('Swiss Mortgage Analysis: Renting vs Buying Over 30 Years', 
                    fontsize=16, fontweight='bold')
        
        # Plot 1: Cumulative Costs
        ax1.plot(years_array, buy_costs / 1000, label='Buying (no extra)', linewidth=2, color='#2E86AB')
        if include_extra_payments:
            ax1.plot(years_array, buy_extra_costs / 1000, label='Buying (with extra payments)', 
                    linewidth=2, color='#1E5A78', linestyle='--')
        ax1.plot(years_array, rent_costs / 1000, label='Renting', linewidth=2, color='#A23B72')
        ax1.set_xlabel('Years', fontsize=10)
        ax1.set_ylabel('Cumulative Costs (CHF 1000s)', fontsize=10)
        ax1.set_title('Cumulative Costs Over Time', fontsize=11, fontweight='bold')
        ax1.legend(fontsize=9)
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Net Wealth
        ax2.plot(years_array, buy_wealth / 1000, label='Buying (no extra)', linewidth=2, color='#2E86AB')
        if include_extra_payments:
            ax2.plot(years_array, buy_extra_wealth / 1000, label='Buying (with extra payments)', 
                    linewidth=2, color='#1E5A78', linestyle='--')
        ax2.plot(years_array, rent_wealth / 1000, label='Renting', linewidth=2, color='#A23B72')
        ax2.set_xlabel('Years', fontsize=10)
        ax2.set_ylabel('Net Wealth (CHF 1000s)', fontsize=10)
        ax2.set_title('Net Wealth Over Time', fontsize=11, fontweight='bold')
        ax2.legend(fontsize=9)
        ax2.grid(True, alpha=0.3)
        
        # Plot ROI: Return on Investment Comparison
        roi_buy_no_extra = buy_wealth[-1] / buy_costs[-1] if buy_costs[-1] > 0 else 0
        roi_rent = rent_wealth[-1] / rent_costs[-1] if rent_costs[-1] > 0 else 0
        
        if include_extra_payments:
            roi_buy_extra = buy_extra_wealth[-1] / buy_extra_costs[-1] if buy_extra_costs[-1] > 0 else 0
            strategies = ['Buy\n(no extra)', 'Buy\n(with extra)', 'Rent']
            roi_values = [roi_buy_no_extra, roi_buy_extra, roi_rent]
            colors = ['#2E86AB', '#1E5A78', '#A23B72']
        else:
            strategies = ['Buy', 'Rent']
            roi_values = [roi_buy_no_extra, roi_rent]
            colors = ['#2E86AB', '#A23B72']
        
        bars = ax_roi.bar(strategies, roi_values, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
        ax_roi.set_ylabel('CHF Wealth per CHF Spent', fontsize=10)
        ax_roi.set_title('Return on Investment\n(Efficiency Comparison)', fontsize=11, fontweight='bold')
        ax_roi.grid(True, alpha=0.3, axis='y')
        
        # Add value labels on bars
        for bar, value in zip(bars, roi_values):
            height = bar.get_height()
            ax_roi.text(bar.get_x() + bar.get_width()/2., height,
                       f'CHF {value:.2f}',
                       ha='center', va='bottom', fontsize=9, fontweight='bold')
        
        # Add horizontal line at 1.0 (break-even)
        ax_roi.axhline(y=1.0, color='red', linestyle='--', linewidth=1, alpha=0.7, label='Break-even')
        ax_roi.legend(fontsize=8)
        
        # Plot 3: Wealth Difference (Buying - Renting)
        if include_extra_payments:
            # Show both buying scenarios vs renting
            width = 0.35
            x = years_array
            diff_no_extra = (buy_wealth - rent_wealth) / 1000
            diff_with_extra = (buy_extra_wealth - rent_wealth) / 1000
            
            ax3.bar(x - width/2, diff_no_extra, width, label='Buy (no extra) vs Rent', 
                   color=['#27AE60' if v >= 0 else '#E74C3C' for v in diff_no_extra], alpha=0.7)
            ax3.bar(x + width/2, diff_with_extra, width, label='Buy (with extra) vs Rent',
                   color=['#1E7A44' if v >= 0 else '#C0392B' for v in diff_with_extra], alpha=0.7)
            ax3.legend()
        else:
            wealth_difference = (buy_wealth - rent_wealth) / 1000
            colors = ['#27AE60' if x >= 0 else '#E74C3C' for x in wealth_difference]
            ax3.bar(years_array, wealth_difference, color=colors, alpha=0.7)
        
        ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
        ax3.set_xlabel('Years', fontsize=11)
        ax3.set_ylabel('Wealth Difference (CHF 1000s)', fontsize=11)
        ax3.set_title('Wealth Advantage: Buying vs Renting\n(Positive = Buying Better)', 
                     fontsize=12, fontweight='bold')
        ax3.grid(True, alpha=0.3, axis='y')
        
        # Plot 4: Mortgage Paydown Comparison
        ax4.plot(years_array, buy_details['outstanding_first_mortgage'] / 1000, 
                label='1st Mortgage (no extra)', linewidth=2, color='#E74C3C', linestyle='-')
        if include_extra_payments:
            ax4.plot(years_array, buy_extra_details['outstanding_first_mortgage'] / 1000, 
                    label='1st Mortgage (with extra)', linewidth=2, color='#C0392B', linestyle='--')
        ax4.plot(years_array, buy_details['outstanding_second_mortgage'] / 1000, 
                label='2nd Mortgage', linewidth=2, color='#F39C12', linestyle='-')
        ax4.set_xlabel('Years', fontsize=11)
        ax4.set_ylabel('Outstanding Debt (CHF 1000s)', fontsize=11)
        ax4.set_title('Mortgage Paydown Over Time', fontsize=12, fontweight='bold')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Save the figure
        plt.savefig(output_filename, dpi=300, bbox_inches='tight')
        print(f"\n✓ Plot saved to: {output_filename}")
        plt.close(fig)
        
        # Print summary statistics
        if include_extra_payments:
            self._print_summary(buy_costs, buy_wealth, rent_costs, rent_wealth, 
                               buy_details, rent_details,
                               buy_extra_costs, buy_extra_wealth, buy_extra_details)
        else:
            self._print_summary(buy_costs, buy_wealth, rent_costs, rent_wealth, 
                               buy_details, rent_details)
    
    def _print_summary(self, buy_costs, buy_wealth, rent_costs, rent_wealth, 
                      buy_details, rent_details,
                      buy_extra_costs=None, buy_extra_wealth=None, buy_extra_details=None):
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
        
        # Calculate and display required income
        required_income, housing_costs, income_details = self.calculate_required_income()
        print(f"\n{'AFFORDABILITY ANALYSIS':-^80}")
        print(f"Imputed Interest Rate (Stress Test): {self.inputs.imputed_interest_rate:.2f}%")
        print(f"Affordability Ratio: {income_details['affordability_ratio_percent']:.0f}% of gross income")
        print(f"\nAnnual Housing Costs (for affordability):")
        print(f"  Imputed Interest ({self.inputs.imputed_interest_rate:.2f}%): CHF {income_details['imputed_interest']:,.0f}")
        print(f"  Maintenance (1%): CHF {income_details['maintenance']:,.0f}")
        print(f"  Amortization: CHF {income_details['amortization']:,.0f}")
        print(f"  Total: CHF {housing_costs:,.0f}")
        print(f"\n>>> REQUIRED MINIMUM GROSS HOUSEHOLD INCOME: CHF {required_income:,.0f} <<<")
        print(f"    (Monthly: CHF {required_income/12:,.0f})")
        
        # Display extra payment analysis if applicable
        if buy_extra_details is not None and self.inputs.monthly_cost_of_living > 0:
            annual_cost_of_living = self.inputs.monthly_cost_of_living * 12
            surplus = required_income - annual_cost_of_living - housing_costs
            extra_payment = surplus * self.inputs.extra_payment_ratio if surplus > 0 else 0
            
            print(f"\n{'EXTRA PAYMENT ANALYSIS':-^80}")
            print(f"Monthly Cost of Living: CHF {self.inputs.monthly_cost_of_living:,.0f}")
            print(f"Annual Cost of Living: CHF {annual_cost_of_living:,.0f}")
            print(f"Surplus (Income - Living - Housing): CHF {surplus:,.0f}")
            print(f"Extra Payment Ratio: {self.inputs.extra_payment_ratio:.0%}")
            print(f"Annual Extra Mortgage Payment: CHF {extra_payment:,.0f}")
            print(f"Total Extra Payments Over 30 Years: CHF {buy_extra_details['total_extra_payments']:,.0f}")
        
        print(f"\n{'AFTER 30 YEARS':-^80}")
        print(f"\nBuying Scenario (No Extra Payments):")
        print(f"  Total Costs Paid: CHF {buy_costs[-1]:,.0f}")
        print(f"  Net Wealth (Property Equity): CHF {buy_wealth[-1]:,.0f}")
        print(f"  Property Value: CHF {buy_details['property_values'][-1]:,.0f}")
        print(f"  Remaining 1st Mortgage: CHF {buy_details['outstanding_first_mortgage'][-1]:,.0f}")
        print(f"  Remaining 2nd Mortgage: CHF {buy_details['outstanding_second_mortgage'][-1]:,.0f}")
        
        if buy_extra_details is not None:
            print(f"\nBuying Scenario (With Extra Payments):")
            print(f"  Total Costs Paid: CHF {buy_extra_costs[-1]:,.0f}")
            print(f"  Net Wealth (Property Equity): CHF {buy_extra_wealth[-1]:,.0f}")
            print(f"  Property Value: CHF {buy_extra_details['property_values'][-1]:,.0f}")
            print(f"  Remaining 1st Mortgage: CHF {buy_extra_details['outstanding_first_mortgage'][-1]:,.0f}")
            print(f"  Remaining 2nd Mortgage: CHF {buy_extra_details['outstanding_second_mortgage'][-1]:,.0f}")
            print(f"  Extra Payments Made: CHF {buy_extra_details['total_extra_payments']:,.0f}")
            wealth_improvement = buy_extra_wealth[-1] - buy_wealth[-1]
            print(f"  Wealth Improvement vs No Extra: CHF {wealth_improvement:,.0f}")
        
        print(f"\nRenting Scenario:")
        print(f"  Total Costs Paid: CHF {rent_costs[-1]:,.0f}")
        print(f"  Net Wealth: CHF {rent_wealth[-1]:,.0f}")
        print(f"  Investment Portfolio: CHF {rent_details['investment_portfolio'][-1]:,.0f}")
        if self.inputs.monthly_cost_of_living > 0:
            required_income, _, _ = self.calculate_required_income()
            annual_cost_of_living = self.inputs.monthly_cost_of_living * 12
            surplus_renter = required_income - annual_cost_of_living - self.inputs.annual_rent
            annual_investment = surplus_renter * self.inputs.extra_payment_ratio if surplus_renter > 0 else 0
            print(f"  Annual Investment from Surplus: CHF {annual_investment:,.0f}")
            print(f"  Total Investments Over 30 Years: CHF {rent_details['total_investments']:,.0f}")
            print(f"    (Initial: CHF {buy_details['down_payment']:,.0f} + Annual: CHF {annual_investment * 30:,.0f})")
        
        print(f"\n{'RETURN ON INVESTMENT ANALYSIS':-^80}")
        print("Net Wealth per CHF Spent (Efficiency Metric):\n")
        
        # Calculate ROI for buying (no extra)
        roi_buy_no_extra = buy_wealth[-1] / buy_costs[-1] if buy_costs[-1] > 0 else 0
        print(f"Buying (No Extra Payments):")
        print(f"  Net Wealth: CHF {buy_wealth[-1]:,.0f}")
        print(f"  Total Costs: CHF {buy_costs[-1]:,.0f}")
        print(f"  >>> ROI: CHF {roi_buy_no_extra:.2f} per CHF spent <<<")
        
        # Calculate ROI for buying (with extra)
        if buy_extra_details is not None:
            roi_buy_extra = buy_extra_wealth[-1] / buy_extra_costs[-1] if buy_extra_costs[-1] > 0 else 0
            print(f"\nBuying (With Extra Payments):")
            print(f"  Net Wealth: CHF {buy_extra_wealth[-1]:,.0f}")
            print(f"  Total Costs: CHF {buy_extra_costs[-1]:,.0f}")
            print(f"  >>> ROI: CHF {roi_buy_extra:.2f} per CHF spent <<<")
        
        # Calculate ROI for renting
        roi_rent = rent_wealth[-1] / rent_costs[-1] if rent_costs[-1] > 0 else 0
        print(f"\nRenting:")
        print(f"  Net Wealth: CHF {rent_wealth[-1]:,.0f}")
        print(f"  Total Costs: CHF {rent_costs[-1]:,.0f}")
        print(f"  >>> ROI: CHF {roi_rent:.2f} per CHF spent <<<")
        
        # Determine best ROI
        print(f"\n{'EFFICIENCY WINNER':-^80}")
        roi_values = [
            ("Buying (no extra)", roi_buy_no_extra),
            ("Renting", roi_rent)
        ]
        if buy_extra_details is not None:
            roi_values.insert(1, ("Buying (with extra)", roi_buy_extra))
        
        best_strategy = max(roi_values, key=lambda x: x[1])
        print(f"Best Return on Investment: {best_strategy[0]}")
        print(f"  Returns CHF {best_strategy[1]:.2f} of wealth for every CHF {1:.2f} spent")
        print(f"  {(best_strategy[1] - 1) * 100:.1f}% return on total investment")
        
        print(f"\n{'FINAL VERDICT':-^80}")
        
        # Compare absolute wealth
        wealth_diff = buy_wealth[-1] - rent_wealth[-1]
        if wealth_diff > 0:
            print(f"ABSOLUTE WEALTH: Buying (no extra) is better than renting by: CHF {wealth_diff:,.0f}")
        else:
            print(f"ABSOLUTE WEALTH: Renting is better than buying (no extra) by: CHF {abs(wealth_diff):,.0f}")
        
        # Compare buying with extra payments to renting
        if buy_extra_details is not None:
            wealth_diff_extra = buy_extra_wealth[-1] - rent_wealth[-1]
            if wealth_diff_extra > 0:
                print(f"ABSOLUTE WEALTH: Buying (with extra) is better than renting by: CHF {wealth_diff_extra:,.0f}")
            else:
                print(f"ABSOLUTE WEALTH: Renting is better than buying (with extra) by: CHF {abs(wealth_diff_extra):,.0f}")
        
        # Break-even analysis
        if buy_wealth[0] < rent_wealth[0] and buy_wealth[-1] > rent_wealth[-1]:
            # Find break-even year
            for year in range(len(buy_wealth)):
                if buy_wealth[year] >= rent_wealth[year]:
                    print(f"\nBreak-even year (no extra): {year + 1}")
                    break
        elif buy_wealth[0] > rent_wealth[0]:
            print("\nBuying (no extra) is advantageous from year 1")
        else:
            print("\nRenting remains advantageous throughout the 30-year period")
        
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
    
    # Scenario 1: Conservative Investment Returns (with extra payments)
    scenario_1 = MortgageInputs(
        property_value=1_760_000,  # CHF 1.76 million property
        annual_rent=48_000,  # CHF 3,500 per month
        down_payment_percent=35,  # 35% down payment
        interest_rate_first_mortgage=1.5,  # 2.0% for first mortgage
        interest_rate_second_mortgage=2.0,  # 2.5% for second mortgage (typically higher)
        investment_return_rate=5.0,  # 5% annual return on investments (for renter)
        housing_appreciation_rate=3.0,  # 2% annual property appreciation
        annual_rent_increase_rate=1.6,  # 1.6% annual rent increase
        monthly_cost_of_living=8000,  # CHF 8,000 monthly cost of living for family of 4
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
