"""
Swiss Mortgage vs Rent Analysis Tool

This script compares the financial outcomes of renting vs buying a home in Switzerland
over a 30-year period, following Swiss mortgage regulations and characteristics.
"""

import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any
from datetime import datetime
import os
import re
from dotenv import load_dotenv
from openai import OpenAI
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, ListFlowable, ListItem, HRFlowable
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT

# Load environment variables from .env file
load_dotenv()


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
    
    def calculate_buying_scenario(self, with_extra_payments: bool = False, required_income: float = None) -> Tuple[np.ndarray, np.ndarray, dict]:
        """
        Calculate year-by-year costs and wealth for buying scenario.
        
        Buyer puts all money into the property (down payment + amortization).
        Optionally includes extra payments from surplus income.
        
        Args:
            with_extra_payments: If True, uses surplus income for accelerated payback
            required_income: Pre-calculated required household income (if None, will calculate)
        
        Returns:
            Tuple of (cumulative_costs, net_wealth, details)
        """
        years = self.inputs.years
        down_payment, first_mortgage, second_mortgage = self.calculate_mortgage_structure()
        
        # Calculate extra payment amount if enabled
        extra_payment_per_year = 0
        if with_extra_payments and self.inputs.monthly_cost_of_living > 0:
            if required_income is None:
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
    
    def calculate_renting_scenario(self, required_income: float = None) -> Tuple[np.ndarray, np.ndarray, dict]:
        """
        Calculate year-by-year costs and wealth for renting scenario.
        
        Renter invests the down payment plus surplus income (Income - Living Costs - Rent)
        at the investment_return_rate. Uses the same household income and investment ratio
        as the buying scenario for fair comparison.
        
        Args:
            required_income: Pre-calculated required household income (if None, will calculate)
        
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
            if required_income is None:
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
        # Calculate required income once for all strategies
        required_income, annual_housing_costs, income_details = self.calculate_required_income()
        
        # Calculate all scenarios with the same required income
        buy_costs, buy_wealth, buy_details = self.calculate_buying_scenario(
            with_extra_payments=False, 
            required_income=required_income
        )
        
        # Check if we should calculate scenario with extra payments
        include_extra_payments = self.inputs.monthly_cost_of_living > 0
        if include_extra_payments:
            buy_extra_costs, buy_extra_wealth, buy_extra_details = self.calculate_buying_scenario(
                with_extra_payments=True,
                required_income=required_income
            )
        
        # Calculate renting scenario with the same required income
        rent_costs, rent_wealth, rent_details = self.calculate_renting_scenario(required_income=required_income)
        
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
                               required_income, annual_housing_costs,
                               buy_extra_costs, buy_extra_wealth, buy_extra_details)
        else:
            self._print_summary(buy_costs, buy_wealth, rent_costs, rent_wealth, 
                               buy_details, rent_details,
                               required_income, annual_housing_costs)
    
    def _print_summary(self, buy_costs, buy_wealth, rent_costs, rent_wealth, 
                      buy_details, rent_details,
                      required_income, annual_housing_costs,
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
        
        # Display required income (already calculated once)
        down_payment, first_mortgage, second_mortgage = self.calculate_mortgage_structure()
        total_mortgage = first_mortgage + second_mortgage
        imputed_interest = total_mortgage * (self.inputs.imputed_interest_rate / 100)
        maintenance = self.inputs.property_value * self.inputs.maintenance_cost_percent
        amortization_years = min(15, self.inputs.years)
        amortization = second_mortgage / amortization_years if second_mortgage > 0 else 0
        
        print(f"\n{'AFFORDABILITY ANALYSIS':-^80}")
        print(f"Imputed Interest Rate (Stress Test): {self.inputs.imputed_interest_rate:.2f}%")
        print(f"Affordability Ratio: {self.inputs.affordability_ratio * 100:.0f}% of gross income")
        print(f"\nAnnual Housing Costs (for affordability):")
        print(f"  Imputed Interest ({self.inputs.imputed_interest_rate:.2f}%): CHF {imputed_interest:,.0f}")
        print(f"  Maintenance ({self.inputs.maintenance_cost_percent * 100:.1f}%): CHF {maintenance:,.0f}")
        print(f"  Amortization: CHF {amortization:,.0f}")
        print(f"  Total: CHF {annual_housing_costs:,.0f}")
        print(f"\n>>> REQUIRED MINIMUM GROSS HOUSEHOLD INCOME: CHF {required_income:,.0f} <<<")
        print(f"    (Monthly: CHF {required_income/12:,.0f})")
        
        # Display extra payment analysis if applicable
        if buy_extra_details is not None and self.inputs.monthly_cost_of_living > 0:
            annual_cost_of_living = self.inputs.monthly_cost_of_living * 12
            
            # Calculate buyer surplus (based on actual housing costs)
            buyer_surplus = required_income - annual_cost_of_living - annual_housing_costs
            buyer_extra_payment = buyer_surplus * self.inputs.extra_payment_ratio if buyer_surplus > 0 else 0
            buyer_remaining_surplus = buyer_surplus - buyer_extra_payment if buyer_surplus > 0 else 0
            
            # Calculate renter surplus (based on rent)
            renter_surplus = required_income - annual_cost_of_living - self.inputs.annual_rent
            renter_investment = renter_surplus * self.inputs.extra_payment_ratio if renter_surplus > 0 else 0
            renter_remaining_surplus = renter_surplus - renter_investment if renter_surplus > 0 else 0
            
            print(f"\n{'SURPLUS INCOME ANALYSIS':-^80}")
            print(f"Required Household Income: CHF {required_income:,.0f}/year")
            print(f"Monthly Cost of Living: CHF {self.inputs.monthly_cost_of_living:,.0f}")
            print(f"Annual Cost of Living: CHF {annual_cost_of_living:,.0f}")
            print(f"Extra Payment/Investment Ratio: {self.inputs.extra_payment_ratio:.0%}")
            
            print(f"\nBUYER Surplus Allocation:")
            print(f"  Gross Income:                     CHF {required_income:,.0f}")
            print(f"  - Cost of Living:                -CHF {annual_cost_of_living:,.0f}")
            print(f"  - Housing Costs (Year 1):        -CHF {annual_housing_costs:,.0f}")
            print(f"  {'='*45}")
            print(f"  = Available Surplus:              CHF {buyer_surplus:,.0f}")
            print(f"\n  Surplus Allocation:")
            print(f"    → Extra Mortgage Payments ({self.inputs.extra_payment_ratio:.0%}): CHF {buyer_extra_payment:,.0f}/year")
            print(f"    → Remaining (discretionary):      CHF {buyer_remaining_surplus:,.0f}/year")
            print(f"\n  Over 30 Years:")
            print(f"    Total Extra Payments:             CHF {buy_extra_details['total_extra_payments']:,.0f}")
            print(f"    Total Remaining Surplus:          CHF {buyer_remaining_surplus * 30:,.0f}")
            
            print(f"\nRENTER Surplus Allocation:")
            print(f"  Gross Income:                     CHF {required_income:,.0f}")
            print(f"  - Cost of Living:                -CHF {annual_cost_of_living:,.0f}")
            print(f"  - Annual Rent (Year 1):          -CHF {self.inputs.annual_rent:,.0f}")
            print(f"  {'='*45}")
            print(f"  = Available Surplus:              CHF {renter_surplus:,.0f}")
            print(f"\n  Surplus Allocation:")
            print(f"    → Investments ({self.inputs.extra_payment_ratio:.0%}):         CHF {renter_investment:,.0f}/year")
            print(f"    → Remaining (discretionary):      CHF {renter_remaining_surplus:,.0f}/year")
            print(f"\n  Over 30 Years:")
            print(f"    Total Invested (from surplus):    CHF {renter_investment * 30:,.0f}")
            print(f"    Total Remaining Surplus:          CHF {renter_remaining_surplus * 30:,.0f}")
            
            # Comparison
            surplus_difference = renter_surplus - buyer_surplus
            print(f"\nSURPLUS COMPARISON:")
            print(f"  Renter has CHF {abs(surplus_difference):,.0f}/year {'MORE' if surplus_difference > 0 else 'LESS'} surplus than buyer")
            print(f"  Over 30 years: CHF {abs(surplus_difference * 30):,.0f} difference")
        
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
            # Use the pre-calculated required_income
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


def prepare_data_for_report(
    inputs: MortgageInputs,
    buy_costs: np.ndarray,
    buy_wealth: np.ndarray,
    buy_details: Dict[str, Any],
    rent_costs: np.ndarray,
    rent_wealth: np.ndarray,
    rent_details: Dict[str, Any],
    buy_extra_costs: np.ndarray = None,
    buy_extra_wealth: np.ndarray = None,
    buy_extra_details: Dict[str, Any] = None,
    required_income: float = 0,
    annual_housing_costs: float = 0
) -> Dict[str, Any]:
    """
    Prepare all calculation data in a structured format for OpenAI report generation.
    
    Returns a dictionary containing all relevant information about the analysis.
    """
    
    # Calculate ROI values
    roi_buy_no_extra = buy_wealth[-1] / buy_costs[-1] if buy_costs[-1] > 0 else 0
    roi_rent = rent_wealth[-1] / rent_costs[-1] if rent_costs[-1] > 0 else 0
    roi_buy_extra = buy_extra_wealth[-1] / buy_extra_costs[-1] if buy_extra_costs is not None and buy_extra_costs[-1] > 0 else None
    
    # Determine best strategy
    wealth_diff_no_extra = buy_wealth[-1] - rent_wealth[-1]
    wealth_diff_with_extra = buy_extra_wealth[-1] - rent_wealth[-1] if buy_extra_wealth is not None else None
    
    data = {
        "analysis_parameters": {
            "property_value": inputs.property_value,
            "down_payment_percent": inputs.down_payment_percent,
            "down_payment_amount": buy_details['down_payment'],
            "first_mortgage": buy_details['initial_first_mortgage'],
            "second_mortgage": buy_details['initial_second_mortgage'],
            "annual_rent_initial": inputs.annual_rent,
            "first_mortgage_rate": inputs.interest_rate_first_mortgage,
            "second_mortgage_rate": inputs.interest_rate_second_mortgage,
            "investment_return_rate": inputs.investment_return_rate,
            "housing_appreciation_rate": inputs.housing_appreciation_rate,
            "annual_rent_increase_rate": inputs.annual_rent_increase_rate,
            "analysis_period_years": inputs.years,
            "monthly_cost_of_living": inputs.monthly_cost_of_living,
            "required_household_income": required_income,
            "annual_housing_costs": annual_housing_costs,
        },
        "buying_no_extra": {
            "total_costs": float(buy_costs[-1]),
            "final_net_wealth": float(buy_wealth[-1]),
            "final_property_value": float(buy_details['property_values'][-1]),
            "remaining_first_mortgage": float(buy_details['outstanding_first_mortgage'][-1]),
            "remaining_second_mortgage": float(buy_details['outstanding_second_mortgage'][-1]),
            "roi": float(roi_buy_no_extra),
            "wealth_trajectory": buy_wealth.tolist(),
            "cost_trajectory": buy_costs.tolist(),
        },
        "renting": {
            "total_costs": float(rent_costs[-1]),
            "final_net_wealth": float(rent_wealth[-1]),
            "final_investment_portfolio": float(rent_details['investment_portfolio'][-1]),
            "roi": float(roi_rent),
            "wealth_trajectory": rent_wealth.tolist(),
            "cost_trajectory": rent_costs.tolist(),
        },
        "comparison": {
            "wealth_difference_no_extra": float(wealth_diff_no_extra),
            "renting_advantage_no_extra": wealth_diff_no_extra < 0,
            "roi_winner": "Renting" if roi_rent > roi_buy_no_extra else "Buying (no extra)",
            "absolute_wealth_winner": "Renting" if wealth_diff_no_extra < 0 else "Buying (no extra)",
        }
    }
    
    # Add extra payment scenario if available
    if buy_extra_costs is not None:
        data["buying_with_extra"] = {
            "total_costs": float(buy_extra_costs[-1]),
            "final_net_wealth": float(buy_extra_wealth[-1]),
            "final_property_value": float(buy_extra_details['property_values'][-1]),
            "remaining_first_mortgage": float(buy_extra_details['outstanding_first_mortgage'][-1]),
            "remaining_second_mortgage": float(buy_extra_details['outstanding_second_mortgage'][-1]),
            "roi": float(roi_buy_extra),
            "wealth_trajectory": buy_extra_wealth.tolist(),
            "cost_trajectory": buy_extra_costs.tolist(),
            "extra_payments_made": float(buy_extra_costs[-1] - buy_costs[-1]),
        }
        data["comparison"]["wealth_difference_with_extra"] = float(wealth_diff_with_extra)
        data["comparison"]["renting_advantage_with_extra"] = wealth_diff_with_extra < 0
    
    return data


def generate_ai_report(data: Dict[str, Any], api_key: str = None) -> str:
    """
    Generate an extended analysis report using OpenAI API.
    
    Args:
        data: Structured data from prepare_data_for_report
        api_key: OpenAI API key (if None, will try to get from environment)
    
    Returns:
        Generated report text
    """
    
    # Get API key from environment if not provided
    if api_key is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY environment variable or pass api_key parameter.")
    
    client = OpenAI(api_key=api_key)
    
    # Prepare context for the AI
    context = """You are a financial analyst specializing in Swiss real estate and personal finance. 
You have been provided with detailed data from a comprehensive 30-year rent vs. buy analysis for a Swiss property.

Your task is to write a professional, insightful report analyzing the financial outcomes. The report should:
1. Start with an executive summary highlighting the key findings as continous text with additional short bullet points
2. Explain the analysis methodology briefly
3. Provide detailed analysis of each scenario (buying without extra payments, buying with extra payments, renting) for each scenario write an interpretation of the results as a continous text
4. Compare Return on Investment (ROI) vs. absolute wealth outcomes
5. Discuss the wealth trajectories over time and key inflection points
6. Analyze the trade-offs between capital efficiency and absolute wealth accumulation as a continous text
7. Provide recommendations based on different investor profiles (risk-averse, growth-focused, flexibility-seeking) as a continous text for each profile
8. Conclude with actionable insights

Be specific with numbers from the data provided. Make the report informative, balanced, and actionable. Try to achieve a good balance between bullet points and paragraphs."""

    # Format the data for the prompt
    data_summary = f"""
ANALYSIS PARAMETERS:
- Property Value: CHF {data['analysis_parameters']['property_value']:,.0f}
- Down Payment: CHF {data['analysis_parameters']['down_payment_amount']:,.0f} ({data['analysis_parameters']['down_payment_percent']}%)
- First Mortgage: CHF {data['analysis_parameters']['first_mortgage']:,.0f}
- Second Mortgage: CHF {data['analysis_parameters']['second_mortgage']:,.0f}
- Annual Rent (Initial): CHF {data['analysis_parameters']['annual_rent_initial']:,.0f}
- Required Household Income: CHF {data['analysis_parameters']['required_household_income']:,.0f}/year
- Analysis Period: {data['analysis_parameters']['analysis_period_years']} years

RATES:
- First Mortgage Rate: {data['analysis_parameters']['first_mortgage_rate']}%
- Second Mortgage Rate: {data['analysis_parameters']['second_mortgage_rate']}%
- Investment Return Rate: {data['analysis_parameters']['investment_return_rate']}%
- Housing Appreciation Rate: {data['analysis_parameters']['housing_appreciation_rate']}%
- Annual Rent Increase Rate: {data['analysis_parameters']['annual_rent_increase_rate']}%

FINAL OUTCOMES (AFTER 30 YEARS):

Buying (No Extra Payments):
- Total Costs: CHF {data['buying_no_extra']['total_costs']:,.0f}
- Final Net Wealth: CHF {data['buying_no_extra']['final_net_wealth']:,.0f}
- Property Value: CHF {data['buying_no_extra']['final_property_value']:,.0f}
- ROI: {data['buying_no_extra']['roi']:.2f} (returns CHF {data['buying_no_extra']['roi']:.2f} per CHF 1.00 spent)
"""

    if 'buying_with_extra' in data:
        data_summary += f"""
Buying (With Extra Payments):
- Total Costs: CHF {data['buying_with_extra']['total_costs']:,.0f}
- Final Net Wealth: CHF {data['buying_with_extra']['final_net_wealth']:,.0f}
- Property Value: CHF {data['buying_with_extra']['final_property_value']:,.0f}
- ROI: {data['buying_with_extra']['roi']:.2f} (returns CHF {data['buying_with_extra']['roi']:.2f} per CHF 1.00 spent)
- Extra Payments Made: CHF {data['buying_with_extra']['extra_payments_made']:,.0f}
"""

    data_summary += f"""
Renting:
- Total Costs: CHF {data['renting']['total_costs']:,.0f}
- Final Net Wealth: CHF {data['renting']['final_net_wealth']:,.0f}
- Investment Portfolio: CHF {data['renting']['final_investment_portfolio']:,.0f}
- ROI: {data['renting']['roi']:.2f} (returns CHF {data['renting']['roi']:.2f} per CHF 1.00 spent)

COMPARISON:
- ROI Winner: {data['comparison']['roi_winner']}
- Absolute Wealth Winner: {data['comparison']['absolute_wealth_winner']}
- Wealth Difference (Buying no extra vs Renting): CHF {data['comparison']['wealth_difference_no_extra']:,.0f}
"""

    if 'wealth_difference_with_extra' in data['comparison']:
        data_summary += f"- Wealth Difference (Buying with extra vs Renting): CHF {data['comparison']['wealth_difference_with_extra']:,.0f}\n"

    # Sample wealth trajectory at key years
    years_to_sample = [0, 5, 10, 15, 20, 25, 29]  # Year 30 is index 29
    data_summary += "\nWEALTH TRAJECTORY AT KEY YEARS:\n"
    for year_idx in years_to_sample:
        year = year_idx + 1
        data_summary += f"Year {year}:\n"
        data_summary += f"  - Buying (no extra): CHF {data['buying_no_extra']['wealth_trajectory'][year_idx]:,.0f}\n"
        if 'buying_with_extra' in data:
            data_summary += f"  - Buying (with extra): CHF {data['buying_with_extra']['wealth_trajectory'][year_idx]:,.0f}\n"
        data_summary += f"  - Renting: CHF {data['renting']['wealth_trajectory'][year_idx]:,.0f}\n"
    
    # Make the API call using GPT-5; use max_completion_tokens (required by this model)
    response = client.chat.completions.create(
        model="gpt-5",
        messages=[
            {"role": "system", "content": context},
            {"role": "user", "content": f"Please analyze this rent vs. buy analysis data and write a comprehensive report in Markdown format:\n\n{data_summary}"}
        ],
        max_completion_tokens=100000
    )
    
    report_text = response.choices[0].message.content
    # Persist raw response for debugging
    try:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        raw_path = f"openai_response_raw_{ts}.txt"
        with open(raw_path, 'w', encoding='utf-8') as f:
            f.write(report_text or "")
        # Also persist normalized markdown
        normalized = normalize_markdown(report_text or "")
        norm_path = f"openai_response_normalized_{ts}.txt"
        with open(norm_path, 'w', encoding='utf-8') as f:
            f.write(normalized)
    except Exception:
        pass

    return report_text


def normalize_markdown(markdown_text: str) -> str:
    """
    Normalize Markdown that may come back as a single long line by inserting
    line breaks before headings, lists, and numbered lists, and isolating
    horizontal rules. This helps the downstream parser which expects
    line-oriented Markdown.
    """
    if not markdown_text:
        return markdown_text
    text = markdown_text
    # Ensure horizontal rules are on their own lines
    text = re.sub(r"[ \t]*([-_*]{3,})[ \t]*", "\n---\n", text)
    # Insert line breaks before inline headings like "... ## Heading" (do not consume newlines)
    text = re.sub(r"[ \t]+(#{1,6})[ \t]+(?=\S)", lambda m: "\n" + m.group(1) + " ", text)
    # After a heading on the same line, split before following list markers (preserve indentation)
    text = re.sub(r"(#{1,6}\s+[^\n]+?)[ \t]+([ \t]*[-*][ \t]+)", r"\1\n\2", text)
    text = re.sub(r"(#{1,6}\s+[^\n]+?)[ \t]+([ \t]*\d+\.[ \t]+)", r"\1\n\2", text)
    # Split before list markers only when preceded by sentence/phrase boundaries (preserve indentation)
    text = re.sub(r"([\.:;!\?\)])[ \t]+([ \t]*[-*][ \t]+)", r"\1\n\2", text)
    text = re.sub(r"([\.:;!\?\)])[ \t]+([ \t]*\d+\.[ \t]+)", r"\1\n\2", text)
    # Collapse excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_markdown_to_reportlab(markdown_text: str, styles: dict) -> List:
    """
    Parse markdown text and convert it to ReportLab flowables.
    
    Supports:
    - Headings (# ## ###)
    - Bold (**text** or __text__)
    - Italic (*text* or _text_)
    - Lists (- or * for bullets, 1. for numbered)
    - Paragraphs
    """
    # Normalize AI-generated Markdown that may be missing newlines
    markdown_text = normalize_markdown(markdown_text)
    flowables = []
    lines = markdown_text.split('\n')
    i = 0

    def is_bullet_line(s: str) -> bool:
        return re.match(r'^\s*[-*]\s+\S', s) is not None

    def is_numbered_line(s: str) -> bool:
        return re.match(r'^\s*\d+\.\s+\S', s) is not None

    while i < len(lines):
        raw_line = lines[i]
        stripped = raw_line.strip()

        # Skip empty lines
        if not stripped:
            i += 1
            continue

        # Heading 1/2/3
        if stripped.startswith('# ') and not stripped.startswith('## '):
            text = stripped[2:].strip()
            flowables.append(Paragraph(text, styles['heading1']))
            flowables.append(Spacer(1, 0.2*inch))
            i += 1
            continue
        elif stripped.startswith('## ') and not stripped.startswith('### '):
            text = stripped[3:].strip()
            flowables.append(Paragraph(text, styles['heading2']))
            flowables.append(Spacer(1, 0.15*inch))
            i += 1
            continue
        elif stripped.startswith('### '):
            text = stripped[4:].strip()
            flowables.append(Paragraph(text, styles['heading3']))
            flowables.append(Spacer(1, 0.1*inch))
            i += 1
            continue

        # Horizontal rule
        if stripped in ('---', '***', '___'):
            flowables.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#CCCCCC')))
            flowables.append(Spacer(1, 0.1*inch))
            i += 1
            continue

        # Bullet list (supports nested by indent via leftIndent)
        if is_bullet_line(raw_line):
            list_items = []
            while i < len(lines) and is_bullet_line(lines[i]):
                item_raw = lines[i]
                leading_spaces = len(item_raw) - len(item_raw.lstrip(' '))
                indent_level = max(0, leading_spaces // 2)
                content = re.sub(r'^\s*[-*]\s+', '', item_raw).strip()
                content = format_inline_markdown(content)
                list_items.append(ListItem(Paragraph(content, styles['body']), leftIndent=20 + indent_level * 10))
                i += 1
            flowables.append(ListFlowable(list_items, bulletType='bullet', start='•'))
            flowables.append(Spacer(1, 0.1*inch))
            continue

        # Numbered list (supports nested by indent via leftIndent)
        if is_numbered_line(raw_line):
            list_items = []
            while i < len(lines) and is_numbered_line(lines[i]):
                item_raw = lines[i]
                leading_spaces = len(item_raw) - len(item_raw.lstrip(' '))
                indent_level = max(0, leading_spaces // 2)
                content = re.sub(r'^\s*\d+\.\s+', '', item_raw).strip()
                content = format_inline_markdown(content)
                list_items.append(ListItem(Paragraph(content, styles['body']), leftIndent=20 + indent_level * 10))
                i += 1
            flowables.append(ListFlowable(list_items, bulletType='1'))
            flowables.append(Spacer(1, 0.1*inch))
            continue

        # Regular paragraph
        para_lines = []
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith('#')
            and not is_bullet_line(lines[i])
            and not is_numbered_line(lines[i])
            and lines[i].strip() not in ('---', '***', '___')
        ):
            para_lines.append(lines[i].strip())
            i += 1

        if para_lines:
            para_text = ' '.join(para_lines)
            para_text = format_inline_markdown(para_text)
            flowables.append(Paragraph(para_text, styles['body']))
            flowables.append(Spacer(1, 0.1*inch))

    return flowables


def format_inline_markdown(text: str) -> str:
    """
    Format inline markdown (bold, italic) to ReportLab HTML tags.
    """
    # Bold (**text** or __text__)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'__(.+?)__', r'<b>\1</b>', text)
    
    # Italic (*text* or _text_)
    text = re.sub(r'\*(.+?)\*', r'<i>\1</i>', text)
    text = re.sub(r'_(.+?)_', r'<i>\1</i>', text)
    
    # Escape any remaining special characters for ReportLab
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;').replace('>', '&gt;')
    # But restore our intentional HTML tags
    text = text.replace('&lt;b&gt;', '<b>').replace('&lt;/b&gt;', '</b>')
    text = text.replace('&lt;i&gt;', '<i>').replace('&lt;/i&gt;', '</i>')
    
    return text


def generate_pdf_report(report_text: str, data: Dict[str, Any], plot_filename: str = None) -> str:
    """
    Generate a PDF report from the AI-generated text and analysis data.
    
    Args:
        report_text: The AI-generated report text
        data: Analysis data dictionary
        plot_filename: Optional path to the plot image to include
    
    Returns:
        Path to the generated PDF file
    """
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_filename = f"mortgage_analysis_report_{timestamp}.pdf"
    
    # Create PDF document
    doc = SimpleDocTemplate(pdf_filename, pagesize=A4,
                           topMargin=0.75*inch, bottomMargin=0.75*inch,
                           leftMargin=0.75*inch, rightMargin=0.75*inch)
    
    # Container for PDF elements
    story = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#2E86AB'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#2E86AB'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=10,
        alignment=TA_JUSTIFY,
        spaceAfter=12
    )
    
    # Custom styles for markdown parsing
    heading1_style = ParagraphStyle(
        'Heading1',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#2E86AB'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )
    
    heading2_style = ParagraphStyle(
        'Heading2',
        parent=styles['Heading2'],
        fontSize=13,
        textColor=colors.HexColor('#2E86AB'),
        spaceAfter=10,
        spaceBefore=10,
        fontName='Helvetica-Bold'
    )
    
    heading3_style = ParagraphStyle(
        'Heading3',
        parent=styles['Heading3'],
        fontSize=11,
        textColor=colors.HexColor('#1E5A78'),
        spaceAfter=8,
        spaceBefore=8,
        fontName='Helvetica-Bold'
    )
    
    markdown_styles = {
        'heading1': heading1_style,
        'heading2': heading2_style,
        'heading3': heading3_style,
        'body': body_style
    }
    
    # Add title page
    story.append(Paragraph("Swiss Mortgage Analysis", title_style))
    story.append(Paragraph("Comprehensive Rent vs. Buy Report", styles['Heading2']))
    story.append(Spacer(1, 0.3*inch))
    
    # Add date and property info
    report_date = datetime.now().strftime("%B %d, %Y")
    story.append(Paragraph(f"<b>Report Date:</b> {report_date}", body_style))
    story.append(Paragraph(f"<b>Property Value:</b> CHF {data['analysis_parameters']['property_value']:,.0f}", body_style))
    story.append(Paragraph(f"<b>Analysis Period:</b> {data['analysis_parameters']['analysis_period_years']} years", body_style))
    story.append(Spacer(1, 0.3*inch))
    
    # Add comprehensive input parameters table
    story.append(Paragraph("Analysis Input Parameters", heading_style))
    
    params = data['analysis_parameters']
    input_data = [
        ['Parameter', 'Value'],
        ['Property Value', f"CHF {params['property_value']:,.0f}"],
        ['Down Payment', f"CHF {params['down_payment_amount']:,.0f} ({params['down_payment_percent']:.1f}%)"],
        ['First Mortgage', f"CHF {params['first_mortgage']:,.0f}"],
        ['Second Mortgage', f"CHF {params['second_mortgage']:,.0f}"],
        ['Initial Annual Rent', f"CHF {params['annual_rent_initial']:,.0f}"],
        ['First Mortgage Rate', f"{params['first_mortgage_rate']:.2f}%"],
        ['Second Mortgage Rate', f"{params['second_mortgage_rate']:.2f}%"],
        ['Investment Return Rate', f"{params['investment_return_rate']:.2f}%"],
        ['Housing Appreciation Rate', f"{params['housing_appreciation_rate']:.2f}%"],
        ['Annual Rent Increase Rate', f"{params['annual_rent_increase_rate']:.2f}%"],
        ['Analysis Period', f"{params['analysis_period_years']} years"],
    ]
    
    if params['monthly_cost_of_living'] > 0:
        input_data.extend([
            ['Monthly Cost of Living', f"CHF {params['monthly_cost_of_living']:,.0f}"],
            ['Required Household Income', f"CHF {params['required_household_income']:,.0f}/year"],
            ['Annual Housing Costs', f"CHF {params['annual_housing_costs']:,.0f}"],
        ])
    
    input_table = Table(input_data, colWidths=[3.5*inch, 2.5*inch])
    input_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    
    story.append(input_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Add key findings summary table
    story.append(Paragraph("Key Findings Summary", heading_style))
    
    summary_data = [
        ['Scenario', 'Total Cost', 'Final Wealth', 'ROI'],
        ['Buying (no extra)', 
         f"CHF {data['buying_no_extra']['total_costs']:,.0f}",
         f"CHF {data['buying_no_extra']['final_net_wealth']:,.0f}",
         f"{data['buying_no_extra']['roi']:.2f}"],
        ['Renting', 
         f"CHF {data['renting']['total_costs']:,.0f}",
         f"CHF {data['renting']['final_net_wealth']:,.0f}",
         f"{data['renting']['roi']:.2f}"],
    ]
    
    if 'buying_with_extra' in data:
        summary_data.insert(2, [
            'Buying (with extra)',
            f"CHF {data['buying_with_extra']['total_costs']:,.0f}",
            f"CHF {data['buying_with_extra']['final_net_wealth']:,.0f}",
            f"{data['buying_with_extra']['roi']:.2f}"
        ])
    
    summary_table = Table(summary_data, colWidths=[2*inch, 1.5*inch, 1.5*inch, 1*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(summary_table)
    story.append(PageBreak())
    
    # Add the AI-generated report with proper markdown parsing
    story.append(Paragraph("Detailed Analysis", heading_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Parse markdown and add to story
    markdown_flowables = parse_markdown_to_reportlab(report_text, markdown_styles)
    story.extend(markdown_flowables)
    
    # Build the PDF
    doc.build(story)
    
    return pdf_filename


def main():
    """
    Swiss Mortgage vs Rent Analysis
    
    Each run analyzes ONE scenario with THREE strategies:
    1. Buying with minimum (mandatory) amortization
    2. Buying with maximum amortization (using surplus income)
    3. Renting and investing (using surplus income)
    
    Modify the parameters below to analyze your specific situation.
    
    To enable AI-powered PDF report generation:
        export OPENAI_API_KEY='your-api-key-here'
        export GENERATE_AI_REPORT=true
    """
    
    # Check if AI report generation is enabled
    generate_report = os.environ.get("GENERATE_AI_REPORT", "false").lower() in ["true", "1", "yes"]
    
    print("\n" + "="*80)
    print("SWISS MORTGAGE VS RENT ANALYSIS")
    print("="*80)
    
    if generate_report:
        print("🤖 AI Report Generation: ENABLED")
        if not os.environ.get("OPENAI_API_KEY"):
            print("⚠️  Warning: OPENAI_API_KEY not set. Report generation will fail.")
    else:
        print("📊 AI Report Generation: DISABLED")
        print("   To enable, set: export GENERATE_AI_REPORT=true")
    
    print("-" * 80)
    
    # =============================================================================
    # CONFIGURE YOUR SCENARIO HERE
    # =============================================================================
    # Edit these parameters to match your situation
    inputs = MortgageInputs(
        property_value=1_760_000,           # CHF 1.76 million property
        annual_rent=48_000,                 # CHF 4,000 per month (initial)
        down_payment_percent=35,            # 35% down payment
        interest_rate_first_mortgage=1.5,   # 1.5% for first mortgage
        interest_rate_second_mortgage=2.0,  # 2.0% for second mortgage (typically higher)
        investment_return_rate=5.0,         # 5% annual return on investments (for renter)
        housing_appreciation_rate=3.0,      # 3% annual property appreciation
        annual_rent_increase_rate=1.6,      # 1.6% annual rent increase
        monthly_cost_of_living=8000,        # CHF 8,000 monthly cost of living for household
        years=30,                           # 30-year analysis period
        maintenance_cost_percent=0.005,     # 0.5% annual maintenance cost
    )
    # =============================================================================
    
    # Output filename for the plot
    output_filename = "mortgage_analysis.png"
    
    # Run the analysis
    print("\nCalculating all three strategies...")
    print("  1. Buying with minimum (mandatory) amortization")
    print("  2. Buying with maximum amortization (using surplus income)")
    print("  3. Renting and investing (using surplus income)")
    print()
    
    analysis = SwissMortgageAnalysis(inputs)
    analysis.plot_comparison(output_filename)
    
    # Generate AI report if requested
    if generate_report:
        print("\n" + "="*80)
        print("GENERATING AI-POWERED REPORT")
        print("="*80)
        
        try:
            # Calculate required income once for all strategies
            required_income, annual_housing_costs, _ = analysis.calculate_required_income()
            
            # Get buying scenario (no extra payments) with pre-calculated required income
            buy_costs, buy_wealth, buy_details = analysis.calculate_buying_scenario(
                with_extra_payments=False,
                required_income=required_income
            )
            
            # Get renting scenario with pre-calculated required income
            rent_costs, rent_wealth, rent_details = analysis.calculate_renting_scenario(
                required_income=required_income
            )
            
            # Get buying scenario (with extra payments) if applicable
            buy_extra_costs, buy_extra_wealth, buy_extra_details = None, None, None
            if inputs.monthly_cost_of_living > 0:
                buy_extra_costs, buy_extra_wealth, buy_extra_details = analysis.calculate_buying_scenario(
                    with_extra_payments=True,
                    required_income=required_income
                )
            
            # Prepare data for OpenAI
            print("\n📊 Preparing analysis data...")
            data = prepare_data_for_report(
                inputs=inputs,
                buy_costs=buy_costs,
                buy_wealth=buy_wealth,
                buy_details=buy_details,
                rent_costs=rent_costs,
                rent_wealth=rent_wealth,
                rent_details=rent_details,
                buy_extra_costs=buy_extra_costs,
                buy_extra_wealth=buy_extra_wealth,
                buy_extra_details=buy_extra_details,
                required_income=required_income,
                annual_housing_costs=annual_housing_costs
            )
            
            # Generate AI report
            print("🤖 Calling OpenAI API to generate report (this may take 10-20 seconds)...")
            report_text = generate_ai_report(data)
            
            # Generate PDF
            print("📄 Creating PDF document...")
            pdf_filename = generate_pdf_report(report_text, data, plot_filename=output_filename)
            
            print(f"\n✅ AI Report generated successfully!")
            print(f"   📁 Report saved as: {pdf_filename}")
            print(f"   📈 Plot saved as: {output_filename}")
            
        except ValueError as e:
            print(f"\n❌ Error generating AI report: {e}")
            print("   💡 To enable AI reports, set the OPENAI_API_KEY environment variable:")
            print("      export OPENAI_API_KEY='your-api-key-here'")
        except Exception as e:
            print(f"\n❌ Unexpected error generating AI report:")
            print(f"   Error type: {type(e).__name__}")
            print(f"   Error message: {e}")
            print("\n   Full traceback:")
            import traceback
            traceback.print_exc()
            print("\n   The analysis and plots were still generated successfully.")
    
    print("\n✓ Analysis complete!")
    print(f"✓ Plot saved as: {output_filename}")
    print("\nTo analyze a different scenario, modify the parameters in the main() function.\n")


if __name__ == "__main__":
    main()
