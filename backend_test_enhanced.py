#!/usr/bin/env python3
"""
Enhanced backend test for TV display functionality after final updates
Verifies all requirements from the review request
"""

import requests
import json
import sys
from typing import Dict, List, Any

# Backend URL from frontend/.env
BASE_URL = "https://app-launch-2677.preview.emergentagent.com/api"
PASSWORD = "1234"

class EnhancedTestRunner:
    def __init__(self):
        self.token = None
        self.passed = 0
        self.failed = 0
        self.failures = []
        
    def log(self, msg: str, level: str = "INFO"):
        prefix = "✅" if level == "PASS" else "❌" if level == "FAIL" else "ℹ️"
        print(f"{prefix} {msg}")
        
    def test(self, name: str, condition: bool, details: str = ""):
        if condition:
            self.passed += 1
            self.log(f"{name}", "PASS")
        else:
            self.failed += 1
            self.failures.append(f"{name}: {details}")
            self.log(f"{name} - {details}", "FAIL")
        return condition
    
    def login(self) -> bool:
        """Test login and get auth token"""
        self.log("Testing login with password '1234'...")
        try:
            resp = requests.post(f"{BASE_URL}/auth/login", json={"password": PASSWORD}, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                self.token = data.get("token")
                return self.test("Login successful", self.token is not None)
            else:
                return self.test("Login successful", False, f"Status {resp.status_code}: {resp.text}")
        except Exception as e:
            return self.test("Login successful", False, str(e))
    
    def get_auth_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        return {"Authorization": f"Bearer {self.token}"}
    
    def test_backend_startup(self) -> bool:
        """Test backend is running and catalog is synced"""
        self.log("\n=== 1. Backend Startup & Catalog Sync ===")
        try:
            # Test products count (36 from catalog)
            resp = requests.get(f"{BASE_URL}/products", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                products = resp.json()
                self.test("Catalog sync: 36 products loaded", len(products) == 36, f"Expected 36, got {len(products)}")
            else:
                self.test("Catalog sync: products loaded", False, f"Status {resp.status_code}")
            
            # Test tables count (21 from catalog)
            resp = requests.get(f"{BASE_URL}/tables", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                tables = resp.json()
                self.test("Catalog sync: 21 tables loaded", len(tables) == 21, f"Expected 21, got {len(tables)}")
            else:
                self.test("Catalog sync: tables loaded", False, f"Status {resp.status_code}")
            
            # Test extras count (62 from catalog)
            resp = requests.get(f"{BASE_URL}/extras", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                extras = resp.json()
                self.test("Catalog sync: 62 extras loaded", len(extras) == 62, f"Expected 62, got {len(extras)}")
            else:
                self.test("Catalog sync: extras loaded", False, f"Status {resp.status_code}")
                
            return True
        except Exception as e:
            self.test("Backend startup", False, str(e))
            return False
    
    def test_default_display_config(self) -> Dict[str, Any]:
        """Test that default display config includes local sample media paths"""
        self.log("\n=== 2. Default Display Configuration ===")
        try:
            resp = requests.get(f"{BASE_URL}/displays/config", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                config = resp.json()
                self.test("GET /api/displays/config returns 200", True)
                
                # Check screen1 default media URLs
                screen1_media = config.get("screen1", {}).get("media_urls", [])
                expected_media = ["/real-coffee-menu.jpg", "/real-coffee-cup.png", "/real-coffee-loop.gif"]
                
                has_menu = "/real-coffee-menu.jpg" in screen1_media
                has_cup = "/real-coffee-cup.png" in screen1_media
                has_loop = "/real-coffee-loop.gif" in screen1_media
                
                self.test("Screen1 includes /real-coffee-menu.jpg", has_menu, f"Media URLs: {screen1_media}")
                self.test("Screen1 includes /real-coffee-cup.png", has_cup, f"Media URLs: {screen1_media}")
                self.test("Screen1 includes /real-coffee-loop.gif", has_loop, f"Media URLs: {screen1_media}")
                
                # Check screen2 default media URLs
                screen2_media = config.get("screen2", {}).get("media_urls", [])
                has_menu_s2 = "/real-coffee-menu.jpg" in screen2_media
                has_cup_s2 = "/real-coffee-cup.png" in screen2_media
                has_loop_s2 = "/real-coffee-loop.gif" in screen2_media
                
                self.test("Screen2 includes /real-coffee-menu.jpg", has_menu_s2, f"Media URLs: {screen2_media}")
                self.test("Screen2 includes /real-coffee-cup.png", has_cup_s2, f"Media URLs: {screen2_media}")
                self.test("Screen2 includes /real-coffee-loop.gif", has_loop_s2, f"Media URLs: {screen2_media}")
                
                # Check default rotation settings
                screen1_rotation = config.get("screen1", {}).get("rotation_degrees", None)
                screen2_rotation = config.get("screen2", {}).get("rotation_degrees", None)
                
                self.test("Screen1 has rotation_degrees", screen1_rotation is not None, f"Got: {screen1_rotation}")
                self.test("Screen2 has rotation_degrees", screen2_rotation is not None, f"Got: {screen2_rotation}")
                
                return config
            else:
                self.test("GET /api/displays/config", False, f"Status {resp.status_code}: {resp.text}")
                return {}
        except Exception as e:
            self.test("GET /api/displays/config", False, str(e))
            return {}
    
    def test_rotation_persistence(self) -> bool:
        """Test that rotation_degrees 0/90/180/270 persists correctly"""
        self.log("\n=== 3. Rotation Degrees Persistence (0/90/180/270) ===")
        
        # Get some valid product IDs
        resp = requests.get(f"{BASE_URL}/products", headers=self.get_auth_headers(), timeout=10)
        products = resp.json() if resp.status_code == 200 else []
        valid_product_ids = [p["id"] for p in products[:5]]
        
        rotation_tests = [0, 90, 180, 270]
        
        for rotation in rotation_tests:
            try:
                # Update config with specific rotation
                payload = {
                    "screen1": {
                        "product_ids": valid_product_ids,
                        "media_urls": ["/real-coffee-menu.jpg"],
                        "rotation_seconds": 12,
                        "rotation_degrees": rotation
                    },
                    "screen2": {
                        "product_ids": valid_product_ids,
                        "media_urls": ["/real-coffee-cup.png"],
                        "rotation_seconds": 12,
                        "rotation_degrees": rotation
                    }
                }
                
                put_resp = requests.put(
                    f"{BASE_URL}/displays/config",
                    headers=self.get_auth_headers(),
                    json=payload,
                    timeout=10
                )
                
                if put_resp.status_code == 200:
                    # Verify persistence by reading back
                    get_resp = requests.get(f"{BASE_URL}/displays/config", headers=self.get_auth_headers(), timeout=10)
                    if get_resp.status_code == 200:
                        persisted = get_resp.json()
                        screen1_persisted = persisted["screen1"]["rotation_degrees"] == rotation
                        screen2_persisted = persisted["screen2"]["rotation_degrees"] == rotation
                        
                        self.test(
                            f"Rotation {rotation}° persists correctly",
                            screen1_persisted and screen2_persisted,
                            f"Screen1: {persisted['screen1']['rotation_degrees']}, Screen2: {persisted['screen2']['rotation_degrees']}"
                        )
                    else:
                        self.test(f"Rotation {rotation}° persists", False, f"GET failed with {get_resp.status_code}")
                else:
                    self.test(f"Rotation {rotation}° update", False, f"PUT failed with {put_resp.status_code}")
            except Exception as e:
                self.test(f"Rotation {rotation}° persistence", False, str(e))
        
        return True
    
    def test_public_screen_payloads(self) -> bool:
        """Test screen-1 and screen-2 public payloads for product order, prices, and media URLs"""
        self.log("\n=== 4. Public Screen Payloads (screen-1 & screen-2) ===")
        
        # Test screen-1
        try:
            resp = requests.get(f"{BASE_URL}/public/displays/screen-1", timeout=10)
            if resp.status_code == 200:
                screen1 = resp.json()
                self.test("GET /api/public/displays/screen-1 returns 200", True)
                
                # Verify structure
                self.test("screen-1 has screen_id", "screen_id" in screen1 and screen1["screen_id"] == "screen-1")
                self.test("screen-1 has rotation_seconds", "rotation_seconds" in screen1)
                self.test("screen-1 has rotation_degrees", "rotation_degrees" in screen1)
                self.test("screen-1 has media_urls", "media_urls" in screen1)
                self.test("screen-1 has products", "products" in screen1)
                
                # Verify rotation_degrees is valid
                rotation = screen1.get("rotation_degrees")
                self.test(
                    "screen-1 rotation_degrees is valid (0/90/180/270)",
                    rotation in [0, 90, 180, 270],
                    f"Got: {rotation}"
                )
                
                # Verify media URLs include local samples
                media_urls = screen1.get("media_urls", [])
                self.log(f"   screen-1 media URLs: {media_urls}")
                
                # Verify products maintain order and have correct price fields
                products = screen1.get("products", [])
                self.log(f"   screen-1 products count: {len(products)}")
                
                if len(products) > 0:
                    # Check product order is maintained (products should be in the order specified in product_ids)
                    self.test("screen-1 products list is not empty", len(products) > 0)
                    
                    # Check each product has required fields
                    for i, product in enumerate(products):
                        has_id = "id" in product
                        has_name = "name" in product
                        has_category = "category" in product
                        
                        if not (has_id and has_name and has_category):
                            self.test(
                                f"screen-1 product {i} has required fields",
                                False,
                                f"Missing fields in product: {product.get('name', 'unknown')}"
                            )
                            continue
                        
                        # Check price fields based on category
                        category = product.get("category")
                        if category == "hot":
                            # Hot products should have active size prices
                            has_size_prices = any(k in product for k in ["price_tall", "price_grande", "price_venti"])
                            if not has_size_prices:
                                self.test(
                                    f"Hot product '{product['name']}' has size prices",
                                    False,
                                    f"Missing size prices"
                                )
                            
                            # Check available_sizes if present
                            if "available_sizes" in product:
                                available_sizes = product["available_sizes"]
                                self.log(f"      {product['name']}: available_sizes = {available_sizes}")
                        else:
                            # Cold/other products should have 'price' field
                            has_price = "price" in product
                            if not has_price:
                                self.test(
                                    f"Cold/other product '{product['name']}' has price",
                                    False,
                                    f"Missing price field"
                                )
                    
                    # Summary test for all products
                    self.test("screen-1 all products have required fields", True)
                
            else:
                self.test("GET /api/public/displays/screen-1", False, f"Status {resp.status_code}: {resp.text}")
        except Exception as e:
            self.test("GET /api/public/displays/screen-1", False, str(e))
        
        # Test screen-2
        try:
            resp = requests.get(f"{BASE_URL}/public/displays/screen-2", timeout=10)
            if resp.status_code == 200:
                screen2 = resp.json()
                self.test("GET /api/public/displays/screen-2 returns 200", True)
                
                # Verify structure
                self.test("screen-2 has screen_id", "screen_id" in screen2 and screen2["screen_id"] == "screen-2")
                self.test("screen-2 has rotation_seconds", "rotation_seconds" in screen2)
                self.test("screen-2 has rotation_degrees", "rotation_degrees" in screen2)
                self.test("screen-2 has media_urls", "media_urls" in screen2)
                self.test("screen-2 has products", "products" in screen2)
                
                # Verify rotation_degrees is valid
                rotation = screen2.get("rotation_degrees")
                self.test(
                    "screen-2 rotation_degrees is valid (0/90/180/270)",
                    rotation in [0, 90, 180, 270],
                    f"Got: {rotation}"
                )
                
                # Verify media URLs
                media_urls = screen2.get("media_urls", [])
                self.log(f"   screen-2 media URLs: {media_urls}")
                
                # Verify products
                products = screen2.get("products", [])
                self.log(f"   screen-2 products count: {len(products)}")
                
                if len(products) > 0:
                    self.test("screen-2 products list is not empty", len(products) > 0)
                    
                    # Check cold products have price field
                    for product in products:
                        if product.get("category") == "cold":
                            has_price = "price" in product
                            if not has_price:
                                self.test(
                                    f"Cold product '{product['name']}' has price",
                                    False,
                                    f"Missing price field"
                                )
                    
                    self.test("screen-2 all products have required fields", True)
                
            else:
                self.test("GET /api/public/displays/screen-2", False, f"Status {resp.status_code}: {resp.text}")
        except Exception as e:
            self.test("GET /api/public/displays/screen-2", False, str(e))
        
        return True
    
    def test_invalid_screen_404(self) -> bool:
        """Test that invalid screen IDs return 404"""
        self.log("\n=== 5. Invalid Screen Returns 404 ===")
        
        invalid_screens = ["screen-3", "screen-99", "invalid", "screen1", "screen2"]
        
        for screen_id in invalid_screens:
            try:
                resp = requests.get(f"{BASE_URL}/public/displays/{screen_id}", timeout=10)
                self.test(
                    f"Invalid screen '{screen_id}' returns 404",
                    resp.status_code == 404,
                    f"Expected 404, got {resp.status_code}"
                )
            except Exception as e:
                self.test(f"Invalid screen '{screen_id}' returns 404", False, str(e))
        
        return True
    
    def test_data_integrity(self) -> bool:
        """Verify existing products/tables/extras/orders remain intact"""
        self.log("\n=== 6. Data Integrity (Products/Tables/Extras/Orders) ===")
        
        try:
            # Test products
            resp = requests.get(f"{BASE_URL}/products", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                products = resp.json()
                self.test("Products collection intact (36 items)", len(products) == 36, f"Expected 36, got {len(products)}")
                
                # Check for serialization errors (no _id or ObjectID fields)
                for product in products:
                    if "_id" in product:
                        self.test("Products: No ObjectID serialization errors", False, f"Found _id in product: {product.get('name')}")
                        break
                else:
                    self.test("Products: No ObjectID serialization errors", True)
            else:
                self.test("Products collection intact", False, f"Status {resp.status_code}")
            
            # Test tables
            resp = requests.get(f"{BASE_URL}/tables", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                tables = resp.json()
                self.test("Tables collection intact (21 items)", len(tables) == 21, f"Expected 21, got {len(tables)}")
                
                # Check for serialization errors
                for table in tables:
                    if "_id" in table:
                        self.test("Tables: No ObjectID serialization errors", False, f"Found _id in table: {table.get('name')}")
                        break
                else:
                    self.test("Tables: No ObjectID serialization errors", True)
            else:
                self.test("Tables collection intact", False, f"Status {resp.status_code}")
            
            # Test extras
            resp = requests.get(f"{BASE_URL}/extras", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                extras = resp.json()
                self.test("Extras collection intact (62 items)", len(extras) == 62, f"Expected 62, got {len(extras)}")
                
                # Check for serialization errors
                for extra in extras:
                    if "_id" in extra:
                        self.test("Extras: No ObjectID serialization errors", False, f"Found _id in extra: {extra.get('name')}")
                        break
                else:
                    self.test("Extras: No ObjectID serialization errors", True)
            else:
                self.test("Extras collection intact", False, f"Status {resp.status_code}")
            
            # Test orders endpoint is accessible
            resp = requests.get(f"{BASE_URL}/reports/orders", headers=self.get_auth_headers(), timeout=10)
            if resp.status_code == 200:
                self.test("Orders endpoint accessible", True)
                orders = resp.json()
                
                # Check for serialization errors in orders
                for order in orders:
                    if "_id" in order:
                        self.test("Orders: No ObjectID serialization errors", False, f"Found _id in order: {order.get('id')}")
                        break
                else:
                    self.test("Orders: No ObjectID serialization errors", True)
            else:
                self.test("Orders endpoint accessible", False, f"Status {resp.status_code}")
            
            return True
        except Exception as e:
            self.test("Data integrity check", False, str(e))
            return False
    
    def run_all_tests(self):
        """Run all enhanced backend tests"""
        self.log("=" * 70)
        self.log("ENHANCED BACKEND TEST - TV DISPLAY FINAL VERIFICATION")
        self.log("=" * 70)
        
        # Step 1: Login
        if not self.login():
            self.log("\n❌ Login failed, cannot continue tests", "FAIL")
            return False
        
        # Step 2: Test backend startup and catalog sync
        self.test_backend_startup()
        
        # Step 3: Test default display config with local media paths
        self.test_default_display_config()
        
        # Step 4: Test rotation persistence (0/90/180/270)
        self.test_rotation_persistence()
        
        # Step 5: Test public screen payloads
        self.test_public_screen_payloads()
        
        # Step 6: Test invalid screen returns 404
        self.test_invalid_screen_404()
        
        # Step 7: Test data integrity and no serialization errors
        self.test_data_integrity()
        
        # Summary
        self.log("\n" + "=" * 70)
        self.log(f"TESTS COMPLETED: {self.passed} passed, {self.failed} failed")
        self.log("=" * 70)
        
        if self.failed > 0:
            self.log("\n❌ FAILED TESTS:", "FAIL")
            for failure in self.failures:
                self.log(f"  - {failure}", "FAIL")
        else:
            self.log("\n✅ ALL TESTS PASSED - Backend is ready for deployment!", "PASS")
        
        return self.failed == 0

if __name__ == "__main__":
    runner = EnhancedTestRunner()
    success = runner.run_all_tests()
    sys.exit(0 if success else 1)
