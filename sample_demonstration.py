"""
Demonstration script for AI Crop Recommendation Engine
Executes recommendations across multiple agro-climatic scenarios.
"""

import json
from services.crop_recommendation_service import crop_recommendation_service

samples = [
    {
        'title': 'Scenario 1: Rice / Kharif Season / Clayey Soil (High Rainfall & Canal Command)',
        'data': {
            'N': 90.0,
            'P': 42.0,
            'K': 43.0,
            'temperature': 24.0,
            'humidity': 82.0,
            'ph': 6.5,
            'rainfall': 220.0,
            'soil_type': 'Clayey Soil',
            'location': 'Belagavi',
            'season': 'Kharif',
            'irrigation': 'Canal Irrigation',
            'farmer_name': 'Basavaraj Patil'
        }
    },
    {
        'title': 'Scenario 2: Cotton / Kharif Season / Deep Black Cotton Soil (Semi-Arid & Borewell)',
        'data': {
            'N': 120.0,
            'P': 46.0,
            'K': 20.0,
            'temperature': 25.5,
            'humidity': 79.0,
            'ph': 7.1,
            'rainfall': 82.0,
            'soil_type': 'Black Soil',
            'location': 'Gokak',
            'season': 'Kharif',
            'irrigation': 'Borewell',
            'farmer_name': 'Suresh Kulkarni'
        }
    },
    {
        'title': 'Scenario 3: Chickpea / Rabi Winter Season / Sandy Loam (Cool & Rainfed)',
        'data': {
            'N': 40.0,
            'P': 68.0,
            'K': 80.0,
            'temperature': 18.5,
            'humidity': 17.0,
            'ph': 7.3,
            'rainfall': 78.0,
            'soil_type': 'Sandy Loam',
            'location': 'Chikkodi',
            'season': 'Rabi',
            'irrigation': 'Rainfed',
            'farmer_name': 'Mallikarjun'
        }
    },
    {
        'title': 'Scenario 4: High-Risk Stress Scenario (Acidic Soil pH 4.2 + Severe Drought on Rainfed Farm)',
        'data': {
            'N': 85.0,
            'P': 40.0,
            'K': 42.0,
            'temperature': 34.0,
            'humidity': 75.0,
            'ph': 4.2,
            'rainfall': 25.0,
            'soil_type': 'Red Soil',
            'location': 'Athani',
            'season': 'Kharif',
            'irrigation': 'Rainfed',
            'farmer_name': 'Yallappa'
        }
    }
]

def run_demos():
    print("=" * 80)
    print("🌾 AI SMART CROP RECOMMENDATION SYSTEM — ENGINE DEMONSTRATION")
    print("=" * 80)

    for s in samples:
        print("\n" + "#" * 75)
        print(f"👉 {s['title']}")
        print("#" * 75)
        res = crop_recommendation_service.recommend(s['data'], strict=True)
        assert res['success'] is True

        rec_crop = res['recommended_crop']
        primary = res['primary_recommendation']

        print(f"\n[1] PRIMARY RECOMMENDATION: {rec_crop.upper()} ({primary['local_name']})")
        print(f"    Category: {primary['category']}")
        print(f"    Model Statistical Confidence: {primary['model_confidence_percentage']}%")
        print(f"    Agricultural Suitability Score: {primary['suitability_score']}%")
        print(f"    Soil Compatibility: {primary['soil_compatibility']['status']} ({primary['soil_compatibility']['score']}%)")
        print(f"    Weather Compatibility: {primary['weather_compatibility']['status']} ({primary['weather_compatibility']['score']}%)")
        print(f"    Water Requirement: {primary['water_requirement']['water_requirement_level']} ({primary['water_requirement']['seasonal_water_quantity']}) — {primary['water_requirement']['adequacy_status']}")
        print(f"    Growing Season: {primary['growing_season']['match_status']}")

        print("\n[2] TOP 5 SUITABLE CROPS:")
        for cand in res['top_5_recommendations']:
            print(f"    #{cand['rank']} {cand['display_name']} ({cand['local_name']}) | Suitability: {cand['suitability_score']}% | ML Confidence: {cand['model_confidence_percentage']}% | Water: {cand['water_requirement']['water_requirement_level']} | Duration: {cand['basic_farming_information']['duration']}")

        print("\n[3] ALTERNATIVE CROPS & REASONS:")
        for alt in res['alternative_recommendations']:
            print(f"    • {alt['display_name']} ({alt['category']}, {alt['suitability_score']}% suitability):")
            print(f"      Reason: {alt['reason_for_alternative']}")

        print("\n[4] AGRONOMIC EXPLANATION:")
        print(f"    • Soil Nutrients: {res['explanation']['soil_nutrients_explanation']}")
        print(f"    • Weather: {res['explanation']['weather_explanation']}")
        print(f"    • Water: {res['explanation']['water_and_rainfall_explanation']}")
        print(f"    • Soil Type & Season: {res['explanation']['soil_type_explanation']} {res['explanation']['season_explanation']}")
        print(f"    • Summary: {res['explanation']['agronomic_summary']}")

        print("\n[5] BASIC FARMING RISK ANALYSIS:")
        risk = res['risk_analysis']
        print(f"    • Overall Risk: {risk['overall_risk_level']} (Score: {risk['overall_risk_score']}/100)")
        print(f"    • Low Rainfall: {risk['low_rainfall_risk']['level']} -> {risk['low_rainfall_risk']['description']}")
        print(f"      Mitigation: {risk['low_rainfall_risk']['mitigation']}")
        print(f"    • Excess Rainfall: {risk['excess_rainfall_risk']['level']} -> {risk['excess_rainfall_risk']['description']}")
        print(f"      Mitigation: {risk['excess_rainfall_risk']['mitigation']}")
        print(f"    • Temperature Stress: {risk['temperature_risk']['level']} -> {risk['temperature_risk']['description']}")
        print(f"      Mitigation: {risk['temperature_risk']['mitigation']}")
        print(f"    • Soil pH Hazard: {risk['soil_ph_risk']['level']} -> {risk['soil_ph_risk']['description']}")
        print(f"      Mitigation: {risk['soil_ph_risk']['mitigation']}")

if __name__ == '__main__':
    run_demos()
