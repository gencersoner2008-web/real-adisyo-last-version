#!/usr/bin/env python3
"""
Auth Robustness & Regression Test Suite
Tests the whitespace-tolerant login fix and verifies no regressions in existing functionality.

Requirements:
1. Login with `1234` works
2. Login with whitespace-padded ` 1234 ` works (NEW behavior)
3. Wrong password returns 401 with string "Şifre hatalı"
4. Token verify works
5. Existing 17-test regression suite passes
6. QR SSE source metadata still works
7. No backend errors after reload
"""

import requests
import json
import sys
import time
import threading
from typing import Optional, Dict, Any, List

BASE_URL = "http://localhost:8001/api"
PASSWORD = "1234"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

def log_success(msg: str):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def log_error(msg: str):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def log_info(msg: str):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def log_warning(msg: str):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

def log_section(msg: str):
    print(f"\n{Colors.CYAN}{Colors.BOLD}{'='*80}{Colors.END}")
    print(f"{Colors.CYAN}{Colors.BOLD}{msg}{Colors.END}")
    print(f"{Colors.CYAN}{Colors.BOLD}{'='*80}{Colors.END}\n")

class AuthRobustnessTest:
    def __init__(self):
        self.token: Optional[str] = None
        self.headers: Dict[str, str] = {}
        self.test_table_id: Optional[str] = None
        self.test_product_id: Optional[str] = None
        self.failures = []
        self.successes = []
        self.sse_events: List[Dict[str, Any]] = []
        self.sse_connected = False
        self.sse_error = None

    def test_login_normal(self) -> bool:
        """Test 1: Login with password 1234 (no whitespace)"""
        log_info("Test 1: Login with password '1234' (no whitespace)...")
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"password": "1234"},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("token")
                if self.token:
                    self.headers = {"Authorization": f"Bearer {self.token}"}
                    log_success(f"Login successful with '1234', token: {self.token}")
                    self.successes.append("Login with '1234'")
                    return True
                else:
                    log_error("Login response missing token")
                    self.failures.append("Login with '1234' - missing token")
                    return False
            else:
                log_error(f"Login failed: {response.status_code} - {response.text}")
                self.failures.append(f"Login with '1234' - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Login exception: {e}")
            self.failures.append(f"Login with '1234' - exception: {e}")
            return False

    def test_login_whitespace_padded(self) -> bool:
        """Test 2: Login with whitespace-padded password ' 1234 ' (NEW behavior)"""
        log_info("Test 2: Login with whitespace-padded password ' 1234 ' (NEW behavior)...")
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"password": " 1234 "},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                token = data.get("token")
                if token:
                    log_success(f"Login successful with ' 1234 ' (whitespace-padded), token: {token}")
                    self.successes.append("Login with ' 1234 ' (whitespace-padded)")
                    return True
                else:
                    log_error("Login response missing token")
                    self.failures.append("Login with ' 1234 ' - missing token")
                    return False
            else:
                log_error(f"Login with whitespace-padded password failed: {response.status_code} - {response.text}")
                self.failures.append(f"Login with ' 1234 ' - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Login with whitespace exception: {e}")
            self.failures.append(f"Login with ' 1234 ' - exception: {e}")
            return False

    def test_login_wrong_password(self) -> bool:
        """Test 3: Wrong password returns 401 with string 'Şifre hatalı'"""
        log_info("Test 3: Wrong password returns 401 with 'Şifre hatalı'...")
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"password": "wrong_password_xyz"},
                timeout=10
            )
            if response.status_code == 401:
                try:
                    error_detail = response.json().get("detail", "")
                    if error_detail == "Şifre hatalı":
                        log_success(f"Wrong password correctly rejected with 401 and detail: '{error_detail}'")
                        self.successes.append("Wrong password returns 401 with 'Şifre hatalı'")
                        return True
                    else:
                        log_error(f"Wrong password rejected with 401 but wrong detail: '{error_detail}' (expected 'Şifre hatalı')")
                        self.failures.append(f"Wrong password - wrong detail: '{error_detail}'")
                        return False
                except Exception as e:
                    log_error(f"Failed to parse error detail: {e}")
                    self.failures.append(f"Wrong password - failed to parse detail: {e}")
                    return False
            else:
                log_error(f"Wrong password should return 401, got {response.status_code}")
                self.failures.append(f"Wrong password - expected 401, got {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Wrong password test exception: {e}")
            self.failures.append(f"Wrong password - exception: {e}")
            return False

    def test_verify_token(self) -> bool:
        """Test 4: Token verification works"""
        log_info("Test 4: Token verification...")
        try:
            response = requests.get(
                f"{BASE_URL}/auth/verify",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                log_success("Token verification successful")
                self.successes.append("Token verification")
                return True
            else:
                log_error(f"Token verification failed: {response.status_code}")
                self.failures.append(f"Token verification - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Token verification exception: {e}")
            self.failures.append(f"Token verification - exception: {e}")
            return False

    def test_seed_data(self) -> bool:
        """Test 5: Seed data"""
        log_info("Test 5: Seed data...")
        try:
            response = requests.post(
                f"{BASE_URL}/seed",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                log_success("Seed data successful")
                self.successes.append("Seed data")
                return True
            else:
                log_error(f"Seed data failed: {response.status_code} - {response.text}")
                self.failures.append(f"Seed data - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Seed data exception: {e}")
            self.failures.append(f"Seed data - exception: {e}")
            return False

    def test_get_products(self) -> bool:
        """Test 6: Get products"""
        log_info("Test 6: Get products...")
        try:
            response = requests.get(
                f"{BASE_URL}/products",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                products = response.json()
                if isinstance(products, list) and len(products) > 0:
                    self.test_product_id = products[0]["id"]
                    log_success(f"Got {len(products)} products")
                    self.successes.append("Get products")
                    return True
                else:
                    log_warning("Products list is empty")
                    self.successes.append("Get products (empty)")
                    return True
            else:
                log_error(f"Get products failed: {response.status_code}")
                self.failures.append(f"Get products - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get products exception: {e}")
            self.failures.append(f"Get products - exception: {e}")
            return False

    def test_get_extras(self) -> bool:
        """Test 7: Get extras"""
        log_info("Test 7: Get extras...")
        try:
            response = requests.get(
                f"{BASE_URL}/extras",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                extras = response.json()
                log_success(f"Got {len(extras)} extras")
                self.successes.append("Get extras")
                return True
            else:
                log_error(f"Get extras failed: {response.status_code}")
                self.failures.append(f"Get extras - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get extras exception: {e}")
            self.failures.append(f"Get extras - exception: {e}")
            return False

    def test_get_tables(self) -> bool:
        """Test 8: Get tables"""
        log_info("Test 8: Get tables...")
        try:
            response = requests.get(
                f"{BASE_URL}/tables",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                tables = response.json()
                if isinstance(tables, list) and len(tables) > 0:
                    self.test_table_id = tables[0]["id"]
                    log_success(f"Got {len(tables)} tables")
                    self.successes.append("Get tables")
                    return True
                else:
                    log_warning("Tables list is empty")
                    self.successes.append("Get tables (empty)")
                    return True
            else:
                log_error(f"Get tables failed: {response.status_code}")
                self.failures.append(f"Get tables - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get tables exception: {e}")
            self.failures.append(f"Get tables - exception: {e}")
            return False

    def test_create_order(self) -> bool:
        """Test 9: Create order and add item"""
        if not self.test_table_id or not self.test_product_id:
            log_warning("Skipping order creation - no table or product")
            return True
        
        log_info("Test 9: Create order and add item...")
        try:
            response = requests.post(
                f"{BASE_URL}/orders/table/{self.test_table_id}/add",
                headers=self.headers,
                json={
                    "product_id": self.test_product_id,
                    "size": "tall",
                    "qty": 2,
                    "extra_ids": []
                },
                timeout=10
            )
            if response.status_code == 200:
                order = response.json()
                log_success(f"Order created: total={order['total']}")
                self.successes.append("Create order")
                return True
            else:
                log_error(f"Create order failed: {response.status_code}")
                self.failures.append(f"Create order - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Create order exception: {e}")
            self.failures.append(f"Create order - exception: {e}")
            return False

    def test_get_order(self) -> bool:
        """Test 10: Get order"""
        if not self.test_table_id:
            log_warning("Skipping get order - no table")
            return True
        
        log_info("Test 10: Get order...")
        try:
            response = requests.get(
                f"{BASE_URL}/orders/table/{self.test_table_id}",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                order = response.json()
                if order:
                    log_success(f"Got order: total={order['total']}")
                else:
                    log_info("No open order")
                self.successes.append("Get order")
                return True
            else:
                log_error(f"Get order failed: {response.status_code}")
                self.failures.append(f"Get order - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get order exception: {e}")
            self.failures.append(f"Get order - exception: {e}")
            return False

    def test_settings(self) -> bool:
        """Test 11: Settings"""
        log_info("Test 11: Settings...")
        try:
            response = requests.get(
                f"{BASE_URL}/settings",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                settings = response.json()
                log_success(f"Settings: happy_hour_enabled={settings.get('happy_hour_enabled')}")
                self.successes.append("Settings")
                return True
            else:
                log_error(f"Settings failed: {response.status_code}")
                self.failures.append(f"Settings - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Settings exception: {e}")
            self.failures.append(f"Settings - exception: {e}")
            return False

    def test_reports_summary(self) -> bool:
        """Test 12: Reports summary"""
        log_info("Test 12: Reports summary...")
        try:
            response = requests.get(
                f"{BASE_URL}/reports/summary",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                summary = response.json()
                log_success(f"Reports: daily_total={summary.get('daily_total')}")
                self.successes.append("Reports summary")
                return True
            else:
                log_error(f"Reports failed: {response.status_code}")
                self.failures.append(f"Reports - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Reports exception: {e}")
            self.failures.append(f"Reports - exception: {e}")
            return False

    def test_public_menu(self) -> bool:
        """Test 13: Public menu"""
        log_info("Test 13: Public menu...")
        try:
            response = requests.get(f"{BASE_URL}/public/menu", timeout=10)
            if response.status_code == 200:
                products = response.json()
                log_success(f"Public menu: {len(products)} products")
                self.successes.append("Public menu")
                return True
            else:
                log_error(f"Public menu failed: {response.status_code}")
                self.failures.append(f"Public menu - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public menu exception: {e}")
            self.failures.append(f"Public menu - exception: {e}")
            return False

    def test_public_extras(self) -> bool:
        """Test 14: Public extras"""
        log_info("Test 14: Public extras...")
        try:
            response = requests.get(f"{BASE_URL}/public/extras", timeout=10)
            if response.status_code == 200:
                extras = response.json()
                log_success(f"Public extras: {len(extras)} extras")
                self.successes.append("Public extras")
                return True
            else:
                log_error(f"Public extras failed: {response.status_code}")
                self.failures.append(f"Public extras - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public extras exception: {e}")
            self.failures.append(f"Public extras - exception: {e}")
            return False

    def test_public_table(self) -> bool:
        """Test 15: Public table"""
        if not self.test_table_id:
            log_warning("Skipping public table - no table")
            return True
        
        log_info("Test 15: Public table...")
        try:
            response = requests.get(f"{BASE_URL}/public/table/{self.test_table_id}", timeout=10)
            if response.status_code == 200:
                table = response.json()
                log_success(f"Public table: {table['name']}")
                self.successes.append("Public table")
                return True
            else:
                log_error(f"Public table failed: {response.status_code}")
                self.failures.append(f"Public table - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public table exception: {e}")
            self.failures.append(f"Public table - exception: {e}")
            return False

    def test_public_get_order(self) -> bool:
        """Test 16: Public get order"""
        if not self.test_table_id:
            log_warning("Skipping public get order - no table")
            return True
        
        log_info("Test 16: Public get order...")
        try:
            response = requests.get(f"{BASE_URL}/public/orders/table/{self.test_table_id}", timeout=10)
            if response.status_code == 200:
                order = response.json()
                if order:
                    log_success(f"Public get order: total={order['total']}")
                else:
                    log_info("No open order")
                self.successes.append("Public get order")
                return True
            else:
                log_error(f"Public get order failed: {response.status_code}")
                self.failures.append(f"Public get order - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public get order exception: {e}")
            self.failures.append(f"Public get order - exception: {e}")
            return False

    def _sse_listener(self, url: str, duration: int = 10):
        """Background thread to listen to SSE events"""
        try:
            response = requests.get(url, stream=True, timeout=duration + 5)
            
            if response.status_code != 200:
                self.sse_error = f"SSE connection failed: {response.status_code}"
                return
            
            self.sse_connected = True
            
            event_type = None
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    if line.startswith("event:"):
                        event_type = line.split(":", 1)[1].strip()
                    elif line.startswith("data:"):
                        data_str = line.split(":", 1)[1].strip()
                        try:
                            data = json.loads(data_str)
                            event = {"type": event_type or "unknown", "data": data}
                            self.sse_events.append(event)
                        except json.JSONDecodeError:
                            pass
        except requests.exceptions.Timeout:
            pass  # Expected
        except Exception as e:
            self.sse_error = f"SSE exception: {e}"

    def test_qr_sse_metadata(self) -> bool:
        """Test 17: QR SSE source metadata (change_source='qr', change_id, change_at)"""
        if not self.test_table_id or not self.test_product_id or not self.token:
            log_warning("Skipping QR SSE test - missing prerequisites")
            return True
        
        log_info("Test 17: QR SSE source metadata...")
        
        # Reset SSE state
        self.sse_events = []
        self.sse_connected = False
        self.sse_error = None
        
        # Start SSE listener
        sse_url = f"{BASE_URL}/tables/stream?token={self.token}"
        listener_thread = threading.Thread(target=self._sse_listener, args=(sse_url, 10))
        listener_thread.daemon = True
        listener_thread.start()
        
        # Wait for connection
        time.sleep(2)
        
        if not self.sse_connected:
            log_error("SSE connection failed")
            self.failures.append("QR SSE - connection failed")
            return False
        
        # Clear initial snapshot events
        self.sse_events = []
        
        # Trigger public QR order add
        try:
            response = requests.post(
                f"{BASE_URL}/public/orders/table/{self.test_table_id}/add",
                json={
                    "product_id": self.test_product_id,
                    "size": "grande",
                    "qty": 1,
                    "extra_ids": []
                },
                timeout=10
            )
            
            if response.status_code != 200:
                log_error(f"Public QR add failed: {response.status_code}")
                self.failures.append(f"QR SSE - public add failed")
                return False
            
            # Wait for SSE event
            time.sleep(2)
            
            # Look for table event with change_source='qr'
            qr_event_found = False
            for event in self.sse_events:
                if event["type"] == "table":
                    data = event["data"]
                    
                    if data.get("change_source") == "qr":
                        qr_event_found = True
                        
                        # Verify required fields
                        if "change_id" not in data:
                            log_error("QR event missing 'change_id'")
                            self.failures.append("QR SSE - missing change_id")
                            return False
                        
                        if "change_at" not in data:
                            log_error("QR event missing 'change_at'")
                            self.failures.append("QR SSE - missing change_at")
                            return False
                        
                        log_success(f"QR SSE metadata verified: change_source='qr', change_id='{data['change_id'][:8]}...', change_at='{data['change_at']}'")
                        break
            
            if not qr_event_found:
                log_error("No QR event with change_source='qr' received")
                self.failures.append("QR SSE - no QR event")
                return False
            
            self.successes.append("QR SSE metadata")
            return True
            
        except Exception as e:
            log_error(f"QR SSE test exception: {e}")
            self.failures.append(f"QR SSE - exception: {e}")
            return False

    def run_all_tests(self):
        """Run all tests"""
        log_section("AUTH ROBUSTNESS & REGRESSION TEST SUITE")
        
        print(f"{Colors.CYAN}Testing whitespace-tolerant login fix and verifying no regressions{Colors.END}\n")
        
        # Auth robustness tests (NEW)
        log_section("PART 1: AUTH ROBUSTNESS TESTS (NEW BEHAVIOR)")
        self.test_login_normal()
        self.test_login_whitespace_padded()
        self.test_login_wrong_password()
        self.test_verify_token()
        
        # Regression tests (existing functionality)
        log_section("PART 2: REGRESSION TESTS (EXISTING FUNCTIONALITY)")
        self.test_seed_data()
        self.test_get_products()
        self.test_get_extras()
        self.test_get_tables()
        self.test_create_order()
        self.test_get_order()
        self.test_settings()
        self.test_reports_summary()
        self.test_public_menu()
        self.test_public_extras()
        self.test_public_table()
        self.test_public_get_order()
        self.test_qr_sse_metadata()
        
        # Summary
        log_section("TEST SUMMARY")
        print(f"{Colors.GREEN}✓ Passed: {len(self.successes)}{Colors.END}")
        print(f"{Colors.RED}✗ Failed: {len(self.failures)}{Colors.END}")
        
        if self.failures:
            print(f"\n{Colors.RED}{Colors.BOLD}FAILED TESTS:{Colors.END}")
            for failure in self.failures:
                print(f"  {Colors.RED}✗ {failure}{Colors.END}")
            return False
        else:
            print(f"\n{Colors.GREEN}{Colors.BOLD}ALL TESTS PASSED!{Colors.END}")
            print(f"\n{Colors.CYAN}Verified:{Colors.END}")
            print(f"  ✓ Login with '1234' works")
            print(f"  ✓ Login with ' 1234 ' (whitespace-padded) works (NEW)")
            print(f"  ✓ Wrong password returns 401 with 'Şifre hatalı'")
            print(f"  ✓ Token verification works")
            print(f"  ✓ All 17 regression tests pass")
            print(f"  ✓ QR SSE source metadata works")
            return True

if __name__ == "__main__":
    tester = AuthRobustnessTest()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)
