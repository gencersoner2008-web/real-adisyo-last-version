#!/usr/bin/env python3
"""
Backend API Testing for Turkish Real Coffee Adisyon App
Tests all backend endpoints with authentication and data flows
Includes SSE (Server-Sent Events) testing for real-time notifications
"""

import requests
import json
import sys
import threading
import time
from typing import Optional, Dict, Any, List

# Backend URL from frontend/.env
BASE_URL = "http://localhost:8001/api"
PASSWORD = "1234"  # From test_credentials.md

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def log_success(msg: str):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def log_error(msg: str):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def log_info(msg: str):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def log_warning(msg: str):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

class BackendTester:
    def __init__(self):
        self.token: Optional[str] = None
        self.headers: Dict[str, str] = {}
        self.test_table_id: Optional[str] = None
        self.test_product_id: Optional[str] = None
        self.test_order_id: Optional[str] = None
        self.failures = []
        self.successes = []
        self.sse_events: List[Dict[str, Any]] = []
        self.sse_connected = False
        self.sse_error = None

    def test_login(self) -> bool:
        """Test login with password 1234"""
        log_info("Testing login with password 1234...")
        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"password": PASSWORD},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("token")
                if self.token:
                    self.headers = {"Authorization": f"Bearer {self.token}"}
                    log_success(f"Login successful, token: {self.token[:20]}...")
                    self.successes.append("Login")
                    return True
                else:
                    log_error("Login response missing token")
                    self.failures.append("Login - missing token")
                    return False
            else:
                log_error(f"Login failed: {response.status_code} - {response.text}")
                self.failures.append(f"Login - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Login exception: {e}")
            self.failures.append(f"Login - exception: {e}")
            return False

    def test_verify_token(self) -> bool:
        """Test token verification"""
        log_info("Testing token verification...")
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
        """Test seeding initial data"""
        log_info("Testing seed data endpoint...")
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
        """Test fetching products"""
        log_info("Testing get products...")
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
                    log_success(f"Got {len(products)} products, first: {products[0]['name']}")
                    # Check for ObjectID serialization issues
                    for p in products:
                        if "_id" in p or any(isinstance(v, dict) and "$oid" in v for v in p.values()):
                            log_error("ObjectID serialization issue detected in products!")
                            self.failures.append("Products - ObjectID serialization")
                            return False
                    self.successes.append("Get products")
                    return True
                else:
                    log_warning("Products list is empty")
                    self.successes.append("Get products (empty)")
                    return True
            else:
                log_error(f"Get products failed: {response.status_code} - {response.text}")
                self.failures.append(f"Get products - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get products exception: {e}")
            self.failures.append(f"Get products - exception: {e}")
            return False

    def test_get_extras(self) -> bool:
        """Test fetching extras"""
        log_info("Testing get extras...")
        try:
            response = requests.get(
                f"{BASE_URL}/extras",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                extras = response.json()
                log_success(f"Got {len(extras)} extras")
                # Check for ObjectID serialization issues
                for e in extras:
                    if "_id" in e or any(isinstance(v, dict) and "$oid" in v for v in e.values()):
                        log_error("ObjectID serialization issue detected in extras!")
                        self.failures.append("Extras - ObjectID serialization")
                        return False
                self.successes.append("Get extras")
                return True
            else:
                log_error(f"Get extras failed: {response.status_code} - {response.text}")
                self.failures.append(f"Get extras - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get extras exception: {e}")
            self.failures.append(f"Get extras - exception: {e}")
            return False

    def test_get_tables(self) -> bool:
        """Test fetching tables"""
        log_info("Testing get tables...")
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
                    log_success(f"Got {len(tables)} tables, first: {tables[0]['name']}")
                    # Check for ObjectID serialization issues
                    for t in tables:
                        if "_id" in t or any(isinstance(v, dict) and "$oid" in v for v in t.values()):
                            log_error("ObjectID serialization issue detected in tables!")
                            self.failures.append("Tables - ObjectID serialization")
                            return False
                    self.successes.append("Get tables")
                    return True
                else:
                    log_warning("Tables list is empty")
                    self.successes.append("Get tables (empty)")
                    return True
            else:
                log_error(f"Get tables failed: {response.status_code} - {response.text}")
                self.failures.append(f"Get tables - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get tables exception: {e}")
            self.failures.append(f"Get tables - exception: {e}")
            return False

    def test_create_order_and_add_item(self) -> bool:
        """Test creating an order by adding an item"""
        if not self.test_table_id or not self.test_product_id:
            log_warning("Skipping order creation - no table or product available")
            return True
        
        log_info(f"Testing order creation for table {self.test_table_id}...")
        try:
            # Add a hot drink item (requires size)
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
                self.test_order_id = order.get("id")
                log_success(f"Order created/updated: {order['id']}, total: {order['total']}")
                
                # Check for ObjectID serialization issues
                if "_id" in order or any(isinstance(v, dict) and "$oid" in v for v in order.values()):
                    log_error("ObjectID serialization issue detected in order!")
                    self.failures.append("Order - ObjectID serialization")
                    return False
                
                # Verify totals
                if "subtotal" in order and "total" in order:
                    log_success(f"Order totals - subtotal: {order['subtotal']}, total: {order['total']}, discount: {order.get('discount_percent', 0)}%")
                    self.successes.append("Create order and add item")
                    return True
                else:
                    log_error("Order missing subtotal or total fields")
                    self.failures.append("Order - missing totals")
                    return False
            else:
                log_error(f"Add item failed: {response.status_code} - {response.text}")
                self.failures.append(f"Add item - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Add item exception: {e}")
            self.failures.append(f"Add item - exception: {e}")
            return False

    def test_get_order(self) -> bool:
        """Test fetching an order"""
        if not self.test_table_id:
            log_warning("Skipping get order - no table available")
            return True
        
        log_info(f"Testing get order for table {self.test_table_id}...")
        try:
            response = requests.get(
                f"{BASE_URL}/orders/table/{self.test_table_id}",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                order = response.json()
                if order:
                    log_success(f"Got order: {order['id']}, items: {len(order['items'])}, total: {order['total']}")
                    self.successes.append("Get order")
                    return True
                else:
                    log_info("No open order for this table")
                    self.successes.append("Get order (none)")
                    return True
            else:
                log_error(f"Get order failed: {response.status_code} - {response.text}")
                self.failures.append(f"Get order - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get order exception: {e}")
            self.failures.append(f"Get order - exception: {e}")
            return False

    def test_public_menu(self) -> bool:
        """Test public menu endpoint (no auth)"""
        log_info("Testing public menu endpoint...")
        try:
            response = requests.get(
                f"{BASE_URL}/public/menu",
                timeout=10
            )
            if response.status_code == 200:
                products = response.json()
                log_success(f"Public menu returned {len(products)} products")
                # Check for ObjectID serialization issues
                for p in products:
                    if "_id" in p or any(isinstance(v, dict) and "$oid" in v for v in p.values()):
                        log_error("ObjectID serialization issue detected in public menu!")
                        self.failures.append("Public menu - ObjectID serialization")
                        return False
                self.successes.append("Public menu")
                return True
            else:
                log_error(f"Public menu failed: {response.status_code} - {response.text}")
                self.failures.append(f"Public menu - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public menu exception: {e}")
            self.failures.append(f"Public menu - exception: {e}")
            return False

    def test_public_extras(self) -> bool:
        """Test public extras endpoint (no auth)"""
        log_info("Testing public extras endpoint...")
        try:
            response = requests.get(
                f"{BASE_URL}/public/extras",
                timeout=10
            )
            if response.status_code == 200:
                extras = response.json()
                log_success(f"Public extras returned {len(extras)} extras")
                self.successes.append("Public extras")
                return True
            else:
                log_error(f"Public extras failed: {response.status_code} - {response.text}")
                self.failures.append(f"Public extras - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public extras exception: {e}")
            self.failures.append(f"Public extras - exception: {e}")
            return False

    def test_public_table(self) -> bool:
        """Test public table endpoint (no auth)"""
        if not self.test_table_id:
            log_warning("Skipping public table test - no table available")
            return True
        
        log_info(f"Testing public table endpoint for {self.test_table_id}...")
        try:
            response = requests.get(
                f"{BASE_URL}/public/table/{self.test_table_id}",
                timeout=10
            )
            if response.status_code == 200:
                table = response.json()
                log_success(f"Public table returned: {table['name']}")
                self.successes.append("Public table")
                return True
            else:
                log_error(f"Public table failed: {response.status_code} - {response.text}")
                self.failures.append(f"Public table - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public table exception: {e}")
            self.failures.append(f"Public table - exception: {e}")
            return False

    def test_public_get_order(self) -> bool:
        """Test public get order endpoint (no auth)"""
        if not self.test_table_id:
            log_warning("Skipping public get order test - no table available")
            return True
        
        log_info(f"Testing public get order for table {self.test_table_id}...")
        try:
            response = requests.get(
                f"{BASE_URL}/public/orders/table/{self.test_table_id}",
                timeout=10
            )
            if response.status_code == 200:
                order = response.json()
                if order:
                    log_success(f"Public get order returned order with total: {order['total']}")
                else:
                    log_info("Public get order: no open order")
                self.successes.append("Public get order")
                return True
            else:
                log_error(f"Public get order failed: {response.status_code} - {response.text}")
                self.failures.append(f"Public get order - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Public get order exception: {e}")
            self.failures.append(f"Public get order - exception: {e}")
            return False

    def test_settings(self) -> bool:
        """Test settings endpoint"""
        log_info("Testing settings endpoint...")
        try:
            response = requests.get(
                f"{BASE_URL}/settings",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                settings = response.json()
                log_success(f"Settings: happy_hour_enabled={settings.get('happy_hour_enabled')}, percent={settings.get('happy_hour_percent')}")
                self.successes.append("Get settings")
                return True
            else:
                log_error(f"Get settings failed: {response.status_code} - {response.text}")
                self.failures.append(f"Get settings - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Get settings exception: {e}")
            self.failures.append(f"Get settings - exception: {e}")
            return False

    def test_reports_summary(self) -> bool:
        """Test reports summary endpoint"""
        log_info("Testing reports summary...")
        try:
            response = requests.get(
                f"{BASE_URL}/reports/summary",
                headers=self.headers,
                timeout=10
            )
            if response.status_code == 200:
                summary = response.json()
                log_success(f"Reports summary: daily_total={summary.get('daily_total')}, monthly_total={summary.get('monthly_total')}")
                self.successes.append("Reports summary")
                return True
            else:
                log_error(f"Reports summary failed: {response.status_code} - {response.text}")
                self.failures.append(f"Reports summary - {response.status_code}")
                return False
        except Exception as e:
            log_error(f"Reports summary exception: {e}")
            self.failures.append(f"Reports summary - exception: {e}")
            return False

    def _sse_listener(self, url: str, duration: int = 10):
        """Background thread to listen to SSE events"""
        try:
            log_info(f"SSE listener connecting to {url}...")
            response = requests.get(url, stream=True, timeout=duration + 5)
            
            if response.status_code != 200:
                self.sse_error = f"SSE connection failed: {response.status_code}"
                log_error(self.sse_error)
                return
            
            self.sse_connected = True
            log_success("SSE connection established")
            
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    if line.startswith("event:"):
                        event_type = line.split(":", 1)[1].strip()
                    elif line.startswith("data:"):
                        data_str = line.split(":", 1)[1].strip()
                        try:
                            data = json.loads(data_str)
                            event = {"type": event_type if 'event_type' in locals() else "unknown", "data": data}
                            self.sse_events.append(event)
                            log_info(f"SSE event received: {event['type']}")
                        except json.JSONDecodeError:
                            pass
        except requests.exceptions.Timeout:
            log_info("SSE listener timeout (expected)")
        except Exception as e:
            self.sse_error = f"SSE listener exception: {e}"
            log_error(self.sse_error)

    def test_sse_tables_stream(self) -> bool:
        """Test SSE /tables/stream endpoint with authentication"""
        if not self.token:
            log_warning("Skipping SSE test - no token available")
            return True
        
        log_info("Testing SSE /tables/stream endpoint...")
        
        # Reset SSE state
        self.sse_events = []
        self.sse_connected = False
        self.sse_error = None
        
        # Start SSE listener in background thread
        sse_url = f"{BASE_URL}/tables/stream?token={self.token}"
        listener_thread = threading.Thread(target=self._sse_listener, args=(sse_url, 8))
        listener_thread.daemon = True
        listener_thread.start()
        
        # Wait for connection
        time.sleep(2)
        
        if self.sse_error:
            log_error(f"SSE connection error: {self.sse_error}")
            self.failures.append(f"SSE tables stream - {self.sse_error}")
            return False
        
        if not self.sse_connected:
            log_error("SSE connection not established")
            self.failures.append("SSE tables stream - connection failed")
            return False
        
        # Check for initial snapshot
        time.sleep(1)
        snapshot_found = False
        for event in self.sse_events:
            if event["type"] == "snapshot":
                snapshot_found = True
                log_success(f"SSE initial snapshot received with {len(event['data'])} tables")
                break
        
        if not snapshot_found:
            log_error("SSE initial snapshot not received")
            self.failures.append("SSE tables stream - no initial snapshot")
            return False
        
        log_success("SSE /tables/stream endpoint working correctly")
        self.successes.append("SSE tables stream")
        return True

    def test_qr_notification_metadata(self) -> bool:
        """Test QR order creates notification with change_source='qr', change_id, change_at"""
        if not self.test_table_id or not self.test_product_id or not self.token:
            log_warning("Skipping QR notification test - missing prerequisites")
            return True
        
        log_info("Testing QR notification metadata...")
        
        # Reset SSE state and start listener
        self.sse_events = []
        self.sse_connected = False
        self.sse_error = None
        
        sse_url = f"{BASE_URL}/tables/stream?token={self.token}"
        listener_thread = threading.Thread(target=self._sse_listener, args=(sse_url, 10))
        listener_thread.daemon = True
        listener_thread.start()
        
        # Wait for connection and initial snapshot
        time.sleep(2)
        
        if not self.sse_connected:
            log_error("SSE connection failed for QR notification test")
            self.failures.append("QR notification - SSE connection failed")
            return False
        
        # Clear events after initial snapshot
        self.sse_events = []
        
        # Trigger a PUBLIC QR order add
        log_info("Triggering public QR order add...")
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
                log_error(f"Public QR add failed: {response.status_code} - {response.text}")
                self.failures.append(f"QR notification - public add failed {response.status_code}")
                return False
            
            order = response.json()
            log_success(f"Public QR order added, total: {order['total']}")
            
            # Wait for SSE event
            time.sleep(2)
            
            # Look for table event with change_source='qr'
            qr_event_found = False
            for event in self.sse_events:
                if event["type"] == "table":
                    data = event["data"]
                    log_info(f"Table event received: {json.dumps(data, indent=2)}")
                    
                    # Check for required QR metadata
                    if data.get("change_source") == "qr":
                        qr_event_found = True
                        
                        # Verify all required fields
                        if "change_id" not in data:
                            log_error("QR event missing 'change_id'")
                            self.failures.append("QR notification - missing change_id")
                            return False
                        
                        if "change_at" not in data:
                            log_error("QR event missing 'change_at'")
                            self.failures.append("QR notification - missing change_at")
                            return False
                        
                        if "open_total" not in data:
                            log_error("QR event missing 'open_total'")
                            self.failures.append("QR notification - missing open_total")
                            return False
                        
                        if "open_item_count" not in data:
                            log_error("QR event missing 'open_item_count'")
                            self.failures.append("QR notification - missing open_item_count")
                            return False
                        
                        log_success(f"✓ QR event has change_source='qr'")
                        log_success(f"✓ QR event has change_id='{data['change_id']}'")
                        log_success(f"✓ QR event has change_at='{data['change_at']}'")
                        log_success(f"✓ QR event has open_total={data['open_total']}")
                        log_success(f"✓ QR event has open_item_count={data['open_item_count']}")
                        break
            
            if not qr_event_found:
                log_error("No table event with change_source='qr' received")
                self.failures.append("QR notification - no QR event received")
                return False
            
            self.successes.append("QR notification metadata")
            return True
            
        except Exception as e:
            log_error(f"QR notification test exception: {e}")
            self.failures.append(f"QR notification - exception: {e}")
            return False

    def test_staff_order_no_qr_notification(self) -> bool:
        """Test staff order update does NOT create QR notification (change_source='staff')"""
        if not self.test_table_id or not self.test_product_id or not self.token:
            log_warning("Skipping staff order test - missing prerequisites")
            return True
        
        log_info("Testing staff order does not create QR notification...")
        
        # Reset SSE state and start listener
        self.sse_events = []
        self.sse_connected = False
        self.sse_error = None
        
        sse_url = f"{BASE_URL}/tables/stream?token={self.token}"
        listener_thread = threading.Thread(target=self._sse_listener, args=(sse_url, 10))
        listener_thread.daemon = True
        listener_thread.start()
        
        # Wait for connection
        time.sleep(2)
        
        if not self.sse_connected:
            log_error("SSE connection failed for staff order test")
            self.failures.append("Staff order - SSE connection failed")
            return False
        
        # Clear events after initial snapshot
        self.sse_events = []
        
        # Trigger a STAFF order add (authenticated)
        log_info("Triggering staff order add...")
        try:
            response = requests.post(
                f"{BASE_URL}/orders/table/{self.test_table_id}/add",
                headers=self.headers,
                json={
                    "product_id": self.test_product_id,
                    "size": "venti",
                    "qty": 1,
                    "extra_ids": []
                },
                timeout=10
            )
            
            if response.status_code != 200:
                log_error(f"Staff order add failed: {response.status_code} - {response.text}")
                self.failures.append(f"Staff order - add failed {response.status_code}")
                return False
            
            order = response.json()
            log_success(f"Staff order added, total: {order['total']}")
            
            # Wait for SSE event
            time.sleep(2)
            
            # Look for table event - should have change_source='staff' or default (not 'qr')
            staff_event_found = False
            for event in self.sse_events:
                if event["type"] == "table":
                    data = event["data"]
                    log_info(f"Table event received: {json.dumps(data, indent=2)}")
                    
                    change_source = data.get("change_source", "staff")
                    
                    if change_source == "qr":
                        log_error("Staff order incorrectly marked as QR notification!")
                        self.failures.append("Staff order - incorrectly marked as QR")
                        return False
                    
                    staff_event_found = True
                    log_success(f"✓ Staff event has change_source='{change_source}' (not 'qr')")
                    
                    # Verify it still has metadata fields
                    if "change_id" in data:
                        log_success(f"✓ Staff event has change_id='{data['change_id']}'")
                    if "change_at" in data:
                        log_success(f"✓ Staff event has change_at='{data['change_at']}'")
                    
                    break
            
            if not staff_event_found:
                log_error("No table event received for staff order")
                self.failures.append("Staff order - no event received")
                return False
            
            self.successes.append("Staff order (no QR notification)")
            return True
            
        except Exception as e:
            log_error(f"Staff order test exception: {e}")
            self.failures.append(f"Staff order - exception: {e}")
            return False

    def run_all_tests(self):
        """Run all backend tests"""
        print("\n" + "="*70)
        print("TURKISH REAL COFFEE ADISYON - BACKEND API TESTS")
        print("="*70 + "\n")

        # Test sequence
        tests = [
            ("Login", self.test_login),
            ("Verify Token", self.test_verify_token),
            ("Seed Data", self.test_seed_data),
            ("Get Products", self.test_get_products),
            ("Get Extras", self.test_get_extras),
            ("Get Tables", self.test_get_tables),
            ("Create Order & Add Item", self.test_create_order_and_add_item),
            ("Get Order", self.test_get_order),
            ("Settings", self.test_settings),
            ("Reports Summary", self.test_reports_summary),
            ("Public Menu", self.test_public_menu),
            ("Public Extras", self.test_public_extras),
            ("Public Table", self.test_public_table),
            ("Public Get Order", self.test_public_get_order),
            ("SSE Tables Stream", self.test_sse_tables_stream),
            ("QR Notification Metadata", self.test_qr_notification_metadata),
            ("Staff Order (No QR Notification)", self.test_staff_order_no_qr_notification),
        ]

        for test_name, test_func in tests:
            print(f"\n--- {test_name} ---")
            test_func()

        # Summary
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print(f"{Colors.GREEN}Passed: {len(self.successes)}{Colors.END}")
        print(f"{Colors.RED}Failed: {len(self.failures)}{Colors.END}")
        
        if self.failures:
            print(f"\n{Colors.RED}Failed tests:{Colors.END}")
            for failure in self.failures:
                print(f"  - {failure}")
            return False
        else:
            print(f"\n{Colors.GREEN}All tests passed!{Colors.END}")
            return True

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)
