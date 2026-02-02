"""
MBTA Revenue Forecasting Model
Main module for revenue loss estimation and scenario simulation
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

# Import station metadata
from station_metadata import (
    ALL_STATIONS, 
    FARE_PRICES, 
    BASELINE_EVASION_RATES,
    get_station_evasion_rate,
    calculate_true_ridership,
    calculate_revenue_loss
)


class MBTARevenueModel:
    """
    Main class for MBTA revenue forecasting and scenario analysis.
    """
    
    def __init__(self):
        self.stations = pd.DataFrame(ALL_STATIONS)
        self.fare_price = FARE_PRICES["subway_single"]
        
        # MBTA financial baseline (FY2024 data)
        self.baseline_financials = {
            "annual_operating_budget": 2.65e9,  # $2.65 billion
            "annual_fare_revenue": 556.9e6,  # $556.9 million
            "fare_recovery_ratio": 0.187,  # 18.7%
            "pre_pandemic_fare_recovery": 0.428,  # 42.8%
            "projected_deficit_2028": 500e6,  # ~$500 million
        }
        
        # Average daily ridership estimates (based on MBTA data)
        # These are weekday averages
        self.avg_daily_ridership = {
            "Red": 195000,
            "Orange": 145000,
            "Blue": 55000,
            "Green-B": 45000,
            "Green-C": 35000,
            "Green-D": 40000,
            "Green-E": 35000,
        }
    
    def estimate_line_evasion(self, line: str, hour: Optional[int] = None) -> Dict:
        """
        Estimate fare evasion for an entire line.
        
        Args:
            line: Line name (e.g., "Green-E", "Red")
            hour: Hour of day for time-based adjustment
            
        Returns:
            dict with evasion statistics
        """
        line_stations = self.stations[self.stations["line"] == line]
        
        if line_stations.empty:
            return {"error": f"Line {line} not found"}
        
        total_evasion_rate = 0
        ungated_count = 0
        gated_count = 0
        
        for _, station in line_stations.iterrows():
            rate = get_station_evasion_rate(station.to_dict(), hour)
            total_evasion_rate += rate
            
            if station["type"] == "ungated":
                ungated_count += 1
            else:
                gated_count += 1
        
        avg_evasion_rate = total_evasion_rate / len(line_stations)
        
        return {
            "line": line,
            "total_stations": len(line_stations),
            "ungated_stations": ungated_count,
            "gated_stations": gated_count,
            "avg_evasion_rate": avg_evasion_rate,
            "hour_analyzed": hour,
        }
    
    def calculate_daily_revenue_loss(self, line: str = None) -> Dict:
        """
        Calculate estimated daily revenue loss from fare evasion.
        
        Args:
            line: Optional line filter, or None for all lines
            
        Returns:
            dict with revenue loss breakdown
        """
        results = {
            "by_line": {},
            "total_daily_loss": 0,
            "total_evaded_rides": 0,
        }
        
        lines_to_analyze = [line] if line else list(self.avg_daily_ridership.keys())
        
        for ln in lines_to_analyze:
            if ln not in self.avg_daily_ridership:
                continue
                
            daily_ridership = self.avg_daily_ridership[ln]
            line_data = self.estimate_line_evasion(ln)
            
            if "error" in line_data:
                continue
            
            evasion_rate = line_data["avg_evasion_rate"]
            
            # Estimated paid vs evaded
            paid_rides = daily_ridership * (1 - evasion_rate)
            evaded_rides = daily_ridership * evasion_rate
            daily_loss = evaded_rides * self.fare_price
            
            results["by_line"][ln] = {
                "daily_ridership": daily_ridership,
                "evasion_rate": evasion_rate,
                "paid_rides": paid_rides,
                "evaded_rides": evaded_rides,
                "daily_revenue_loss": daily_loss,
                "ungated_stations": line_data["ungated_stations"],
            }
            
            results["total_daily_loss"] += daily_loss
            results["total_evaded_rides"] += evaded_rides
        
        # Annualize (weekdays only = ~252 days)
        results["annual_loss_estimate"] = results["total_daily_loss"] * 252
        results["annual_evaded_rides"] = results["total_evaded_rides"] * 252
        
        return results
    
    def run_scenario(self, scenario_name: str, params: Dict = None) -> Dict:
        """
        Run a what-if scenario simulation.
        
        Scenarios:
        - "baseline": Current state
        - "gate_all": Gate all Green Line surface stops
        - "increase_enforcement": Reduce evasion by X%
        - "dynamic_pricing": Distance-based pricing
        - "fare_increase": Increase fares by X%
        
        Args:
            scenario_name: Name of scenario
            params: Optional parameters for the scenario
            
        Returns:
            dict with scenario results
        """
        params = params or {}
        baseline = self.calculate_daily_revenue_loss()
        
        if scenario_name == "baseline":
            return {
                "scenario": "baseline",
                "description": "Current state with existing evasion rates",
                "annual_loss": baseline["annual_loss_estimate"],
                "annual_evaded_rides": baseline["annual_evaded_rides"],
                "improvement": 0,
            }
        
        elif scenario_name == "gate_all":
            # Assume gating all surface stops reduces evasion to gated levels
            # Save original rates
            original_ungated = BASELINE_EVASION_RATES["ungated_regular"]
            original_uni = BASELINE_EVASION_RATES["ungated_university"]
            original_peak = BASELINE_EVASION_RATES["ungated_university_peak"]
            
            # Temporarily set to gated rate
            gated_rate = BASELINE_EVASION_RATES["gated"]
            BASELINE_EVASION_RATES["ungated_regular"] = gated_rate
            BASELINE_EVASION_RATES["ungated_university"] = gated_rate
            BASELINE_EVASION_RATES["ungated_university_peak"] = gated_rate
            
            new_loss = self.calculate_daily_revenue_loss()
            
            # Restore original rates
            BASELINE_EVASION_RATES["ungated_regular"] = original_ungated
            BASELINE_EVASION_RATES["ungated_university"] = original_uni
            BASELINE_EVASION_RATES["ungated_university_peak"] = original_peak
            
            improvement = baseline["annual_loss_estimate"] - new_loss["annual_loss_estimate"]
            
            return {
                "scenario": "gate_all",
                "description": "Gate all Green Line surface stops (reduce evasion to 2%)",
                "annual_loss_before": baseline["annual_loss_estimate"],
                "annual_loss_after": new_loss["annual_loss_estimate"],
                "annual_improvement": improvement,
                "rides_recovered": baseline["annual_evaded_rides"] - new_loss["annual_evaded_rides"],
                "implementation_note": "Requires capital investment for gates at ~50 surface stops",
            }
        
        elif scenario_name == "increase_enforcement":
            reduction_pct = params.get("reduction_pct", 0.50)  # Default 50% reduction in evasion
            
            # Reduce all evasion rates
            for key in BASELINE_EVASION_RATES:
                BASELINE_EVASION_RATES[key] *= (1 - reduction_pct)
            
            new_loss = self.calculate_daily_revenue_loss()
            
            # Restore (hacky but works for demo)
            BASELINE_EVASION_RATES["gated"] = 0.02
            BASELINE_EVASION_RATES["ungated_regular"] = 0.15
            BASELINE_EVASION_RATES["ungated_university"] = 0.25
            BASELINE_EVASION_RATES["ungated_university_peak"] = 0.35
            
            improvement = baseline["annual_loss_estimate"] - new_loss["annual_loss_estimate"]
            
            return {
                "scenario": "increase_enforcement",
                "description": f"Increase fare enforcement to reduce evasion by {reduction_pct:.0%}",
                "reduction_pct": reduction_pct,
                "annual_loss_before": baseline["annual_loss_estimate"],
                "annual_loss_after": new_loss["annual_loss_estimate"],
                "annual_improvement": improvement,
                "rides_recovered": baseline["annual_evaded_rides"] - new_loss["annual_evaded_rides"],
            }
        
        elif scenario_name == "fare_increase":
            increase_pct = params.get("increase_pct", 0.10)  # Default 10% increase
            elasticity = params.get("elasticity", -0.30)  # Price elasticity of demand
            
            new_fare = self.fare_price * (1 + increase_pct)
            
            # Demand change due to price increase
            demand_change = elasticity * increase_pct
            new_ridership_factor = 1 + demand_change
            
            # Calculate new revenue
            current_paid_rides = sum(
                self.avg_daily_ridership[ln] * (1 - self.estimate_line_evasion(ln)["avg_evasion_rate"])
                for ln in self.avg_daily_ridership
            )
            new_paid_rides = current_paid_rides * new_ridership_factor
            
            current_daily_revenue = current_paid_rides * self.fare_price
            new_daily_revenue = new_paid_rides * new_fare
            
            daily_change = new_daily_revenue - current_daily_revenue
            annual_change = daily_change * 252
            
            return {
                "scenario": "fare_increase",
                "description": f"Increase fares by {increase_pct:.0%} (elasticity: {elasticity})",
                "current_fare": self.fare_price,
                "new_fare": new_fare,
                "ridership_change": demand_change,
                "daily_revenue_before": current_daily_revenue,
                "daily_revenue_after": new_daily_revenue,
                "annual_revenue_change": annual_change,
                "net_positive": annual_change > 0,
            }
        
        elif scenario_name == "dynamic_pricing":
            # Distance-based pricing simulation
            # Assume average trip is ~5 stops, price per stop
            base_fare = params.get("base_fare", 1.00)
            per_stop_fare = params.get("per_stop_fare", 0.30)
            avg_stops = 5
            
            implied_avg_fare = base_fare + (per_stop_fare * avg_stops)
            
            current_paid_rides = sum(
                self.avg_daily_ridership[ln] * (1 - self.estimate_line_evasion(ln)["avg_evasion_rate"])
                for ln in self.avg_daily_ridership
            )
            
            current_revenue = current_paid_rides * self.fare_price
            new_revenue = current_paid_rides * implied_avg_fare * 0.95  # 5% ridership loss assumed
            
            return {
                "scenario": "dynamic_pricing",
                "description": f"Distance-based pricing: ${base_fare} base + ${per_stop_fare}/stop",
                "base_fare": base_fare,
                "per_stop_fare": per_stop_fare,
                "implied_avg_fare": implied_avg_fare,
                "current_avg_fare": self.fare_price,
                "daily_revenue_before": current_revenue,
                "daily_revenue_after": new_revenue,
                "annual_revenue_change": (new_revenue - current_revenue) * 252,
            }
        
        elif scenario_name == "combined":
            # Combined multi-intervention scenario
            gate_all = params.get("gate_all", False)
            enforcement_reduction = params.get("enforcement_reduction", 0)
            fare_increase_pct = params.get("fare_increase_pct", 0)
            elasticity = params.get("elasticity", -0.30)
            
            # Calculate baseline metrics
            total_daily_rides = sum(self.avg_daily_ridership.values())
            current_evasion_rates = {ln: self.estimate_line_evasion(ln)["avg_evasion_rate"] 
                                     for ln in self.avg_daily_ridership}
            
            current_evaded_rides = sum(
                self.avg_daily_ridership[ln] * current_evasion_rates[ln]
                for ln in self.avg_daily_ridership
            )
            current_paid_rides = total_daily_rides - current_evaded_rides
            
            # Track improvements
            rides_from_gating = 0
            rides_from_enforcement = 0
            
            # 1. Apply gating effect (reduces ungated evasion by ~85%)
            if gate_all:
                for ln in self.avg_daily_ridership:
                    ln_rides = self.avg_daily_ridership[ln]
                    ln_evasion = current_evasion_rates[ln]
                    ln_evaded = ln_rides * ln_evasion
                    
                    # Green lines have ungated stations
                    if "Green" in ln:
                        gating_recovery = ln_evaded * 0.85  # 85% reduction
                        rides_from_gating += gating_recovery
            
            # 2. Apply enforcement effect on remaining evasion
            remaining_evaded = current_evaded_rides - rides_from_gating
            if enforcement_reduction > 0:
                rides_from_enforcement = remaining_evaded * enforcement_reduction
            
            total_rides_recovered = rides_from_gating + rides_from_enforcement
            new_paid_rides = current_paid_rides + total_rides_recovered
            
            # 3. Apply fare increase with elasticity
            new_fare = self.fare_price * (1 + fare_increase_pct)
            if fare_increase_pct > 0:
                ridership_change = elasticity * fare_increase_pct
                rides_lost_elasticity = new_paid_rides * abs(ridership_change)
                new_paid_rides = new_paid_rides * (1 + ridership_change)
            else:
                rides_lost_elasticity = 0
            
            # Calculate revenues
            current_daily_revenue = current_paid_rides * self.fare_price
            new_daily_revenue = new_paid_rides * new_fare
            daily_change = new_daily_revenue - current_daily_revenue
            annual_change = daily_change * 252
            
            # Calculate costs
            gating_capital_cost = 54 * 500000 if gate_all else 0  # $500K per station
            enforcement_daily_cost = enforcement_reduction * 50000 if enforcement_reduction > 0 else 0
            enforcement_annual_cost = enforcement_daily_cost * 252
            
            net_annual_benefit = annual_change - enforcement_annual_cost
            payback_years = gating_capital_cost / net_annual_benefit if net_annual_benefit > 0 else float('inf')
            
            return {
                "scenario": "combined",
                "description": self._build_combined_description(params),
                "params": params,
                
                # Revenue metrics
                "current_daily_revenue": current_daily_revenue,
                "new_daily_revenue": new_daily_revenue,
                "daily_revenue_change": daily_change,
                "annual_revenue_change": annual_change,
                "annual_improvement": annual_change,  # Alias for compatibility
                
                # Ridership metrics
                "current_paid_rides": current_paid_rides,
                "new_paid_rides": new_paid_rides,
                "rides_from_gating": rides_from_gating,
                "rides_from_enforcement": rides_from_enforcement,
                "rides_recovered": total_rides_recovered,
                "rides_lost_to_elasticity": rides_lost_elasticity,
                "net_ridership_change": total_rides_recovered - rides_lost_elasticity,
                
                # Fare metrics
                "current_fare": self.fare_price,
                "new_fare": new_fare,
                
                # Cost metrics
                "gating_capital_cost": gating_capital_cost,
                "enforcement_annual_cost": enforcement_annual_cost,
                "net_annual_benefit": net_annual_benefit,
                "payback_years": payback_years,
                
                # Breakdown
                "breakdown": {
                    "revenue_from_gating": rides_from_gating * new_fare * 252,
                    "revenue_from_enforcement": rides_from_enforcement * new_fare * 252,
                    "revenue_from_fare_increase": (new_fare - self.fare_price) * (current_paid_rides + total_rides_recovered) * 252 if fare_increase_pct > 0 else 0,
                    "revenue_lost_to_elasticity": -rides_lost_elasticity * new_fare * 252,
                }
            }
        
        else:
            return {"error": f"Unknown scenario: {scenario_name}"}
    
    def _build_combined_description(self, params: dict) -> str:
        """Build description string for combined scenario."""
        parts = []
        if params.get("gate_all"):
            parts.append("Gate all stops")
        if params.get("enforcement_reduction", 0) > 0:
            parts.append(f"Enforcement +{params['enforcement_reduction']:.0%}")
        if params.get("fare_increase_pct", 0) > 0:
            parts.append(f"Fare +{params['fare_increase_pct']:.0%}")
        return " + ".join(parts) if parts else "No interventions"
    
    def project_deficit(self, years: int = 5, scenario: str = "baseline") -> pd.DataFrame:
        """
        Project MBTA deficit over time under different scenarios.
        
        Args:
            years: Number of years to project
            scenario: Scenario to apply
            
        Returns:
            DataFrame with yearly projections
        """
        # Growth rates (from MBTA budget forecasts)
        expense_growth_rate = 0.07  # 7% annual expense growth
        revenue_growth_rate = 0.056  # 5.6% revenue growth
        
        # Current state
        current_expenses = self.baseline_financials["annual_operating_budget"]
        current_revenue = current_expenses * 0.8  # Rough estimate of total revenue (incl subsidies)
        
        scenario_result = self.run_scenario(scenario)
        
        projections = []
        
        for year in range(years + 1):
            year_label = 2024 + year
            
            projected_expenses = current_expenses * ((1 + expense_growth_rate) ** year)
            projected_revenue = current_revenue * ((1 + revenue_growth_rate) ** year)
            
            # Add scenario improvement if applicable
            if "annual_improvement" in scenario_result:
                projected_revenue += scenario_result["annual_improvement"]
            elif "annual_revenue_change" in scenario_result:
                projected_revenue += scenario_result["annual_revenue_change"]
            
            deficit = projected_expenses - projected_revenue
            
            projections.append({
                "year": year_label,
                "expenses": projected_expenses,
                "revenue": projected_revenue,
                "deficit": deficit,
                "deficit_millions": deficit / 1e6,
            })
        
        return pd.DataFrame(projections)
    
    def generate_report(self) -> str:
        """
        Generate a comprehensive analysis report.
        
        Returns:
            Formatted report string
        """
        report = []
        report.append("=" * 60)
        report.append("MBTA REVENUE FORECASTING & FARE OPTIMIZATION MODEL")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        report.append("")
        
        # Current state
        report.append("1. CURRENT STATE ANALYSIS")
        report.append("-" * 40)
        
        loss_data = self.calculate_daily_revenue_loss()
        
        report.append(f"Total daily evaded rides: {loss_data['total_evaded_rides']:,.0f}")
        report.append(f"Total daily revenue loss: ${loss_data['total_daily_loss']:,.2f}")
        report.append(f"Estimated annual loss: ${loss_data['annual_loss_estimate']:,.2f}")
        report.append(f"  ({loss_data['annual_loss_estimate']/1e6:.1f} million)")
        report.append("")
        
        report.append("By Line:")
        for line, data in loss_data["by_line"].items():
            report.append(f"  {line}:")
            report.append(f"    Evasion rate: {data['evasion_rate']:.1%}")
            report.append(f"    Daily loss: ${data['daily_revenue_loss']:,.2f}")
            report.append(f"    Ungated stops: {data['ungated_stations']}")
        report.append("")
        
        # Scenarios
        report.append("2. SCENARIO ANALYSIS")
        report.append("-" * 40)
        
        scenarios = ["baseline", "gate_all", "increase_enforcement", "fare_increase", "dynamic_pricing"]
        
        for scenario in scenarios:
            params = {"reduction_pct": 0.50} if scenario == "increase_enforcement" else {}
            params = {"increase_pct": 0.10} if scenario == "fare_increase" else params
            
            result = self.run_scenario(scenario, params)
            report.append(f"\n{scenario.upper()}:")
            report.append(f"  {result.get('description', 'N/A')}")
            
            if "annual_improvement" in result:
                report.append(f"  Annual improvement: ${result['annual_improvement']:,.2f}")
                report.append(f"    ({result['annual_improvement']/1e6:.1f} million)")
            if "annual_revenue_change" in result:
                report.append(f"  Annual revenue change: ${result['annual_revenue_change']:,.2f}")
        
        report.append("")
        
        # Deficit projection
        report.append("3. DEFICIT PROJECTION (5 years)")
        report.append("-" * 40)
        
        df = self.project_deficit(years=5, scenario="gate_all")
        report.append(df.to_string(index=False))
        report.append("")
        
        # Recommendations
        report.append("4. RECOMMENDATIONS")
        report.append("-" * 40)
        report.append("1. Prioritize gating high-evasion Green Line E stations (Heath St → Northeastern)")
        report.append("2. Increase fare enforcement during university peak hours")
        report.append("3. Consider pilot dynamic pricing on Green Line")
        report.append("4. Target student corridors for CharlieCard adoption campaigns")
        report.append("")
        
        report.append("=" * 60)
        
        return "\n".join(report)


if __name__ == "__main__":
    model = MBTARevenueModel()
    
    # Generate and print report
    report = model.generate_report()
    print(report)
    
    # Save report
    with open("outputs/revenue_analysis_report.txt", "w") as f:
        f.write(report)
    
    print("\nReport saved to outputs/revenue_analysis_report.txt")
