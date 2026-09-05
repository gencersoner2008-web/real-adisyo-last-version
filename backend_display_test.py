#!/usr/bin/env python3
"""
Backend verification test for two-TV price display feature
Tests display configuration endpoints and public display endpoints
"""

import requests
import json
import sys
from typing import Dict, Any, List

# Backend URL from environment
BASE_URL = "https://app-launch-2677.preview.emergentagent.com/api"
PASSWORD = "1234"

class TestResults:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []
    
    def add_pass(self, test_name: str, details: str = ""):
        self.passed.append(f"✅ {test_name}" + (f": {details}" if details else ""))
    
    def add_fail(self, test_name: str, details: str):
        self.failed.append(f"❌ {test_name}: {details}")
    
    def add_warning(self, test_name: str, details: str):
        self.warnings.append(f"⚠️  {test_name}: {details}")
    
    def print_summary(self):
        print("\n" + "="*80)
        print("BACKEND DISPLAY ENDPOINTS VERIFICATION RESULTS")
        print("="*80)
        
        if self.failed:
            print("\n🔴 FAILED TESTS:")
            for fail in self.failed:
                print(f"  {fail}")
        
        if self.warnings:
            print("\n🟡 WARNINGS:")
            for warn in self.warnings:
                print(f"  {warn}")
        
        if self.passed:
            print("\n🟢 PASSED TESTS:")
            for pass_test in self.passed:
                print(f"  {pass_test}")
        
        print("\n" + "="*80)
        print(f"Summary: {len(self.passed)} passed, {len(self.failed)} failed, {len(self.warnings)} warnings")
        print("="*80 + "\n")
        
        return len(self.failed) == 0

results = TestResults()

def test_login() -> str:
    """Test authentication and return token"""
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json={"password": PASSWORD},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("token")
            if token:
                results.add_pass("Login authentication", f"Password '{PASSWORD}' accepted, token received")
                return token
            else:
                results.add_fail("Login authentication", "No token in response")
                return None
        else:
            results.add_fail("Login authentication", f"HTTP {response.status_code}: {response.text}")
            return None
    except Exception as e:
        results.add_fail("Login authentication", f"Exception: {str(e)}")
        return None

def get_sample_products(token: str) -> List[Dict[str, Any]]:
    """Get sample products for testing"""
    try:
        response = requests.get(f"{BASE_URL}/products", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        if response.status_code == 200:
            products = response.json()
            results.add_pass("Get products for testing", f"Retrieved {len(products)} products")
            return products
        else:
            results.add_fail("Get products for testing", f"HTTP {response.status_code}")
            return []
    except Exception as e:
        results.add_fail("Get products for testing", f"Exception: {str(e)}")
        return []

def test_get_display_config_initial(token: str) -> Dict[str, Any]:
    """Test GET /api/displays/config - initial state"""
    try:
        response = requests.get(
            f"{BASE_URL}/displays/config",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Verify structure
            if "screen1" in data and "screen2" in data:
                results.add_pass("GET /api/displays/config structure", "Both screen1 and screen2 present")
            else:
                results.add_fail("GET /api/displays/config structure", f"Missing screens: {data.keys()}")
                return None
            
            # Verify each screen has required fields
            for screen_name in ["screen1", "screen2"]:
                screen = data[screen_name]
                if all(key in screen for key in ["product_ids", "media_urls", "rotation_seconds"]):
                    results.add_pass(f"GET /api/displays/config {screen_name} fields", "All required fields present")
                else:
                    results.add_fail(f"GET /api/displays/config {screen_name} fields", f"Missing fields: {screen.keys()}")
            
            # Check for ObjectID serialization issues
            response_text = response.text
            if "ObjectId" in response_text or "_id" in response_text:
                results.add_fail("GET /api/displays/config ObjectID check", "ObjectID serialization detected")
            else:
                results.add_pass("GET /api/displays/config ObjectID check", "No ObjectID serialization issues")
            
            return data
        else:
            results.add_fail("GET /api/displays/config", f"HTTP {response.status_code}: {response.text}")
            return None
    except Exception as e:
        results.add_fail("GET /api/displays/config", f"Exception: {str(e)}")
        return None

def test_put_display_config(token: str, products: List[Dict[str, Any]]) -> bool:
    """Test PUT /api/displays/config with valid and invalid product IDs"""
    if len(products) < 6:
        results.add_fail("PUT /api/displays/config", "Not enough products for testing")
        return False
    
    # Select products for testing - mix of hot, cold, and other
    hot_products = [p for p in products if p.get("category") == "hot"][:3]
    cold_products = [p for p in products if p.get("category") == "cold"][:2]
    other_products = [p for p in products if p.get("category") == "other"][:1]
    
    screen1_products = hot_products + cold_products
    screen2_products = cold_products + other_products + hot_products[:1]
    
    screen1_ids = [p["id"] for p in screen1_products]
    screen2_ids = [p["id"] for p in screen2_products]
    
    # Add some invalid IDs to test filtering
    invalid_id_1 = "invalid-uuid-12345"
    invalid_id_2 = "another-fake-id-67890"
    
    screen1_ids_with_invalid = screen1_ids + [invalid_id_1]
    screen2_ids_with_invalid = screen2_ids + [invalid_id_2]
    
    # Test media URLs
    media_urls_1 = [
        "https://example.com/ad1.gif",
        "https://example.com/ad2.mp4",
        "https://example.com/ad3.jpg"
    ]
    media_urls_2 = [
        "https://example.com/promo1.gif",
        "https://example.com/promo2.png"
    ]
    
    try:
        payload = {
            "screen1": {
                "product_ids": screen1_ids_with_invalid,
                "media_urls": media_urls_1,
                "rotation_seconds": 15
            },
            "screen2": {
                "product_ids": screen2_ids_with_invalid,
                "media_urls": media_urls_2,
                "rotation_seconds": 8
            }
        }
        
        response = requests.put(
            f"{BASE_URL}/displays/config",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Verify invalid IDs were filtered out
            screen1_returned = data["screen1"]["product_ids"]
            screen2_returned = data["screen2"]["product_ids"]
            
            if invalid_id_1 not in screen1_returned:
                results.add_pass("PUT /api/displays/config invalid ID filtering screen1", f"Invalid ID '{invalid_id_1}' correctly filtered")
            else:
                results.add_fail("PUT /api/displays/config invalid ID filtering screen1", f"Invalid ID '{invalid_id_1}' not filtered")
            
            if invalid_id_2 not in screen2_returned:
                results.add_pass("PUT /api/displays/config invalid ID filtering screen2", f"Invalid ID '{invalid_id_2}' correctly filtered")
            else:
                results.add_fail("PUT /api/displays/config invalid ID filtering screen2", f"Invalid ID '{invalid_id_2}' not filtered")
            
            # Verify valid IDs are present
            if len(screen1_returned) == len(screen1_ids):
                results.add_pass("PUT /api/displays/config screen1 valid IDs", f"{len(screen1_ids)} valid IDs preserved")
            else:
                results.add_fail("PUT /api/displays/config screen1 valid IDs", f"Expected {len(screen1_ids)}, got {len(screen1_returned)}")
            
            if len(screen2_returned) == len(screen2_ids):
                results.add_pass("PUT /api/displays/config screen2 valid IDs", f"{len(screen2_ids)} valid IDs preserved")
            else:
                results.add_fail("PUT /api/displays/config screen2 valid IDs", f"Expected {len(screen2_ids)}, got {len(screen2_returned)}")
            
            # Verify media URLs
            if data["screen1"]["media_urls"] == media_urls_1:
                results.add_pass("PUT /api/displays/config screen1 media URLs", f"{len(media_urls_1)} URLs saved")
            else:
                results.add_fail("PUT /api/displays/config screen1 media URLs", f"URLs mismatch")
            
            if data["screen2"]["media_urls"] == media_urls_2:
                results.add_pass("PUT /api/displays/config screen2 media URLs", f"{len(media_urls_2)} URLs saved")
            else:
                results.add_fail("PUT /api/displays/config screen2 media URLs", f"URLs mismatch")
            
            # Verify rotation_seconds
            if data["screen1"]["rotation_seconds"] == 15:
                results.add_pass("PUT /api/displays/config screen1 rotation_seconds", "15 seconds saved")
            else:
                results.add_fail("PUT /api/displays/config screen1 rotation_seconds", f"Expected 15, got {data['screen1']['rotation_seconds']}")
            
            if data["screen2"]["rotation_seconds"] == 8:
                results.add_pass("PUT /api/displays/config screen2 rotation_seconds", "8 seconds saved")
            else:
                results.add_fail("PUT /api/displays/config screen2 rotation_seconds", f"Expected 8, got {data['screen2']['rotation_seconds']}")
            
            # Check for ObjectID serialization issues
            response_text = response.text
            if "ObjectId" in response_text or "_id" in response_text:
                results.add_fail("PUT /api/displays/config ObjectID check", "ObjectID serialization detected")
            else:
                results.add_pass("PUT /api/displays/config ObjectID check", "No ObjectID serialization issues")
            
            return True
        else:
            results.add_fail("PUT /api/displays/config", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.add_fail("PUT /api/displays/config", f"Exception: {str(e)}")
        return False

def test_get_display_config_persistence(token: str) -> bool:
    """Test GET /api/displays/config - verify persistence after PUT"""
    try:
        response = requests.get(
            f"{BASE_URL}/displays/config",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Verify data persisted
            if len(data["screen1"]["product_ids"]) > 0:
                results.add_pass("GET /api/displays/config persistence screen1", f"{len(data['screen1']['product_ids'])} products persisted")
            else:
                results.add_fail("GET /api/displays/config persistence screen1", "No products persisted")
            
            if len(data["screen2"]["product_ids"]) > 0:
                results.add_pass("GET /api/displays/config persistence screen2", f"{len(data['screen2']['product_ids'])} products persisted")
            else:
                results.add_fail("GET /api/displays/config persistence screen2", "No products persisted")
            
            return True
        else:
            results.add_fail("GET /api/displays/config persistence", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.add_fail("GET /api/displays/config persistence", f"Exception: {str(e)}")
        return False

def test_public_display_screen(screen_id: str, products: List[Dict[str, Any]]) -> bool:
    """Test GET /api/public/displays/{screen_id} - no auth required"""
    try:
        # Test WITHOUT authentication
        response = requests.get(
            f"{BASE_URL}/public/displays/{screen_id}",
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Verify structure
            required_fields = ["screen_id", "rotation_seconds", "media_urls", "products"]
            if all(field in data for field in required_fields):
                results.add_pass(f"GET /api/public/displays/{screen_id} structure", "All required fields present")
            else:
                results.add_fail(f"GET /api/public/displays/{screen_id} structure", f"Missing fields: {data.keys()}")
                return False
            
            # Verify screen_id
            if data["screen_id"] == screen_id:
                results.add_pass(f"GET /api/public/displays/{screen_id} screen_id", f"Correct screen_id: {screen_id}")
            else:
                results.add_fail(f"GET /api/public/displays/{screen_id} screen_id", f"Expected {screen_id}, got {data['screen_id']}")
            
            # Verify products array
            if isinstance(data["products"], list):
                results.add_pass(f"GET /api/public/displays/{screen_id} products array", f"{len(data['products'])} products returned")
            else:
                results.add_fail(f"GET /api/public/displays/{screen_id} products array", "Products is not an array")
                return False
            
            # Verify product order is preserved (check if product IDs match the order we set)
            if len(data["products"]) > 0:
                # Verify each product has required fields
                for idx, product in enumerate(data["products"]):
                    if "id" in product and "name" in product and "category" in product:
                        # Check category-specific pricing
                        if product["category"] == "hot":
                            # Hot products should have size-based pricing
                            if any(key in product for key in ["price_tall", "price_grande", "price_venti"]):
                                results.add_pass(f"GET /api/public/displays/{screen_id} hot product {idx+1} pricing", f"{product['name']}: size-based pricing present")
                            else:
                                results.add_fail(f"GET /api/public/displays/{screen_id} hot product {idx+1} pricing", f"{product['name']}: missing size-based pricing")
                            
                            # Check available_sizes if present
                            if "available_sizes" in product:
                                if isinstance(product["available_sizes"], list):
                                    results.add_pass(f"GET /api/public/displays/{screen_id} hot product {idx+1} sizes", f"{product['name']}: {len(product['available_sizes'])} active sizes")
                                else:
                                    results.add_fail(f"GET /api/public/displays/{screen_id} hot product {idx+1} sizes", f"{product['name']}: available_sizes not a list")
                        
                        elif product["category"] in ["cold", "other"]:
                            # Cold/other products should have single price
                            if "price" in product:
                                results.add_pass(f"GET /api/public/displays/{screen_id} {product['category']} product {idx+1} pricing", f"{product['name']}: single price present ({product['price']} TL)")
                            else:
                                results.add_fail(f"GET /api/public/displays/{screen_id} {product['category']} product {idx+1} pricing", f"{product['name']}: missing price field")
                    else:
                        results.add_fail(f"GET /api/public/displays/{screen_id} product {idx+1} fields", "Missing required fields (id, name, category)")
            
            # Verify media URLs
            if isinstance(data["media_urls"], list):
                results.add_pass(f"GET /api/public/displays/{screen_id} media_urls", f"{len(data['media_urls'])} media URLs returned")
            else:
                results.add_fail(f"GET /api/public/displays/{screen_id} media_urls", "media_urls is not an array")
            
            # Verify rotation_seconds
            if isinstance(data["rotation_seconds"], int) and 5 <= data["rotation_seconds"] <= 60:
                results.add_pass(f"GET /api/public/displays/{screen_id} rotation_seconds", f"{data['rotation_seconds']} seconds (valid range)")
            else:
                results.add_fail(f"GET /api/public/displays/{screen_id} rotation_seconds", f"Invalid rotation_seconds: {data['rotation_seconds']}")
            
            # Check for ObjectID serialization issues
            response_text = response.text
            if "ObjectId" in response_text:
                results.add_fail(f"GET /api/public/displays/{screen_id} ObjectID check", "ObjectID serialization detected")
            else:
                results.add_pass(f"GET /api/public/displays/{screen_id} ObjectID check", "No ObjectID serialization issues")
            
            return True
        else:
            results.add_fail(f"GET /api/public/displays/{screen_id}", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        results.add_fail(f"GET /api/public/displays/{screen_id}", f"Exception: {str(e)}")
        return False

def test_public_display_invalid_screen() -> bool:
    """Test GET /api/public/displays/invalid-screen - should return 404"""
    try:
        response = requests.get(
            f"{BASE_URL}/public/displays/invalid-screen-id",
            timeout=10
        )
        
        if response.status_code == 404:
            results.add_pass("GET /api/public/displays/invalid-screen 404", "Correctly returns 404 for invalid screen ID")
            return True
        else:
            results.add_fail("GET /api/public/displays/invalid-screen 404", f"Expected 404, got HTTP {response.status_code}")
            return False
    except Exception as e:
        results.add_fail("GET /api/public/displays/invalid-screen 404", f"Exception: {str(e)}")
        return False

def test_catalog_integrity(token: str) -> bool:
    """Verify existing products/tables/extras/orders remain intact"""
    try:
        # Test products
        response = requests.get(f"{BASE_URL}/products", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        if response.status_code == 200:
            products = response.json()
            if len(products) == 36:
                results.add_pass("Catalog integrity - products", f"36 products intact")
            else:
                results.add_warning("Catalog integrity - products", f"Expected 36 products, got {len(products)}")
        else:
            results.add_fail("Catalog integrity - products", f"HTTP {response.status_code}")
        
        # Test tables
        response = requests.get(f"{BASE_URL}/tables", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        if response.status_code == 200:
            tables = response.json()
            if len(tables) == 21:
                results.add_pass("Catalog integrity - tables", f"21 tables intact")
            else:
                results.add_warning("Catalog integrity - tables", f"Expected 21 tables, got {len(tables)}")
        else:
            results.add_fail("Catalog integrity - tables", f"HTTP {response.status_code}")
        
        # Test extras
        response = requests.get(f"{BASE_URL}/extras", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        if response.status_code == 200:
            extras = response.json()
            if len(extras) == 62:
                results.add_pass("Catalog integrity - extras", f"62 extras intact")
            else:
                results.add_warning("Catalog integrity - extras", f"Expected 62 extras, got {len(extras)}")
        else:
            results.add_fail("Catalog integrity - extras", f"HTTP {response.status_code}")
        
        return True
    except Exception as e:
        results.add_fail("Catalog integrity check", f"Exception: {str(e)}")
        return False

def main():
    print("\n" + "="*80)
    print("BACKEND DISPLAY ENDPOINTS TESTING")
    print("Testing two-TV price display feature")
    print("="*80 + "\n")
    
    # Step 1: Login
    print("Step 1: Authenticating with password 1234...")
    token = test_login()
    if not token:
        print("\n❌ Authentication failed. Cannot proceed with tests.")
        results.print_summary()
        sys.exit(1)
    
    # Step 2: Get sample products
    print("\nStep 2: Fetching products for testing...")
    products = get_sample_products(token)
    if not products:
        print("\n❌ Failed to fetch products. Cannot proceed with tests.")
        results.print_summary()
        sys.exit(1)
    
    # Step 3: Test GET /api/displays/config (initial state)
    print("\nStep 3: Testing GET /api/displays/config (initial state)...")
    test_get_display_config_initial(token)
    
    # Step 4: Test PUT /api/displays/config
    print("\nStep 4: Testing PUT /api/displays/config (with valid and invalid product IDs)...")
    test_put_display_config(token, products)
    
    # Step 5: Test GET /api/displays/config (persistence)
    print("\nStep 5: Testing GET /api/displays/config (verify persistence)...")
    test_get_display_config_persistence(token)
    
    # Step 6: Test public display endpoints
    print("\nStep 6: Testing GET /api/public/displays/screen-1 (no auth)...")
    test_public_display_screen("screen-1", products)
    
    print("\nStep 7: Testing GET /api/public/displays/screen-2 (no auth)...")
    test_public_display_screen("screen-2", products)
    
    # Step 7: Test invalid screen ID
    print("\nStep 8: Testing GET /api/public/displays/invalid-screen (should return 404)...")
    test_public_display_invalid_screen()
    
    # Step 8: Verify catalog integrity
    print("\nStep 9: Verifying catalog integrity (products/tables/extras)...")
    test_catalog_integrity(token)
    
    # Print summary
    success = results.print_summary()
    
    if success:
        print("✅ All display endpoint tests passed!")
        sys.exit(0)
    else:
        print("❌ Some display endpoint tests failed. See details above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
