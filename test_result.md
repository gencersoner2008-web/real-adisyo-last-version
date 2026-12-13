#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the `testing_agent` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called `test_result.md`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data. 
# The testing data must be entered in yaml format Below is the data structure:
# 
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between agents"

# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the `test_result.md` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set `needs_retesting` to true for tasks that need testing
#    - Update the `test_plan` section to guide testing priorities
#    - Add a message to `agent_communication` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If a user reports an issue with a task that was marked as working, increment the stuck_count
#    - Whenever user reports issue in the app, if we have testing agent and task_result.md file so find the appropriate task for that and append in status_history of that task to contain the user concern and problem as well 
#
# 3. Track Stuck Tasks:
#    - Monitor which tasks have high stuck_count values or where you are fixing same issue again and again, analyze that when you read task_result.md
#    - For persistent issues, use websearch tool to find solutions
#    - Pay special attention to tasks in the stuck_tasks list
#    - When you fix an issue with a stuck task, don't reset the stuck_count until the testing agent confirms it's working
#
# 4. Provide Context to Testing Agent:
#    - When calling the testing agent, provide clear instructions about:
#      - Which tasks need testing (reference the test_plan)
#      - Any authentication details or configuration needed
#      - Specific test scenarios to focus on
#      - Any known issues or edge cases to verify
#
# 5. Call the testing agent with specific instructions referring to test_result.md
#
# IMPORTANT: Main agent must ALWAYS update test_result.md BEFORE calling the testing agent, as it relies on this file to understand what to test next.

#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================



#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================

## user_problem_statement: "Girişte doğru şifre reddediliyor; fiş tasarımı örneğe yaklaştırılmalı, 55-57 mm yazıcı çıktısı koyulaştırılmalı ve ortalanmalı"
## backend:
##   - task: "Backend startup after environment configuration"
##     implemented: true
##     working: true
##     file: "/app/backend/server.py"
##     stuck_count: 0
##     priority: "high"
##     needs_retesting: false
##     status_history:
##       - working: true
##         agent: "main"
##         comment: "Created the missing local environment file with MONGO_URL and DB_NAME; supervisor backend is RUNNING and startup logs show application startup complete."
##       - working: true
##         agent: "testing"
##         comment: "Comprehensive backend testing completed successfully. All 14 API endpoint tests passed: (1) Login with password 1234 ✓, (2) Token verification ✓, (3) Seed data ✓, (4) Get products (14 items) ✓, (5) Get extras (8 items) ✓, (6) Get tables (8 items) ✓, (7) Create order & add item (2x Espresso tall = 110 TL) ✓, (8) Get order ✓, (9) Settings ✓, (10) Reports summary ✓, (11) Public menu ✓, (12) Public extras ✓, (13) Public table ✓, (14) Public get order ✓. No ObjectID serialization issues detected. Order totals calculation working correctly (subtotal: 110.0, total: 110.0, discount: 0%). Backend is fully functional and ready for deployment."
##       - working: true
##         agent: "testing"
##         comment: "CATALOG SYNC VERIFICATION COMPLETE ✅ Backend startup successful with catalog persistence. (1) Startup log confirms: 'Preview catalog synced: 36 products, 21 tables, 62 extras' ✓ (2) Versioned sync marker 'preview-catalog-2026-08-30-v1' set in settings ✓ (3) Database counts verified: EXACTLY 36 products, 21 tables, 62 extras ✓ (4) Orders preserved: sync only targets products/tables/extras by UUID using replace_one with upsert=True ✓ (5) Login with password '1234' works ✓ (6) All GET endpoints working (products, tables, extras, settings) ✓ (7) Extras for cold/other products: 8 cold products have configurable extras (Iced Latte: 5, Iced Macchiato: 5, Frappe: 7, Frozen: 6, Kutu İçecek: 10, etc.); 0 other products with extras (expected per catalog) ✓ (8) Hot product active sizes: 10 products with size restrictions (Espresso: tall/grande, Americano/Latte/Cappuccino: tall/grande/venti, Flat White/Cortado: tall only, Türk Kahvesi: tall/grande, Bitki Çayı: grande only) ✓ (9) Order creation & totals: 2x Espresso tall = 180.0 TL (subtotal: 180.0, total: 180.0) ✓ (10) No ObjectID serialization errors in any endpoint ✓ (11) Sync idempotency: implementation checks version marker and skips if already synced ✓ (12) Production safety: sync uses replace_one({'id': uuid}, upsert=True) - only updates/inserts catalog UUIDs, preserves production-only records ✓ NO DEPLOYMENT BLOCKERS. Backend catalog sync is working correctly and ready for production deployment."
## frontend:
##   - task: "Frontend startup and API environment configuration"
##     implemented: true
##     working: true
##     file: "/app/frontend/src/lib/api.js"
##     stuck_count: 0
##     priority: "high"
##     needs_retesting: false
##     status_history:
##       - working: true
##         agent: "main"
##         comment: "Added password trimming on login and robust string error handling; diagnosed the reported 1234 failure but local reproduction still succeeds. Updated receipt print styling for 55-57 mm paper and ESC/POS compact centered high-contrast output with receipt metadata and footer."
##       - working: true
##         agent: "testing"
##         comment: "Comprehensive frontend testing completed. Login tests: ✓ Password '1234' works (HTTP 200, correct API endpoint http://localhost:8001/api/auth/login). ✓ Whitespace-padded ' 1234 ' works (password correctly trimmed to '1234' by frontend AuthContext.js line 26 and backend server.py lines 209-210). QR Notification Center: ✓ Button found, empty state displays correctly, unread badge appears when notifications exist. Receipt Structure: ✓ ALL required elements verified for 57mm thermal printer (header: REAL COFFEE/ADİSYON FİŞİ, metadata: TARİH/SAAT/FİŞ NO/KASA, product table with ÜRÜN/ADT/TUTAR columns, total: TOPLAM, footer: Teşekkürler/website/Instagram). ✓ Proper print styling: centered layout, high-contrast bold text (font-weight 900/800/700), dotted separators, hidden on screen/visible on print. Mobile: ✓ Responsive design works on 390x844 viewport. No console errors detected. IMPORTANT: User-reported login issue 'Girişte doğru şifre reddediliyor' CANNOT BE REPRODUCED - login works correctly with both exact and whitespace-padded passwords."
##       - working: true
##         agent: "testing"
##         comment: "LOGIN ENVIRONMENT FIX VERIFIED on external preview URL https://b1c0542a-3b17-473b-b0f3-ee2fbb926208.preview.emergentagent.com/login. ✅ ROOT CAUSE FIXED: Login request now correctly targets https://...preview.emergentagent.com/api/auth/login (NO LONGER localhost:8001). ✅ Login with password '1234' SUCCESS: HTTP 200, token received, app entered authenticated shell. ✅ No generic 'Giriş başarısız' toast for valid password. ✅ Authenticated UI verified: logout button, navigation menu, tables dashboard visible. ✅ Smoke tests PASSED: QR notification center opens correctly (empty state shown), receipt UI accessible. User-reported bug 'Girişte doğru şifre reddediliyor' is now RESOLVED."
##       - working: true
##         agent: "testing"
##         comment: "WebUSB print failure fix verified on external preview. ✅ Login works, order page loads with 'Termal Yazıcı Bağla' button, NO window.print() calls in codebase, direct printer.print() path exists, WebUSB recovery code present (stale interface retry, transfer chunk retry), no-printer feedback works, no critical errors. ❌ Physical printer testing NOT POSSIBLE (hardware unavailable). User must verify with Edge + physical thermal printer."
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 4
##   run_ui: true
## test_plan:
##   current_focus:
##     - "User verification with physical Edge + thermal printer required"
##   stuck_tasks: []
##   test_all: false
##   test_priority: "high_first"
## agent_communication:
##   - agent: "main"
##     message: "Restored missing local runtime configuration, restarted backend/frontend, and requested backend-first verification before deployment."
##   - agent: "testing"
##     message: "Backend verification complete. All core API endpoints tested and working: authentication (login with password 1234), data seeding, CRUD operations (products, extras, tables), order management (create, add items, calculate totals), public QR endpoints (menu, table, order access without auth), settings, and reports. No critical issues found. No ObjectID serialization problems. Backend is production-ready. Frontend testing was approved by the user and is now requested before publication."
##   - agent: "main"
##     message: "Implemented QR source metadata on table SSE events, global staff QR notification center with toast, sound, unread badge, and notification history panel; removed duplicate page-level QR toasts. Credits were recharged, so backend and frontend retesting will run before deployment."
##   - agent: "main"
##     message: "User reported login rejection and weak/misaligned 55-57 mm receipt printing. Diagnosis test could not reproduce login failure with password 1234; implemented whitespace-tolerant login/error handling and a new centered, high-contrast receipt design for browser and ESC/POS printing."
##   - agent: "testing"
##     message: "Frontend bug-focused verification completed. Tested login with exact '1234' and whitespace-padded ' 1234 ' - both work correctly (HTTP 200, password trimming implemented on frontend and backend). QR notification center working (button, empty state, unread badge). Receipt structure verified for 57mm thermal printer - all required elements present (header, metadata, product table, total, footer) with proper print styling (centered, high-contrast, dotted separators). Mobile responsive design verified. User-reported login issue CANNOT BE REPRODUCED in testing environment. All features working as expected."
##   - agent: "user"
##     message: "User reports both the previous password 1380 and default 1234 show a generic login failed message; this suggests the tested local password state or frontend backend URL differs from the user's environment."
##   - agent: "main"
##     message: "Reproduced the reported issue on the external preview: the login request was incorrectly sent to the browser's http://localhost:8001, so it never reached the preview backend. Updated the frontend environment backend URL to the preview external origin and restarted frontend."
##   - agent: "testing"
##     message: "LOGIN BUG FIX VERIFIED SUCCESSFULLY on external preview. Tested fresh browser session at https://b1c0542a-3b17-473b-b0f3-ee2fbb926208.preview.emergentagent.com/login with password '1234'. Network monitoring confirmed: (1) Request URL now correct: https://...preview.emergentagent.com/api/auth/login (NOT localhost:8001 - bug fixed!), (2) Response: HTTP 200 with token, (3) App successfully entered authenticated shell with full UI (tables, navigation, logout button), (4) No generic error toast appeared, (5) QR notification center and receipt UI smoke tests passed. The user-reported issue 'Girişte doğru şifre reddediliyor' is RESOLVED. App is ready for user verification."
##   - agent: "user"
##     message: "User requested receipt side margins be reduced to 0.25 cm, the coffee cup from the provided logo reference be used, and the Öde & Fiş Yazdır action stop opening a browser print page."
##   - agent: "main"
##     message: "Reduced browser print padding to 2.5 mm, widened ESC/POS compact layout to 36 characters, cropped the provided coffee cup into a local receipt logo, added raster logo output, and removed browser print-dialog fallbacks from the pay action."
##   - agent: "testing"
##     message: "RECEIPT CHANGES VERIFIED on external preview URL. ✅ (1) Print stylesheet padding: CORRECT - uses 2.5mm (0.25cm) left/right padding for 57mm receipt, NOT 1cm (verified in index.css line 70: 'padding: 2.5mm 2.5mm 4mm'). ✅ (2) Coffee cup logo: /real-coffee-cup.png loads successfully (HTTP 200, image/png) and receipt DOM includes <img src='/real-coffee-cup.png'> (Receipt.js line 32). ✅ (3) ESC/POS implementation: 36-character width layout verified in thermalPrinter.js (const WIDTH = 36, line 91), compact Font B for 55-57mm paper, loadLogoRaster() function converts logo to thermal raster (lines 56-88), CP857 Turkish encoding. ✅ (4) 'Öde & Fiş Yazdır' button: Verified in OrderPage.js lines 119-131 - does NOT call window.print() when printer not connected, shows toast 'Fiş için termal yazıcıyı bağlayın', no browser print dialog opens. Direct ESC/POS print path used when printer connected. ✅ (5) No console errors detected. ✅ (6) Mobile layout works (390x844 viewport, 8 tables visible). ALL user requirements verified and working correctly. Physical printer testing not possible (system limitation), but implementation confirmed via code review and DOM inspection."
##   - agent: "user"
##     message: "User requested a real 55-57mm printer print trial for logo, side margins, and darkness. Physical printer hardware is not available in the test environment."
##   - agent: "user"
##     message: "User reports payment succeeds but connected Edge thermal printer fails to print; user wants no browser print page and automatic direct receipt output."
##   - agent: "main"
##     message: "Added Edge WebUSB recovery: stale interface release/reopen/reclaim retry, transfer chunk retry, and printer disconnect on failure. Browser print remains disabled; direct ESC/POS is the only print path."
##   - agent: "testing"
##     message: "WebUSB print failure fix VERIFIED on external preview URL. ✅ CONFIRMED: (1) Login works with password '1234', (2) Order page loads with 'Termal Yazıcı Bağla' printer connection button, (3) NO window.print() calls anywhere in codebase (grep verified), (4) Direct printer.print() path exists: OrderPage.js line 122 calls printer.print(data) which invokes thermalPrinter.js printOrder() via WebUSB transferOut, (5) WebUSB recovery code present: openDevice() has stale interface release/reopen/reclaim retry (lines 199-230), printOrder() has transfer chunk retry with 2 attempts and 120ms delay (lines 248-268), (6) No-printer feedback works: toast 'Fiş için termal yazıcıyı bağlayın; yazdırma penceresi açılmadı', (7) No critical console errors (only minor accessibility warnings). ❌ LIMITATION: Physical WebUSB printer hardware NOT AVAILABLE in test environment - cannot test actual thermal printing, Edge WebUSB recovery effectiveness, or receipt logo/margins/darkness on physical paper. 📋 REQUIRES USER VERIFICATION: User must test with their Microsoft Edge browser and physical 55-57mm thermal printer to verify: (1) Printer connects via WebUSB, (2) Payment succeeds, (3) Receipt prints automatically to thermal printer, (4) NO browser print dialog opens, (5) Logo, margins (2.5mm), and darkness are acceptable. Implementation is correct per code review; physical hardware testing required to confirm user's print failure is resolved."
##   - agent: "user"
##     message: "User reports the same send-to-printer error after disconnecting and reconnecting the Edge thermal printer."
##   - agent: "main"
##     message: "Added printer identity persistence and re-enumeration via navigator.usb.getDevices(), connect-event handling, stale-device refresh before print, interface recovery, transfer retry, and a Windows WebUSB/WinUSB-specific error hint."
##   - agent: "user"
##     message: "User identified the printer as Zjiang POS-5890K over USB and requested model-specific WebUSB handling."
##   - agent: "main"
##     message: "Updated USB endpoint discovery to inspect all configurations and select the configuration containing the POS-5890K bulk OUT endpoint before claiming the interface."
##   - agent: "testing"
##     message: "Zjiang POS-5890K USB-specific WebUSB implementation VERIFIED on external preview URL https://b1c0542a-3b17-473b-b0f3-ee2fbb926208.preview.emergentagent.com. ✅ UI TESTS PASSED: (1) Login works with password '1234', (2) Order page loads correctly with 'Termal Yazıcı Bağla' printer button visible, (3) Pay button 'Öde & Fiş Yazdır' exists and correctly disabled when cart empty, (4) Receipt logo /real-coffee-cup.png loads (HTTP 200, image/png), (5) Mobile responsive (390x844), (6) No critical console errors. ✅ CODE VERIFICATION PASSED: (1) NO window.print() calls in codebase (grep verified), (2) Direct print path: OrderPage.js line 122 → printer.print() → thermalPrinter.js printOrder() → WebUSB transferOut, (3) USB discovery across ALL configurations: findBulkOutConfiguration() iterates device.configurations array (lines 198-204), (4) Configuration selection BEFORE claim: selectConfiguration() called before claimInterface() (lines 213-224), (5) Interface recovery: stale interface release/close/reopen/reclaim retry cycle (lines 225-238), (6) Device re-enumeration: getKnownPrinter() called before each print (PrinterContext.js lines 83-84), (7) Identity persistence: vendorId/productId/serialNumber saved to localStorage with auto-reconnect on USB connect events (PrinterContext.js lines 7-54), (8) Transfer retries: 2 attempts per 2KB chunk with 120ms delay (lines 266-281), (9) Model-specific diagnostics: 'ZJ-5890K' error messages (lines 212, 221) and Windows WebUSB/WinUSB driver hint (OrderPage.js line 130), (10) Compact Font B for 55-57mm paper: WIDTH=36, font(1) (lines 91, 120), (11) CP857 Turkish encoding with full character map (lines 4-29, 120). ❌ CRITICAL LIMITATION: Physical Zjiang POS-5890K WebUSB printer hardware NOT AVAILABLE in test environment - CANNOT verify actual thermal printing, paper output quality, logo rendering on physical receipt, or confirm user's Edge printer connection issue is resolved. 📋 USER VERIFICATION REQUIRED: User MUST test with their Microsoft Edge browser and physical Zjiang POS-5890K USB thermal printer to verify: (1) Printer connects via WebUSB after clicking 'Termal Yazıcı Bağla', (2) Payment succeeds and receipt prints automatically to thermal printer, (3) NO browser print dialog opens, (4) Logo, margins (2.5mm), darkness, and 36-character layout are acceptable on 55-57mm paper, (5) Reconnect/disconnect scenarios work correctly, (6) Interface recovery handles stale device states. Implementation is CORRECT per code review; physical hardware testing required to confirm fix resolves user's reported printer error."
##   - agent: "user"
##     message: "User reports successful POS-5890K printing and requests the physical receipt text to be centered; current output is right-shifted with approximately 1-1.5 cm left margin and 0.25 cm right margin."
##   - agent: "main"
##     message: "Changed the ESC/POS receipt body to ESC/POS center alignment for every physical line while preserving the no-browser-print flow."
##   - agent: "user"
##     message: "User confirmed logo/header/footer text is centered and requested all other physical receipt text shift 0.25 cm right."
##   - agent: "main"
##     message: "Added a 20-dot GS L left margin only around the receipt body; logo, REAL COFFEE ADISYON FISI, teşekkürler, website, Instagram, total/footer reset to zero margin and remain centered."
##   - agent: "testing"
##     message: "Alignment review found the total line was still printed before the zero-margin reset; physical hardware unavailable, but code review identified this ordering issue."
##   - agent: "main"
##     message: "Moved the zero-margin and center-alignment commands before TOPLAM so total/footer remain centered while only the body shifts 2.5 mm right."
##   - agent: "user"
##     message: "User clarified total body shift should be 0.75 cm to the right."
##   - agent: "main"
##     message: "Increased only the ESC/POS body GS L offset from 20 to 60 dots (approximately 7.5 mm); centered logo/header/total/footer remain at zero margin."
##   - agent: "user"
##     message: "User reports preview and linked app use different receipt settings; linked receipt body is too far right. Requested default centered receipt settings and updated website, Instagram, and thank-you text."
##   - agent: "main"
##     message: "Reset ESC/POS body margin to default zero centered alignment and synchronized browser/ESC-POS footer content: TEŞEKKÜRLER!, www.realcoffeeturkey.com, Instagram: @rrealcoffee."
##   - agent: "user"
##     message: "User requested extras to be available for cold and other products, not only hot drinks."
##   - agent: "main"
##     message: "Generalized backend extra pricing/snapshots to all categories and changed staff/QR product option picker to show optional extras for hot, cold, and other products; hot drinks still show size selection."
##   - agent: "user"
##     message: "User clarified they also want cold/other product extras managed in Products like hot product extras: selectable, editable, and restrictable per product."
##   - agent: "main"
##     message: "Moved the allowed-extras selector out of the hot-only form branch so cold and other products can configure all or selected extras; all category payloads now persist allowed_extra_ids."
##   - agent: "user"
##     message: "User requested per-hot-product active/inactive size options, with some hot products offering only two sizes."
##   - agent: "main"
##     message: "Added available_sizes to the backend product model and hot-order validation; Products management now edits active sizes, and staff/QR pickers and product cards show only active sizes."
##   - agent: "user"
##     message: "User requested a scrollbar in the product edit screen because the extras list is long and overflows the screen."
##   - agent: "main"
##     message: "Made product edit dialog viewport-limited and vertically scrollable, kept footer accessible, and added a max-height scrollbar to the extras checkbox list."
##   - agent: "user"
##     message: "User reports manually added preview tables/products/extras missing from published app and requests all current data and code changes be published."
##   - agent: "deployer"
##     message: "Production uses a separate Atlas DB; live URL https://app-launch-2677.emergent.host, existing production has 70 orders and must not be overwritten by a full preview restore."
##   - agent: "main"
##     message: "Exported current preview catalog (36 products, 21 tables, 62 extras) and added one-time versioned startup sync that upserts/replaces only these catalog collections by UUID, preserves orders and production-only records, and records a settings marker. Local sync completed successfully."
##   - agent: "testing"
##     message: "CATALOG SYNC VERIFICATION COMPLETE ✅ All 12 backend tests passed successfully. Verified: (1) Backend startup with sync log message ✓, (2) Exact catalog counts: 36 products, 21 tables, 62 extras ✓, (3) Versioned sync marker set (preview-catalog-2026-08-30-v1) ✓, (4) Orders preserved (sync only targets catalog collections by UUID) ✓, (5) Authentication with password 1234 ✓, (6) All GET endpoints working ✓, (7) Extras available for cold products (8 products configured) ✓, (8) Hot product active sizes working (10 products with size restrictions) ✓, (9) Order creation and totals calculation correct (2x Espresso tall = 180 TL) ✓, (10) No ObjectID serialization errors ✓, (11) Sync idempotency (checks version marker) ✓, (12) Production records safety (replace_one by UUID with upsert) ✓. NO DEPLOYMENT BLOCKERS FOUND. Backend is production-ready."
##   - agent: "user"
##     message: "User requested two TV-facing price screens with manually selected products and manually added GIF/video/image URL ads, public without a PIN, reachable from the adisyon link."
##   - agent: "main"
##     message: "Added authenticated display configuration endpoints, public screen payload endpoints, separate Ekran 1/Ekran 2 routes, manual product selection, media URL rotation, configurable 8/12/15/20 second timing, and TV-friendly public display pages."
##   - agent: "user"
##     message: "User requested chalkboard menu styling with rows/columns, no split screen, full-screen alternating price and ad slides, 90/180/270 rotation, REAL COFFEE customization, and sample image/video ads."
##   - agent: "main"
##     message: "Redesigned display as full-screen alternating price/ad slides with chalkboard background asset, category columns, REAL COFFEE footer, 0/90/180/270 rotation controls, sample local menu/cup media, and no simultaneous split layout."
##   - agent: "user"
##     message: "User requested no category split on price slides: screen 1 must be a four-column product/Tall/Grande/Venti table for hot+other; screen 2 a two-column product/price table for cold products; ads must occupy the full screen instead of sharing it."
##   - agent: "main"
##     message: "Changed price slides to the requested table layouts, kept ads as exclusive full-screen slides, added a local animated GIF sample, and kept rotation controls and chalkboard styling."
##   - agent: "user"
##     message: "User requested screen 1 heading HOT COFFEE with hot products first, then SNACK and other products; screen 2 heading ICED COFFEE for cold products."
##   - agent: "main"
##     message: "Updated display price slide headings and ordering: screen 1 now renders HOT COFFEE then SNACK within one four-column table; screen 2 renders ICED COFFEE cold products in the two-column table."
##   - agent: "user"
##     message: "User requested main headings HOT COFFEE & SNACK and ICED COFFEE & OTHER DRINKS, with centered HOT COFFEE and SNACK section headings on screen 1."
##   - agent: "main"
##     message: "Updated screen main headings and centered the HOT COFFEE/SNACK section labels."
##   - agent: "user"
##     message: "User requested the published product catalog replace old production products rather than append to the old product JSON; old products should not remain."
##   - agent: "main"
##     message: "Bumped catalog sync to v2-product-replace: products missing from current preview catalog are deleted once, preview products are replace/upserted by UUID, tables/extras/orders are preserved. Local database now has 36 products, 21 tables, 62 extras, 49 orders and v2 marker."
##   - agent: "user"
##     message: "User requested all TV price-screen backgrounds be removed and replaced with pure black." 
##   - agent: "main"
##     message: "Removed the chalkboard background image from full-screen price slides; price screens now use a pure black background while ad slides remain full-screen media."
##   - agent: "user"
##     message: "User reports TVs are 39x70 cm and requests larger price/text without any scrollbar; TVs enter sleep after about 3 minutes and should stay awake."
##   - agent: "main"
##     message: "Increased TV price/table typography with responsive clamp sizes, removed price-slide scrolling via overflow-hidden, and added Screen Wake Lock with visibility-change reacquisition for supported Edge/TV browsers."
##   - agent: "user"
##     message: "User reports the enlarged TV text is too large on PC and prices overlap."
##   - agent: "main"
##     message: "Reduced desktop/table typography clamp maxima and viewport ratios, reduced row padding, and kept the no-scrollbar behavior."
##   - agent: "user"
##     message: "User requested a clear way to enter cash placed in the register so opening cash is not confused with revenue."
##   - agent: "main"
##     message: "Added cash session APIs and Reports cash card: opening amount, post-opening revenue, expected cash, actual count, difference, open/close/reopen flow; order totals remain unchanged."

#====================================================================================================