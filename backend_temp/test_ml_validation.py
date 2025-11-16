"""
Test script for ML Model Validation
Tests the /api/ml/validate endpoint to verify ML model is working correctly
"""

import requests
import json
from pprint import pprint

def test_ml_validation():
    """Test the ML validation endpoint"""
    base_url = "http://localhost:8000"
    
    print("=" * 60)
    print("ML Model Validation Test")
    print("=" * 60)
    
    # Test 1: Check if backend is running
    try:
        response = requests.get(f"{base_url}/api/ml/status", timeout=5)
        if response.status_code == 200:
            print("\n✅ Backend is running")
            status = response.json()
            print(f"   Model trained: {status.get('is_trained', False)}")
            print(f"   Model type: {status.get('model_type', 'N/A')}")
        else:
            print(f"\n❌ Backend returned status code: {response.status_code}")
            return
    except requests.exceptions.ConnectionError:
        print("\n❌ Cannot connect to backend. Is it running?")
        print("   Start backend with: python main.py")
        return
    except Exception as e:
        print(f"\n❌ Error connecting to backend: {e}")
        return
    
    # Test 2: Test validation endpoint
    print("\n" + "=" * 60)
    print("Testing /api/ml/validate endpoint...")
    print("=" * 60)
    
    try:
        response = requests.get(f"{base_url}/api/ml/validate", timeout=30)
        
        if response.status_code == 200:
            validation = response.json()
            
            print("\n📊 Validation Results:")
            print("-" * 60)
            
            # Overall status
            overall = validation.get('overall_status', 'Unknown')
            print(f"\nOverall Status: {overall}")
            
            # Model availability
            model_available = validation.get('model_available', False)
            model_trained = validation.get('model_trained', False)
            print(f"\nModel Available: {'✅ Yes' if model_available else '❌ No'}")
            print(f"Model Trained: {'✅ Yes' if model_trained else '❌ No'}")
            
            # Feature extraction
            feature_extraction = validation.get('feature_extraction_works', False)
            print(f"Feature Extraction: {'✅ Works' if feature_extraction else '❌ Failed'}")
            
            # Feature matching
            feature_matching = validation.get('feature_matching', False)
            print(f"Feature Matching: {'✅ Matched' if feature_matching else '❌ Mismatch'}")
            
            # Prediction
            prediction_works = validation.get('prediction_works', False)
            print(f"Prediction Pipeline: {'✅ Works' if prediction_works else '❌ Failed'}")
            
            # Feature counts
            if 'model_feature_count' in validation:
                print(f"\nModel Feature Count: {validation.get('model_feature_count', 0)}")
            if 'extracted_feature_count' in validation:
                print(f"Extracted Feature Count: {validation.get('extracted_feature_count', 0)}")
            
            # Feature match status
            if 'feature_match_status' in validation:
                print(f"\nFeature Match Status: {validation.get('feature_match_status', 'N/A')}")
            
            # Warnings
            warnings = validation.get('warnings', [])
            if warnings:
                print(f"\n⚠️  Warnings ({len(warnings)}):")
                for warning in warnings[:5]:  # Show first 5
                    print(f"   - {warning}")
            
            # Errors
            errors = validation.get('errors', [])
            if errors:
                print(f"\n❌ Errors ({len(errors)}):")
                for error in errors[:5]:  # Show first 5
                    print(f"   - {error}")
            
            # Recommendations
            recommendations = validation.get('recommendations', [])
            if recommendations:
                print(f"\n💡 Recommendations ({len(recommendations)}):")
                for rec in recommendations[:5]:  # Show first 5
                    print(f"   - {rec}")
            
            # Test prediction
            if 'test_prediction' in validation:
                print(f"\n📈 Test Prediction: {validation.get('test_prediction', 'N/A')}")
            
            # Feature names (first few)
            if 'model_feature_names' in validation and validation['model_feature_names']:
                print(f"\nModel Features (first 10):")
                for i, feat in enumerate(validation['model_feature_names'][:10], 1):
                    print(f"   {i}. {feat}")
            
            if 'extracted_feature_names' in validation and validation['extracted_feature_names']:
                print(f"\nExtracted Features (first 10):")
                for i, feat in enumerate(validation['extracted_feature_names'][:10], 1):
                    print(f"   {i}. {feat}")
            
            print("\n" + "=" * 60)
            print("Full Validation Response:")
            print("=" * 60)
            pprint(validation, width=80, depth=3)
            
        elif response.status_code == 404:
            print("\n❌ Endpoint not found. Backend may need to be restarted.")
            print("   The /api/ml/validate endpoint was added recently.")
            print("   Please restart the backend: Ctrl+C and run 'python main.py' again")
        else:
            print(f"\n❌ Validation endpoint returned status code: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out. The validation test may be taking too long.")
    except Exception as e:
        print(f"\n❌ Error testing validation endpoint: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ml_validation()

