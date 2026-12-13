#!/usr/bin/env python3
"""
Backend Cash Register Testing Script
Tests cash register tracking with opening amounts, revenue separation, and closing flow
"""

import requests
import json
import sys
from datetime import datetime

# Backend URL from environment
BACKEND_URL = "https://app-launch-2677.preview.emergentagent.com/api"
PASSWORD = "1234"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def log_test(name, passed, details=""):
    status = f"{Colors.GREEN}✓ PASS{Colors.END}" if passed else f"{Colors.RED}✗ FAIL{Colors.END}"
    print(f"{status} | {name}")
    if details:
        print(f"       {details}")
    return passed

def login():
    """Login and get auth token"""
    print(f"\n{Colors.BLUE}=== Authentication ==={Colors.END}")
    try:
        response = requests.post(f"{BACKEND_URL}/auth/login", json={"password": PASSWORD}, timeout=10)
        if response.status_code == 200:
            token = response.json().get("token")
            log_test("Login with password 1234", True, f"Token: {token[:20]}...")
            return token
        else:
            log_test("Login with password 1234", False, f"Status: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        log_test("Login with password 1234", False, f"Exception: {str(e)}")
        return None

def test_cash_register_before_opening(headers):
    """Test GET /api/cash-register/current before opening"""
    print(f"\n{Colors.BLUE}=== Cash Register - Before Opening ==={Colors.END}")
    try:
        response = requests.get(f"{BACKEND_URL}/cash-register/current", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"       Response: {json.dumps(data, indent=2)}")
            
            # Check if status is valid
            status_ok = data.get("status") in ["not_open", "closed", "open"]
            log_test("GET /api/cash-register/current returns valid status", status_ok, 
                    f"Status: {data.get('status')}")
            
            return True, data
        else:
            log_test("GET /api/cash-register/current", False, 
                    f"Status: {response.status_code}, Response: {response.text}")
            return False, None
    except Exception as e:
        log_test("GET /api/cash-register/current", False, f"Exception: {str(e)}")
        return False, None

def test_cash_register_open(headers, opening_amount):
    """Test POST /api/cash-register/open with opening amount"""
    print(f"\n{Colors.BLUE}=== Cash Register - Opening ==={Colors.END}")
    try:
        response = requests.post(
            f"{BACKEND_URL}/cash-register/open", 
            json={"opening_amount": opening_amount},
            headers=headers, 
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"       Response: {json.dumps(data, indent=2)}")
            
            # Verify opening_amount is set correctly
            opening_ok = data.get("opening_amount") == opening_amount
            log_test(f"Opening amount set to {opening_amount}", opening_ok, 
                    f"Actual: {data.get('opening_amount')}")
            
            # Verify status is open
            status_ok = data.get("status") == "open"
            log_test("Status is 'open'", status_ok, f"Status: {data.get('status')}")
            
            # Verify revenue is separate from opening_amount
            revenue = data.get("revenue")
            log_test("Revenue field exists (separate from opening_amount)", revenue is not None, 
                    f"Revenue: {revenue}")
            
            # Verify expected_cash = opening_amount + revenue
            expected_cash = data.get("expected_cash")
            calculated_expected = opening_amount + revenue
            expected_ok = abs(expected_cash - calculated_expected) < 0.01
            log_test(f"Expected cash = opening_amount + revenue", expected_ok, 
                    f"Expected: {expected_cash}, Calculated: {calculated_expected}")
            
            # Verify paid_order_count exists
            count = data.get("paid_order_count")
            log_test("Paid order count field exists", count is not None, f"Count: {count}")
            
            return True, data
        else:
            log_test("POST /api/cash-register/open", False, 
                    f"Status: {response.status_code}, Response: {response.text}")
            return False, None
    except Exception as e:
        log_test("POST /api/cash-register/open", False, f"Exception: {str(e)}")
        return False, None

def get_products(headers):
    """Get products list"""
    try:
        response = requests.get(f"{BACKEND_URL}/products", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except:
        return []

def get_tables(headers):
    """Get tables list"""
    try:
        response = requests.get(f"{BACKEND_URL}/tables", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        return []
    except:
        return []

def create_and_pay_order(headers, opening_amount):
    """Create an order, add items, and pay it"""
    print(f"\n{Colors.BLUE}=== Order Creation and Payment ==={Colors.END}")
    
    # Get products and tables
    products = get_products(headers)
    tables = get_tables(headers)
    
    if not products:
        log_test("Get products for order", False, "No products available")
        return False, None
    
    if not tables:
        log_test("Get tables for order", False, "No tables available")
        return False, None
    
    # Find a hot product (e.g., Espresso)
    hot_product = None
    for p in products:
        if p.get("category") == "hot" and p.get("price_tall"):
            hot_product = p
            break
    
    if not hot_product:
        log_test("Find hot product", False, "No hot products with price_tall found")
        return False, None
    
    table_id = tables[0]["id"]
    product_id = hot_product["id"]
    product_name = hot_product["name"]
    price_tall = hot_product["price_tall"]
    
    print(f"       Using table: {tables[0]['name']}, product: {product_name}, price: {price_tall} TL")
    
    # Add item to order (creates order if not exists)
    try:
        response = requests.post(
            f"{BACKEND_URL}/orders/table/{table_id}/add",
            json={
                "product_id": product_id,
                "size": "tall",
                "quantity": 2,
                "extra_ids": []
            },
            headers=headers,
            timeout=10
        )
        if response.status_code != 200:
            log_test("Add item to order", False, f"Status: {response.status_code}, Response: {response.text}")
            return False, None
        
        order = response.json()
        expected_total = price_tall * 2
        log_test("Add 2x item to order", True, 
                f"Subtotal: {order.get('subtotal')} TL, Total: {order.get('total')} TL")
        
        # Verify order is still open (not paid)
        status_ok = order.get("status") == "open"
        log_test("Order status is 'open' before payment", status_ok, 
                f"Status: {order.get('status')}")
        
    except Exception as e:
        log_test("Add item to order", False, f"Exception: {str(e)}")
        return False, None
    
    # Check cash register BEFORE payment - revenue should not include unpaid order
    try:
        response = requests.get(f"{BACKEND_URL}/cash-register/current", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            revenue_before = data.get("revenue")
            count_before = data.get("paid_order_count")
            
            log_test("Cash register checked BEFORE payment", True, 
                    f"Revenue: {revenue_before} TL, Paid orders: {count_before}")
            
            expected_cash_before = data.get("expected_cash")
            calculated_expected = opening_amount + revenue_before
            expected_ok = abs(expected_cash_before - calculated_expected) < 0.01
            log_test(f"Expected cash = opening_amount + revenue BEFORE payment", 
                    expected_ok, f"Expected: {expected_cash_before}, Calculated: {calculated_expected}")
    except Exception as e:
        log_test("Check cash register before payment", False, f"Exception: {str(e)}")
    
    # Pay the order
    try:
        response = requests.post(
            f"{BACKEND_URL}/orders/table/{table_id}/pay",
            headers=headers,
            timeout=10
        )
        if response.status_code != 200:
            log_test("Pay order", False, f"Status: {response.status_code}, Response: {response.text}")
            return False, None
        
        paid_order = response.json()
        paid_status_ok = paid_order.get("status") == "paid"
        log_test("Pay order", paid_status_ok, 
                f"Status: {paid_order.get('status')}, Total: {paid_order.get('total')} TL")
        
        return True, paid_order
    except Exception as e:
        log_test("Pay order", False, f"Exception: {str(e)}")
        return False, None

def test_cash_register_after_payment(headers, opening_amount, revenue_before_payment):
    """Test cash register after payment - verify revenue is included"""
    print(f"\n{Colors.BLUE}=== Cash Register - After Payment ==={Colors.END}")
    try:
        response = requests.get(f"{BACKEND_URL}/cash-register/current", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"       Response: {json.dumps(data, indent=2)}")
            
            # Verify revenue increased after payment
            revenue = data.get("revenue")
            revenue_increased = revenue > revenue_before_payment
            log_test("Revenue increased AFTER payment", revenue_increased, 
                    f"Revenue before: {revenue_before_payment} TL, Revenue after: {revenue} TL")
            
            # Verify paid_order_count increased
            count = data.get("paid_order_count")
            log_test("Paid order count tracked", count is not None and count > 0, 
                    f"Count: {count}")
            
            # Verify expected_cash = opening_amount + revenue
            expected_cash = data.get("expected_cash")
            calculated_expected = opening_amount + revenue
            expected_ok = abs(expected_cash - calculated_expected) < 0.01
            log_test(f"Expected cash = opening_amount + revenue", 
                    expected_ok, f"Expected: {expected_cash}, Calculated: {calculated_expected}")
            
            # Verify opening_amount is separate from revenue
            opening = data.get("opening_amount")
            opening_ok = opening == opening_amount
            log_test(f"Opening amount remains {opening_amount} (separate from revenue)", 
                    opening_ok, f"Opening: {opening}, Revenue: {revenue}")
            
            return True, data
        else:
            log_test("GET /api/cash-register/current after payment", False, 
                    f"Status: {response.status_code}")
            return False, None
    except Exception as e:
        log_test("GET /api/cash-register/current after payment", False, f"Exception: {str(e)}")
        return False, None

def test_cash_register_close(headers, actual_cash, expected_cash):
    """Test POST /api/cash-register/close"""
    print(f"\n{Colors.BLUE}=== Cash Register - Closing ==={Colors.END}")
    try:
        response = requests.post(
            f"{BACKEND_URL}/cash-register/close",
            json={"actual_cash": actual_cash},
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"       Response: {json.dumps(data, indent=2)}")
            
            # Verify status is closed
            status_ok = data.get("status") == "closed"
            log_test("Status is 'closed'", status_ok, f"Status: {data.get('status')}")
            
            # Verify actual_cash is set
            actual_ok = data.get("actual_cash") == actual_cash
            log_test(f"Actual cash set to {actual_cash}", actual_ok, 
                    f"Actual cash: {data.get('actual_cash')}")
            
            # Verify difference = actual_cash - expected_cash
            difference = data.get("difference")
            calculated_diff = actual_cash - expected_cash
            diff_ok = abs(difference - calculated_diff) < 0.01
            log_test(f"Difference = actual_cash - expected_cash", 
                    diff_ok, f"Difference: {difference}, Calculated: {calculated_diff} (Actual: {actual_cash} - Expected: {expected_cash})")
            
            # Verify closed_at is set
            closed_at_ok = data.get("closed_at") is not None
            log_test("Closed_at timestamp is set", closed_at_ok, 
                    f"Closed at: {data.get('closed_at')}")
            
            return True, data
        else:
            log_test("POST /api/cash-register/close", False, 
                    f"Status: {response.status_code}, Response: {response.text}")
            return False, None
    except Exception as e:
        log_test("POST /api/cash-register/close", False, f"Exception: {str(e)}")
        return False, None

def test_cash_register_reopen(headers, new_opening_amount):
    """Test reopening cash register with new opening amount"""
    print(f"\n{Colors.BLUE}=== Cash Register - Reopening ==={Colors.END}")
    try:
        response = requests.post(
            f"{BACKEND_URL}/cash-register/open",
            json={"opening_amount": new_opening_amount},
            headers=headers,
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            print(f"       Response: {json.dumps(data, indent=2)}")
            
            # Verify status is open
            status_ok = data.get("status") == "open"
            log_test("Status is 'open' after reopen", status_ok, f"Status: {data.get('status')}")
            
            # Verify new opening_amount
            opening_ok = data.get("opening_amount") == new_opening_amount
            log_test(f"New opening amount set to {new_opening_amount}", opening_ok, 
                    f"Opening amount: {data.get('opening_amount')}")
            
            # Verify revenue is 0 for new session
            revenue_ok = data.get("revenue") == 0
            log_test("Revenue is 0 for new session", revenue_ok, 
                    f"Revenue: {data.get('revenue')}")
            
            return True, data
        else:
            log_test("POST /api/cash-register/open (reopen)", False, 
                    f"Status: {response.status_code}")
            return False, None
    except Exception as e:
        log_test("POST /api/cash-register/open (reopen)", False, f"Exception: {str(e)}")
        return False, None

def test_existing_endpoints(headers):
    """Test that existing endpoints remain intact"""
    print(f"\n{Colors.BLUE}=== Existing Endpoints Verification ==={Colors.END}")
    
    # Get a table ID for testing
    tables = get_tables(headers)
    table_id = tables[0]["id"] if tables else "test-table-id"
    
    endpoints = [
        ("GET /api/products", f"{BACKEND_URL}/products"),
        ("GET /api/tables", f"{BACKEND_URL}/tables"),
        ("GET /api/extras", f"{BACKEND_URL}/extras"),
        ("GET /api/orders/table/{table_id}", f"{BACKEND_URL}/orders/table/{table_id}"),
        ("GET /api/reports/summary", f"{BACKEND_URL}/reports/summary"),
        ("GET /api/reports/orders", f"{BACKEND_URL}/reports/orders"),
        ("GET /api/settings", f"{BACKEND_URL}/settings"),
        ("GET /api/displays/config", f"{BACKEND_URL}/displays/config"),
        ("GET /api/public/displays/screen-1", f"{BACKEND_URL}/public/displays/screen-1"),
        ("GET /api/public/displays/screen-2", f"{BACKEND_URL}/public/displays/screen-2"),
    ]
    
    all_ok = True
    for name, url in endpoints:
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                # Check for ObjectID errors
                json_str = json.dumps(data)
                has_objectid = "ObjectId" in json_str or "objectid" in json_str.lower()
                
                if has_objectid:
                    log_test(name, False, "ObjectID serialization error detected")
                    all_ok = False
                else:
                    log_test(name, True, f"Status: 200, No ObjectID errors")
            else:
                log_test(name, False, f"Status: {response.status_code}")
                all_ok = False
        except Exception as e:
            log_test(name, False, f"Exception: {str(e)}")
            all_ok = False
    
    return all_ok

def main():
    print(f"\n{Colors.YELLOW}{'='*70}{Colors.END}")
    print(f"{Colors.YELLOW}BACKEND CASH REGISTER TESTING{Colors.END}")
    print(f"{Colors.YELLOW}Backend URL: {BACKEND_URL}{Colors.END}")
    print(f"{Colors.YELLOW}{'='*70}{Colors.END}")
    
    # Login
    token = login()
    if not token:
        print(f"\n{Colors.RED}CRITICAL: Login failed. Cannot proceed with tests.{Colors.END}")
        sys.exit(1)
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test 1: Cash register before opening
    success, data_before = test_cash_register_before_opening(headers)
    
    # Test 2: Open cash register with opening amount
    opening_amount = 500.0
    success, data_open = test_cash_register_open(headers, opening_amount)
    if not success:
        print(f"\n{Colors.RED}CRITICAL: Failed to open cash register. Cannot proceed.{Colors.END}")
        sys.exit(1)
    
    # Get revenue before payment
    revenue_before_payment = data_open.get("revenue", 0)
    
    # Test 3: Create and pay an order
    success, paid_order = create_and_pay_order(headers, opening_amount)
    if not success:
        print(f"\n{Colors.YELLOW}WARNING: Order creation/payment failed. Continuing with other tests.{Colors.END}")
        order_total = 0
    else:
        order_total = paid_order.get("total", 0)
    
    # Test 4: Check cash register after payment
    success, data_after = test_cash_register_after_payment(headers, opening_amount, revenue_before_payment)
    
    # Test 5: Close cash register
    if data_after:
        expected_cash = data_after.get("expected_cash", opening_amount)
        actual_cash = expected_cash + 10.0  # Simulate 10 TL extra cash
        success, data_closed = test_cash_register_close(headers, actual_cash, expected_cash)
    
    # Test 6: Reopen cash register
    new_opening_amount = 600.0
    success, data_reopen = test_cash_register_reopen(headers, new_opening_amount)
    
    # Test 7: Verify existing endpoints
    test_existing_endpoints(headers)
    
    print(f"\n{Colors.YELLOW}{'='*70}{Colors.END}")
    print(f"{Colors.YELLOW}TESTING COMPLETE{Colors.END}")
    print(f"{Colors.YELLOW}{'='*70}{Colors.END}\n")

if __name__ == "__main__":
    main()
