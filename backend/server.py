from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import json
import asyncio
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal, Dict
import uuid
from datetime import datetime, timezone, timedelta

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="REAL COFFEE ADİSYON")
api_router = APIRouter(prefix="/api")

# --------- Constants ---------
APP_PASSWORD = os.environ.get("APP_PASSWORD", "1234")
SESSION_TOKEN = "real-coffee-session-token"  # simple, single-user
Category = Literal["hot", "cold", "other"]
HotSize = Literal["tall", "grande", "venti"]
DisplayRotation = Literal[0, 90, 180, 270]
ALL_HOT_SIZES = ["tall", "grande", "venti"]


# --------- Models ---------
class LoginRequest(BaseModel):
    password: str


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    category: Category
    price_tall: Optional[float] = None
    price_grande: Optional[float] = None
    price_venti: Optional[float] = None
    price: Optional[float] = None  # for cold & other
    available_sizes: Optional[List[HotSize]] = None  # hot only; missing means all sizes
    # None (missing) = all extras allowed; [] = none; [ids] = restrict to these
    allowed_extra_ids: Optional[List[str]] = None


class Product(ProductCreate):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ExtraCreate(BaseModel):
    name: str
    price: float


class Extra(ExtraCreate):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TableCreate(BaseModel):
    name: str


class Table(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    note: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class TableNoteUpdate(BaseModel):
    note: str = ""


class DisplayScreenConfig(BaseModel):
    product_ids: List[str] = Field(default_factory=list)
    media_urls: List[str] = Field(default_factory=list)
    rotation_seconds: int = Field(default=12, ge=5, le=60)
    rotation_degrees: DisplayRotation = 0


class DisplayConfigRequest(BaseModel):
    screen1: DisplayScreenConfig = Field(default_factory=DisplayScreenConfig)
    screen2: DisplayScreenConfig = Field(default_factory=DisplayScreenConfig)


class CashRegisterOpenRequest(BaseModel):
    opening_amount: float = Field(ge=0)


class CashRegisterCloseRequest(BaseModel):
    actual_cash: float = Field(ge=0)


class OrderItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    name: str
    size: Optional[str] = None  # tall/grande/venti/standard
    unit_price: float
    qty: int = 1
    extras: List[dict] = Field(default_factory=list)  # snapshot: [{id,name,price}]

    @property
    def total(self) -> float:
        return round(self.unit_price * self.qty, 2)


class AddItemRequest(BaseModel):
    product_id: str
    size: Optional[str] = None  # required for hot
    qty: int = 1
    extra_ids: List[str] = Field(default_factory=list)


class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    table_id: str
    table_name: str
    items: List[OrderItem] = Field(default_factory=list)
    status: Literal["open", "paid"] = "open"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    paid_at: Optional[str] = None
    subtotal: float = 0.0
    discount_percent: int = 0
    total: float = 0.0
    source: Literal["staff", "qr"] = "staff"


# --------- Auth ---------
def require_auth(authorization: Optional[str] = Header(None)):
    if not authorization or authorization.replace("Bearer ", "") != SESSION_TOKEN:
        raise HTTPException(status_code=401, detail="Yetkisiz")
    return True


# --------- Realtime pubsub (SSE) ---------
# channel -> list of asyncio.Queue subscribers
_subs: Dict[str, List[asyncio.Queue]] = {}


def _channel_order(table_id: str) -> str:
    return f"order:{table_id}"


def _channel_tables() -> str:
    return "tables:all"


async def _publish(channel: str, event_type: str, data) -> None:
    payload = {"type": event_type, "data": data}
    for q in list(_subs.get(channel, [])):
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            pass


async def _table_snapshot(table_id: str) -> Optional[dict]:
    order = await get_open_order(table_id)
    t = await db.tables.find_one({"id": table_id}, {"_id": 0})
    if not t:
        return None
    return {
        **t,
        "note": t.get("note", ""),
        "has_open_order": bool(order),
        "open_total": order["total"] if order else 0.0,
        "open_item_count": sum(i["qty"] for i in order["items"]) if order else 0,
    }


async def _broadcast_order_change(table_id: str, change_source: str = "staff") -> None:
    order = await get_open_order(table_id)
    await _publish(_channel_order(table_id), "order", order)
    snap = await _table_snapshot(table_id)
    if snap is not None:
        snap["change_source"] = change_source
        snap["change_id"] = str(uuid.uuid4())
        snap["change_at"] = datetime.now(timezone.utc).isoformat()
        await _publish(_channel_tables(), "table", snap)


# --------- Utility ---------
def compute_subtotal(items: List[dict]) -> float:
    return round(sum(i["unit_price"] * i["qty"] for i in items), 2)


async def _get_settings() -> dict:
    doc = await db.settings.find_one({"_id": "app"}) or {}
    return {
        "happy_hour_enabled": bool(doc.get("happy_hour_enabled", False)),
        "happy_hour_percent": int(doc.get("happy_hour_percent", 15)),
    }


async def apply_current_totals(order: dict) -> None:
    settings = await _get_settings()
    pct = settings["happy_hour_percent"] if settings["happy_hour_enabled"] else 0
    order["discount_percent"] = pct
    sub = compute_subtotal(order.get("items", []))
    order["subtotal"] = sub
    order["total"] = round(sub * (1 - pct / 100.0), 2)


async def get_open_order(table_id: str) -> Optional[dict]:
    return await db.orders.find_one({"table_id": table_id, "status": "open"}, {"_id": 0})


# --------- Auth Route ---------
async def _current_password() -> str:
    doc = await db.settings.find_one({"_id": "app"}, {"_id": 0}) or {}
    if doc.get("app_password"):
        return str(doc["app_password"])
    return APP_PASSWORD


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@api_router.post("/auth/login")
async def login(req: LoginRequest):
    current = (await _current_password()).strip()
    submitted = (req.password or "").strip()
    if submitted != current:
        raise HTTPException(status_code=401, detail="Şifre hatalı")
    return {"token": SESSION_TOKEN}


@api_router.get("/auth/verify")
async def verify(_: bool = Depends(require_auth)):
    return {"ok": True}


@api_router.put("/auth/password")
async def change_password(req: ChangePasswordRequest, _: bool = Depends(require_auth)):
    current = await _current_password()
    if req.current_password != current:
        raise HTTPException(status_code=401, detail="Mevcut şifre hatalı")
    new_pw = (req.new_password or "").strip()
    if len(new_pw) < 4:
        raise HTTPException(status_code=400, detail="Yeni şifre en az 4 karakter olmalı")
    await db.settings.update_one(
        {"_id": "app"},
        {"$set": {"app_password": new_pw}},
        upsert=True,
    )
    return {"ok": True}


@api_router.post("/auth/reset-password")
async def reset_password(_: bool = Depends(require_auth)):
    """Reset password to env default (1234). Requires being logged in."""
    await db.settings.update_one(
        {"_id": "app"},
        {"$unset": {"app_password": ""}},
        upsert=True,
    )
    return {"ok": True, "password": APP_PASSWORD}


# --------- Settings (Happy Hour) ---------
class SettingsUpdate(BaseModel):
    happy_hour_enabled: Optional[bool] = None
    happy_hour_percent: Optional[int] = None


@api_router.get("/settings")
async def get_settings(_: bool = Depends(require_auth)):
    return await _get_settings()


@api_router.put("/settings")
async def update_settings(req: SettingsUpdate, _: bool = Depends(require_auth)):
    update = {}
    if req.happy_hour_enabled is not None:
        update["happy_hour_enabled"] = bool(req.happy_hour_enabled)
    if req.happy_hour_percent is not None:
        update["happy_hour_percent"] = max(0, min(90, int(req.happy_hour_percent)))
    if update:
        await db.settings.update_one({"_id": "app"}, {"$set": update}, upsert=True)
    settings = await _get_settings()
    # Re-apply to all open orders and broadcast to staff clients
    async for o in db.orders.find({"status": "open"}, {"_id": 0}):
        await apply_current_totals(o)
        await db.orders.update_one({"id": o["id"]}, {"$set": {
            "subtotal": o["subtotal"],
            "total": o["total"],
            "discount_percent": o["discount_percent"],
        }})
        await _broadcast_order_change(o["table_id"])
    return settings


async def _cash_revenue(start_at: str, end_at: Optional[str] = None):
    query = {"status": "paid", "paid_at": {"$gte": start_at}}
    if end_at:
        query["paid_at"]["$lt"] = end_at
    revenue = 0.0
    count = 0
    async for order in db.orders.find(query, {"_id": 0, "total": 1}):
        revenue += float(order.get("total", 0))
        count += 1
    return round(revenue, 2), count


async def _cash_summary(session):
    if not session:
        return {"status": "not_open", "opening_amount": 0, "revenue": 0, "expected_cash": 0, "paid_order_count": 0}
    revenue, count = await _cash_revenue(session["opened_at"], session.get("closed_at"))
    opening = round(float(session.get("opening_amount", 0)), 2)
    actual = session.get("actual_cash")
    expected = round(opening + revenue, 2)
    return {
        "status": session.get("status", "open"),
        "session_id": session["id"],
        "opened_at": session.get("opened_at"),
        "closed_at": session.get("closed_at"),
        "opening_amount": opening,
        "revenue": revenue,
        "expected_cash": expected,
        "paid_order_count": count,
        "actual_cash": round(float(actual), 2) if actual is not None else None,
        "difference": round(float(actual) - expected, 2) if actual is not None else None,
    }


@api_router.get("/cash-register/current")
async def cash_register_current(_: bool = Depends(require_auth)):
    open_sessions = await db.cash_sessions.find({"status": "open"}, {"_id": 0}).sort("opened_at", -1).to_list(1)
    if open_sessions:
        return await _cash_summary(open_sessions[0])
    closed_sessions = await db.cash_sessions.find({"status": "closed"}, {"_id": 0}).sort("closed_at", -1).to_list(1)
    return await _cash_summary(closed_sessions[0] if closed_sessions else None)


@api_router.post("/cash-register/open")
async def cash_register_open(req: CashRegisterOpenRequest, _: bool = Depends(require_auth)):
    open_sessions = await db.cash_sessions.find({"status": "open"}, {"_id": 0}).sort("opened_at", -1).to_list(1)
    if open_sessions:
        await db.cash_sessions.update_one({"id": open_sessions[0]["id"]}, {"$set": {"opening_amount": round(req.opening_amount, 2)}})
        session = await db.cash_sessions.find_one({"id": open_sessions[0]["id"]}, {"_id": 0})
    else:
        session = {
            "id": str(uuid.uuid4()),
            "status": "open",
            "opening_amount": round(req.opening_amount, 2),
            "opened_at": datetime.now(timezone.utc).isoformat(),
        }
        await db.cash_sessions.insert_one(session)
    return await _cash_summary(session)


@api_router.post("/cash-register/close")
async def cash_register_close(req: CashRegisterCloseRequest, _: bool = Depends(require_auth)):
    open_sessions = await db.cash_sessions.find({"status": "open"}, {"_id": 0}).sort("opened_at", -1).to_list(1)
    if not open_sessions:
        raise HTTPException(400, "Açık kasa oturumu bulunmuyor")
    session = open_sessions[0]
    closed_at = datetime.now(timezone.utc).isoformat()
    await db.cash_sessions.update_one({"id": session["id"]}, {"$set": {"status": "closed", "closed_at": closed_at, "actual_cash": round(req.actual_cash, 2)}})
    closed = await db.cash_sessions.find_one({"id": session["id"]}, {"_id": 0})
    return await _cash_summary(closed)


# --------- Products ---------
@api_router.get("/products", response_model=List[Product])
async def list_products(_: bool = Depends(require_auth)):
    docs = await db.products.find({}, {"_id": 0}).sort("created_at", 1).to_list(1000)
    return docs


@api_router.post("/products", response_model=Product)
async def create_product(p: ProductCreate, _: bool = Depends(require_auth)):
    if p.category == "hot":
        if p.price_tall is None or p.price_grande is None or p.price_venti is None:
            raise HTTPException(400, "Sıcak içecekler için tall/grande/venti fiyatları zorunlu")
    else:
        if p.price is None:
            raise HTTPException(400, "Fiyat zorunlu")
    prod = Product(**p.model_dump())
    await db.products.insert_one(prod.model_dump())
    return prod


@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: str, p: ProductCreate, _: bool = Depends(require_auth)):
    existing = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not existing:
        raise HTTPException(404, "Ürün bulunamadı")
    update = p.model_dump()
    await db.products.update_one({"id": product_id}, {"$set": update})
    doc = await db.products.find_one({"id": product_id}, {"_id": 0})
    return doc


@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, _: bool = Depends(require_auth)):
    res = await db.products.delete_one({"id": product_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Ürün bulunamadı")
    return {"ok": True}


# --------- Extras (Ekstralar) ---------
async def _snapshot_extras(extra_ids: List[str]) -> List[dict]:
    if not extra_ids:
        return []
    found = await db.extras.find({"id": {"$in": extra_ids}}, {"_id": 0}).to_list(100)
    by_id = {e["id"]: e for e in found}
    result = []
    for eid in extra_ids:
        if eid in by_id:
            e = by_id[eid]
            result.append({"id": e["id"], "name": e["name"], "price": float(e["price"])})
    return result


def _extras_sig(extras_list: List[dict]) -> tuple:
    return tuple(sorted([e["id"] for e in (extras_list or [])]))


@api_router.get("/extras", response_model=List[Extra])
async def list_extras(_: bool = Depends(require_auth)):
    docs = await db.extras.find({}, {"_id": 0}).sort("created_at", 1).to_list(1000)
    return docs


@api_router.post("/extras", response_model=Extra)
async def create_extra(e: ExtraCreate, _: bool = Depends(require_auth)):
    ex = Extra(**e.model_dump())
    await db.extras.insert_one(ex.model_dump())
    return ex


@api_router.put("/extras/{extra_id}", response_model=Extra)
async def update_extra(extra_id: str, e: ExtraCreate, _: bool = Depends(require_auth)):
    existing = await db.extras.find_one({"id": extra_id}, {"_id": 0})
    if not existing:
        raise HTTPException(404, "Ekstra bulunamadı")
    await db.extras.update_one({"id": extra_id}, {"$set": e.model_dump()})
    doc = await db.extras.find_one({"id": extra_id}, {"_id": 0})
    return doc


@api_router.delete("/extras/{extra_id}")
async def delete_extra(extra_id: str, _: bool = Depends(require_auth)):
    res = await db.extras.delete_one({"id": extra_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Ekstra bulunamadı")
    return {"ok": True}


# --------- Tables ---------
@api_router.get("/tables")
async def list_tables(_: bool = Depends(require_auth)):
    tables = await db.tables.find({}, {"_id": 0}).sort("created_at", 1).to_list(500)
    result = []
    for t in tables:
        order = await get_open_order(t["id"])
        result.append({
            **t,
            "has_open_order": bool(order),
            "open_total": order["total"] if order else 0.0,
            "open_item_count": sum(i["qty"] for i in order["items"]) if order else 0,
        })
    return result


@api_router.post("/tables", response_model=Table)
async def create_table(t: TableCreate, _: bool = Depends(require_auth)):
    tbl = Table(name=t.name)
    await db.tables.insert_one(tbl.model_dump())
    snap = await _table_snapshot(tbl.id)
    if snap:
        await _publish(_channel_tables(), "table", snap)
    return tbl


@api_router.delete("/tables/{table_id}")
async def delete_table(table_id: str, _: bool = Depends(require_auth)):
    open_order = await get_open_order(table_id)
    if open_order:
        raise HTTPException(400, "Bu masada açık adisyon var, önce ödemeyi kapatın")
    res = await db.tables.delete_one({"id": table_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Masa bulunamadı")
    await _publish(_channel_tables(), "table_deleted", {"id": table_id})
    return {"ok": True}


@api_router.put("/tables/{table_id}/note")
async def update_table_note(table_id: str, req: TableNoteUpdate, _: bool = Depends(require_auth)):
    t = await db.tables.find_one({"id": table_id}, {"_id": 0})
    if not t:
        raise HTTPException(404, "Masa bulunamadı")
    note = (req.note or "").strip()[:280]
    await db.tables.update_one({"id": table_id}, {"$set": {"note": note}})
    snap = await _table_snapshot(table_id)
    if snap:
        await _publish(_channel_tables(), "table", snap)
    return {"id": table_id, "note": note}


# --------- Orders / Adisyon ---------
@api_router.get("/orders/table/{table_id}")
async def get_table_order(table_id: str, _: bool = Depends(require_auth)):
    order = await get_open_order(table_id)
    return order  # may be None


@api_router.post("/orders/table/{table_id}/add")
async def add_item(table_id: str, req: AddItemRequest, _: bool = Depends(require_auth)):
    table = await db.tables.find_one({"id": table_id}, {"_id": 0})
    if not table:
        raise HTTPException(404, "Masa bulunamadı")
    product = await db.products.find_one({"id": req.product_id}, {"_id": 0})
    if not product:
        raise HTTPException(404, "Ürün bulunamadı")

    # Determine price + size label
    size_label = None
    if product["category"] == "hot":
        available_sizes = product.get("available_sizes")
        allowed_sizes = available_sizes if isinstance(available_sizes, list) and available_sizes else ALL_HOT_SIZES
        if req.size not in allowed_sizes:
            raise HTTPException(400, "Bu ürün için seçilen boy aktif değil")
        unit_price = product[f"price_{req.size}"]
        size_label = req.size
    else:
        unit_price = product["price"]
        size_label = "standart" if product["category"] == "cold" else None

    # Extras only allowed for hot drinks; snapshot & add to unit_price
    extras_snap = []
    if req.extra_ids:
        allowed = product.get("allowed_extra_ids")
        eff_ids = req.extra_ids if allowed is None else [i for i in req.extra_ids if i in allowed]
        extras_snap = await _snapshot_extras(eff_ids)
        unit_price = round(unit_price + sum(e["price"] for e in extras_snap), 2)
    sig = _extras_sig(extras_snap)

    order = await get_open_order(table_id)
    if not order:
        order_obj = Order(table_id=table_id, table_name=table["name"])
        order = order_obj.model_dump()
        await db.orders.insert_one(order)

    # Merge with existing same product+size+extras signature
    merged = False
    for it in order["items"]:
        if (
            it["product_id"] == req.product_id
            and it.get("size") == size_label
            and _extras_sig(it.get("extras", [])) == sig
        ):
            it["qty"] += req.qty
            merged = True
            break
    if not merged:
        item = OrderItem(
            product_id=req.product_id,
            name=product["name"],
            size=size_label,
            unit_price=unit_price,
            qty=req.qty,
            extras=extras_snap,
        )
        order["items"].append(item.model_dump())

    order["total"] = compute_subtotal(order["items"])  # placeholder overridden below
    await apply_current_totals(order)
    await db.orders.update_one({"id": order["id"]}, {"$set": {
        "items": order["items"],
        "subtotal": order["subtotal"],
        "total": order["total"],
        "discount_percent": order["discount_percent"],
    }})
    order = await db.orders.find_one({"id": order["id"]}, {"_id": 0})
    await _broadcast_order_change(table_id)
    return order


@api_router.post("/orders/table/{table_id}/remove/{item_id}")
async def remove_item(table_id: str, item_id: str, _: bool = Depends(require_auth)):
    order = await get_open_order(table_id)
    if not order:
        raise HTTPException(404, "Açık adisyon yok")
    new_items = []
    changed = False
    for it in order["items"]:
        if it["id"] == item_id:
            if it["qty"] > 1:
                it["qty"] -= 1
                new_items.append(it)
            # else drop
            changed = True
        else:
            new_items.append(it)
    if not changed:
        raise HTTPException(404, "Ürün bulunamadı")
    if not new_items:
        await db.orders.delete_one({"id": order["id"]})
        await _broadcast_order_change(table_id)
        return None
    order["items"] = new_items
    await apply_current_totals(order)
    await db.orders.update_one({"id": order["id"]}, {"$set": {
        "items": order["items"],
        "subtotal": order["subtotal"],
        "total": order["total"],
        "discount_percent": order["discount_percent"],
    }})
    order = await db.orders.find_one({"id": order["id"]}, {"_id": 0})
    await _broadcast_order_change(table_id)
    return order


@api_router.post("/orders/table/{table_id}/delete-item/{item_id}")
async def delete_item(table_id: str, item_id: str, _: bool = Depends(require_auth)):
    order = await get_open_order(table_id)
    if not order:
        raise HTTPException(404, "Açık adisyon yok")
    new_items = [it for it in order["items"] if it["id"] != item_id]
    if len(new_items) == len(order["items"]):
        raise HTTPException(404, "Ürün bulunamadı")
    if not new_items:
        await db.orders.delete_one({"id": order["id"]})
        await _broadcast_order_change(table_id)
        return None
    order["items"] = new_items
    await apply_current_totals(order)
    await db.orders.update_one({"id": order["id"]}, {"$set": {
        "items": order["items"],
        "subtotal": order["subtotal"],
        "total": order["total"],
        "discount_percent": order["discount_percent"],
    }})
    order = await db.orders.find_one({"id": order["id"]}, {"_id": 0})
    await _broadcast_order_change(table_id)
    return order


@api_router.post("/orders/table/{table_id}/pay")
async def pay_order(table_id: str, _: bool = Depends(require_auth)):
    order = await get_open_order(table_id)
    if not order:
        raise HTTPException(404, "Açık adisyon yok")
    await apply_current_totals(order)
    paid_at = datetime.now(timezone.utc).isoformat()
    await db.orders.update_one(
        {"id": order["id"]},
        {"$set": {
            "status": "paid",
            "paid_at": paid_at,
            "subtotal": order["subtotal"],
            "total": order["total"],
            "discount_percent": order["discount_percent"],
        }},
    )
    order["status"] = "paid"
    order["paid_at"] = paid_at
    await _broadcast_order_change(table_id)
    return order


# --------- SSE realtime streams ---------
def _sse_check_token(token: str) -> None:
    if token != SESSION_TOKEN:
        raise HTTPException(status_code=401, detail="Yetkisiz")


async def _sse_stream(channel: str, initial_event: Optional[dict], request: Request):
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    _subs.setdefault(channel, []).append(q)

    async def gen():
        try:
            yield ": connected\n\n"
            if initial_event:
                yield f"event: {initial_event['type']}\ndata: {json.dumps(initial_event['data'])}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=20.0)
                    yield f"event: {ev['type']}\ndata: {json.dumps(ev['data'])}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            try:
                _subs.get(channel, []).remove(q)
            except ValueError:
                pass

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@api_router.get("/orders/stream/{table_id}")
async def stream_order(table_id: str, request: Request, token: str = ""):
    _sse_check_token(token)
    initial = {"type": "order", "data": await get_open_order(table_id)}
    return await _sse_stream(_channel_order(table_id), initial, request)


@api_router.get("/tables/stream")
async def stream_tables(request: Request, token: str = ""):
    _sse_check_token(token)
    # Send initial snapshot of all tables
    tables = await db.tables.find({}, {"_id": 0}).sort("created_at", 1).to_list(500)
    payload = []
    for t in tables:
        snap = await _table_snapshot(t["id"])
        if snap:
            payload.append(snap)
    initial = {"type": "snapshot", "data": payload}
    return await _sse_stream(_channel_tables(), initial, request)


@api_router.get("/displays/config")
async def get_display_config(_: bool = Depends(require_auth)):
    doc = await db.settings.find_one({"_id": "display_config"}, {"_id": 0}) or {}
    return {
        "screen1": doc.get("screen1", DisplayScreenConfig().model_dump()),
        "screen2": doc.get("screen2", DisplayScreenConfig().model_dump()),
    }


@api_router.put("/displays/config")
async def update_display_config(req: DisplayConfigRequest, _: bool = Depends(require_auth)):
    all_ids = set(req.screen1.product_ids + req.screen2.product_ids)
    existing = await db.products.find({"id": {"$in": list(all_ids)}}, {"id": 1}).to_list(1000)
    valid_ids = {p["id"] for p in existing}

    def clean(screen: DisplayScreenConfig):
        return {
            "product_ids": [pid for pid in screen.product_ids if pid in valid_ids],
            "media_urls": [url.strip() for url in screen.media_urls if url and url.strip()][:30],
            "rotation_seconds": screen.rotation_seconds,
            "rotation_degrees": screen.rotation_degrees,
        }

    payload = {"_id": "display_config", "screen1": clean(req.screen1), "screen2": clean(req.screen2)}
    await db.settings.replace_one({"_id": "display_config"}, payload, upsert=True)
    return {"screen1": payload["screen1"], "screen2": payload["screen2"]}


async def _public_display_payload(screen_id: str):
    if screen_id not in ("screen-1", "screen-2"):
        raise HTTPException(404, "Ekran bulunamadı")
    key = "screen1" if screen_id == "screen-1" else "screen2"
    doc = await db.settings.find_one({"_id": "display_config"}, {"_id": 0}) or {}
    screen = doc.get(key, DisplayScreenConfig().model_dump())
    product_ids = screen.get("product_ids", [])
    products = await db.products.find({"id": {"$in": product_ids}}, {"_id": 0}).to_list(1000)
    by_id = {p["id"]: p for p in products}
    return {
        "screen_id": screen_id,
        "rotation_seconds": screen.get("rotation_seconds", 12),
        "rotation_degrees": screen.get("rotation_degrees", 0),
        "media_urls": screen.get("media_urls", []),
        "products": [by_id[pid] for pid in product_ids if pid in by_id],
    }


@api_router.get("/public/displays/{screen_id}")
async def public_display(screen_id: str):
    return await _public_display_payload(screen_id)


# --------- QR Public Endpoints (customer-facing, no auth) ---------
@api_router.get("/public/menu")
async def public_menu():
    docs = await db.products.find({}, {"_id": 0}).sort("created_at", 1).to_list(1000)
    return docs


@api_router.get("/public/extras")
async def public_extras():
    docs = await db.extras.find({}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return docs


@api_router.get("/public/table/{table_id}")
async def public_table(table_id: str):
    t = await db.tables.find_one({"id": table_id}, {"_id": 0})
    if not t:
        raise HTTPException(404, "Masa bulunamadı")
    return {"id": t["id"], "name": t["name"]}


@api_router.get("/public/orders/table/{table_id}")
async def public_get_open_order(table_id: str):
    t = await db.tables.find_one({"id": table_id}, {"_id": 0})
    if not t:
        raise HTTPException(404, "Masa bulunamadı")
    order = await get_open_order(table_id)
    return order  # may be None


@api_router.post("/public/orders/table/{table_id}/remove/{item_id}")
async def public_remove_one(table_id: str, item_id: str):
    order = await get_open_order(table_id)
    if not order:
        raise HTTPException(404, "Açık adisyon yok")
    new_items = []
    changed = False
    for it in order["items"]:
        if it["id"] == item_id:
            if it["qty"] > 1:
                it["qty"] -= 1
                new_items.append(it)
            changed = True
        else:
            new_items.append(it)
    if not changed:
        raise HTTPException(404, "Ürün bulunamadı")
    if not new_items:
        await db.orders.delete_one({"id": order["id"]})
        await _broadcast_order_change(table_id, change_source="qr")
        return None
    order["items"] = new_items
    await apply_current_totals(order)
    await db.orders.update_one({"id": order["id"]}, {"$set": {
        "items": order["items"],
        "subtotal": order["subtotal"],
        "total": order["total"],
        "discount_percent": order["discount_percent"],
    }})
    await _broadcast_order_change(table_id, change_source="qr")
    return await db.orders.find_one({"id": order["id"]}, {"_id": 0})


@api_router.post("/public/orders/table/{table_id}/delete-item/{item_id}")
async def public_delete_item(table_id: str, item_id: str):
    order = await get_open_order(table_id)
    if not order:
        raise HTTPException(404, "Açık adisyon yok")
    new_items = [it for it in order["items"] if it["id"] != item_id]
    if len(new_items) == len(order["items"]):
        raise HTTPException(404, "Ürün bulunamadı")
    if not new_items:
        await db.orders.delete_one({"id": order["id"]})
        await _broadcast_order_change(table_id, change_source="qr")
        return None
    order["items"] = new_items
    await apply_current_totals(order)
    await db.orders.update_one({"id": order["id"]}, {"$set": {
        "items": order["items"],
        "subtotal": order["subtotal"],
        "total": order["total"],
        "discount_percent": order["discount_percent"],
    }})
    await _broadcast_order_change(table_id, change_source="qr")
    return await db.orders.find_one({"id": order["id"]}, {"_id": 0})


@api_router.post("/public/orders/table/{table_id}/add")
async def public_add(table_id: str, req: AddItemRequest):
    table = await db.tables.find_one({"id": table_id}, {"_id": 0})
    if not table:
        raise HTTPException(404, "Masa bulunamadı")
    product = await db.products.find_one({"id": req.product_id}, {"_id": 0})
    if not product:
        raise HTTPException(404, "Ürün bulunamadı")
    size_label = None
    if product["category"] == "hot":
        available_sizes = product.get("available_sizes")
        allowed_sizes = available_sizes if isinstance(available_sizes, list) and available_sizes else ALL_HOT_SIZES
        if req.size not in allowed_sizes:
            raise HTTPException(400, "Bu ürün için seçilen boy aktif değil")
        unit_price = product[f"price_{req.size}"]
        size_label = req.size
    else:
        unit_price = product["price"]
        size_label = "standart" if product["category"] == "cold" else None

    extras_snap = []
    if req.extra_ids:
        allowed = product.get("allowed_extra_ids")
        eff_ids = req.extra_ids if allowed is None else [i for i in req.extra_ids if i in allowed]
        extras_snap = await _snapshot_extras(eff_ids)
        unit_price = round(unit_price + sum(e["price"] for e in extras_snap), 2)
    sig = _extras_sig(extras_snap)

    order = await get_open_order(table_id)
    if not order:
        order_obj = Order(table_id=table_id, table_name=table["name"], source="qr")
        order = order_obj.model_dump()
        await db.orders.insert_one(order)

    merged = False
    for it in order["items"]:
        if (
            it["product_id"] == req.product_id
            and it.get("size") == size_label
            and _extras_sig(it.get("extras", [])) == sig
        ):
            it["qty"] += req.qty
            merged = True
            break
    if not merged:
        item = OrderItem(
            product_id=req.product_id,
            name=product["name"],
            size=size_label,
            unit_price=unit_price,
            qty=req.qty,
            extras=extras_snap,
        )
        order["items"].append(item.model_dump())

    await apply_current_totals(order)
    order["source"] = "qr"
    await db.orders.update_one(
        {"id": order["id"]},
        {"$set": {
            "items": order["items"],
            "subtotal": order["subtotal"],
            "total": order["total"],
            "discount_percent": order["discount_percent"],
            "source": "qr",
        }},
    )
    await _broadcast_order_change(table_id, change_source="qr")
    order = await db.orders.find_one({"id": order["id"]}, {"_id": 0})
    return order


# --------- Reports ---------
def _local_day_bounds(ref: datetime) -> (str, str):
    # Use UTC bounds; simple approach for MVP
    start = ref.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    return start.isoformat(), end.isoformat()


def _local_month_bounds(ref: datetime) -> (str, str):
    start = ref.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start.isoformat(), end.isoformat()


def _local_year_bounds(ref: datetime) -> (str, str):
    start = ref.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    end = start.replace(year=start.year + 1)
    return start.isoformat(), end.isoformat()


def _period_bounds(period: str):
    now = datetime.now(timezone.utc)
    if period == "yearly":
        return _local_year_bounds(now)
    if period == "monthly":
        return _local_month_bounds(now)
    return _local_day_bounds(now)


@api_router.get("/reports/summary")
async def reports_summary(_: bool = Depends(require_auth)):
    now = datetime.now(timezone.utc)
    d_start, d_end = _local_day_bounds(now)
    m_start, m_end = _local_month_bounds(now)
    y_start, y_end = _local_year_bounds(now)

    async def sum_range(start, end):
        cursor = db.orders.find({
            "status": "paid",
            "paid_at": {"$gte": start, "$lt": end},
        }, {"_id": 0})
        total = 0.0
        count = 0
        async for o in cursor:
            total += o.get("total", 0.0)
            count += 1
        return round(total, 2), count

    daily_total, daily_count = await sum_range(d_start, d_end)
    monthly_total, monthly_count = await sum_range(m_start, m_end)
    yearly_total, yearly_count = await sum_range(y_start, y_end)
    return {
        "daily_total": daily_total,
        "daily_order_count": daily_count,
        "monthly_total": monthly_total,
        "monthly_order_count": monthly_count,
        "yearly_total": yearly_total,
        "yearly_order_count": yearly_count,
    }


@api_router.get("/reports/products")
async def reports_products(period: str = "daily", _: bool = Depends(require_auth)):
    start, end = _period_bounds(period)

    cursor = db.orders.find({
        "status": "paid",
        "paid_at": {"$gte": start, "$lt": end},
    }, {"_id": 0})
    agg = {}
    async for o in cursor:
        for it in o.get("items", []):
            key = (it["name"], it.get("size") or "-")
            if key not in agg:
                agg[key] = {"name": it["name"], "size": it.get("size") or "-", "qty": 0, "revenue": 0.0}
            agg[key]["qty"] += it["qty"]
            agg[key]["revenue"] += it["unit_price"] * it["qty"]
    result = list(agg.values())
    for r in result:
        r["revenue"] = round(r["revenue"], 2)
    result.sort(key=lambda x: -x["qty"])
    return result


@api_router.get("/reports/orders")
async def reports_orders(period: str = "daily", _: bool = Depends(require_auth)):
    start, end = _period_bounds(period)
    docs = await db.orders.find({
        "status": "paid",
        "paid_at": {"$gte": start, "$lt": end},
    }, {"_id": 0}).sort("paid_at", -1).to_list(2000)
    result = []
    for o in docs:
        items_count = sum(i.get("qty", 0) for i in o.get("items", []))
        result.append({
            "id": o["id"],
            "table_name": o.get("table_name", ""),
            "paid_at": o.get("paid_at"),
            "total": o.get("total", 0.0),
            "subtotal": o.get("subtotal", 0.0),
            "discount_percent": o.get("discount_percent", 0),
            "item_count": items_count,
            "items": o.get("items", []),
        })
    return result


@api_router.delete("/reports/orders/{order_id}")
async def delete_paid_order(order_id: str, _: bool = Depends(require_auth)):
    res = await db.orders.delete_one({"id": order_id, "status": "paid"})
    if res.deleted_count == 0:
        raise HTTPException(404, "Sipariş bulunamadı")
    return {"ok": True}


@api_router.delete("/reports/orders")
async def delete_paid_orders_period(period: str = "daily", _: bool = Depends(require_auth)):
    start, end = _period_bounds(period)
    res = await db.orders.delete_many({
        "status": "paid",
        "paid_at": {"$gte": start, "$lt": end},
    })
    return {"deleted": res.deleted_count}


@api_router.get("/reports/timeseries")
async def reports_timeseries(period: str = "weekly", _: bool = Depends(require_auth)):
    """Return a time-bucketed sales series.
    period=weekly -> last 7 days, one bucket per day.
    period=monthly -> last 12 months, one bucket per month.
    """
    now = datetime.now(timezone.utc)
    buckets = []
    if period == "monthly":
        y, m = now.year, now.month
        for i in range(11, -1, -1):
            mm = m - i
            yy = y
            while mm <= 0:
                mm += 12
                yy -= 1
            start = datetime(yy, mm, 1, tzinfo=timezone.utc)
            end = datetime(yy + 1, 1, 1, tzinfo=timezone.utc) if mm == 12 else datetime(yy, mm + 1, 1, tzinfo=timezone.utc)
            buckets.append({
                "start": start.isoformat(),
                "end": end.isoformat(),
                "label": f"{start.strftime('%b')} {yy % 100:02d}",
                "date": start.date().isoformat(),
            })
    else:
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        tr_days = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
        for i in range(6, -1, -1):
            start = today_start - timedelta(days=i)
            end = start + timedelta(days=1)
            buckets.append({
                "start": start.isoformat(),
                "end": end.isoformat(),
                "label": tr_days[start.weekday()] + " " + start.strftime("%d"),
                "date": start.date().isoformat(),
            })

    result = []
    for b in buckets:
        cursor = db.orders.find({
            "status": "paid",
            "paid_at": {"$gte": b["start"], "$lt": b["end"]},
        }, {"_id": 0, "total": 1})
        total = 0.0
        count = 0
        async for o in cursor:
            total += o.get("total", 0.0)
            count += 1
        result.append({
            "date": b["date"],
            "label": b["label"],
            "total": round(total, 2),
            "order_count": count,
        })
    return result


# --------- Seed ---------
@api_router.post("/seed")
async def seed(_: bool = Depends(require_auth)):
    p_count = await db.products.count_documents({})
    t_count = await db.tables.count_documents({})
    if p_count == 0:
        seed_products = [
            {"name": "Espresso", "category": "hot", "price_tall": 55, "price_grande": 65, "price_venti": 75},
            {"name": "Americano", "category": "hot", "price_tall": 60, "price_grande": 70, "price_venti": 80},
            {"name": "Latte", "category": "hot", "price_tall": 70, "price_grande": 80, "price_venti": 90},
            {"name": "Cappuccino", "category": "hot", "price_tall": 70, "price_grande": 80, "price_venti": 90},
            {"name": "Mocha", "category": "hot", "price_tall": 80, "price_grande": 90, "price_venti": 100},
            {"name": "Filtre Kahve", "category": "hot", "price_tall": 55, "price_grande": 65, "price_venti": 75},
            {"name": "Ice Latte", "category": "cold", "price": 85},
            {"name": "Ice Americano", "category": "cold", "price": 75},
            {"name": "Ice Mocha", "category": "cold", "price": 95},
            {"name": "Limonata", "category": "cold", "price": 70},
            {"name": "Cheesecake", "category": "other", "price": 120},
            {"name": "Kek", "category": "other", "price": 80},
            {"name": "Kruvasan", "category": "other", "price": 70},
            {"name": "Su", "category": "other", "price": 20},
        ]
        for sp in seed_products:
            prod = Product(**sp)
            await db.products.insert_one(prod.model_dump())
    if t_count == 0:
        for i in range(1, 9):
            tbl = Table(name=f"Masa {i}")
            await db.tables.insert_one(tbl.model_dump())
    e_count = await db.extras.count_documents({})
    if e_count == 0:
        seed_extras = [
            {"name": "Ekstra Süt", "price": 10},
            {"name": "Ekstra Shot", "price": 15},
            {"name": "Vanilya Şurubu", "price": 8},
            {"name": "Beyaz Çikolata Şurubu", "price": 8},
            {"name": "Karamel Şurubu", "price": 8},
            {"name": "Fındık Şurubu", "price": 8},
            {"name": "Toffee Şurubu", "price": 10},
            {"name": "Bitter Çikolata Şurubu", "price": 8},
        ]
        for se in seed_extras:
            ex = Extra(**se)
            await db.extras.insert_one(ex.model_dump())
    return {"ok": True}


# ---------------------------------------
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


PREVIEW_CATALOG_VERSION = "preview-catalog-2026-08-30-v2-product-replace"


async def sync_preview_catalog():
    catalog_path = ROOT_DIR / "preview_catalog.json"
    if not catalog_path.exists():
        logger.warning("Preview catalog file not found; skipping catalog sync")
        return
    marker = await db.settings.find_one({"_id": "app"}, {"catalog_sync_version": 1}) or {}
    if marker.get("catalog_sync_version") == PREVIEW_CATALOG_VERSION:
        return
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    product_documents = catalog.get("products", [])
    product_ids = [document.get("id") for document in product_documents if document.get("id")]
    if not product_ids:
        raise RuntimeError("Preview catalog has no products; refusing destructive product sync")

    # Products are intentionally replaced to match the current preview exactly.
    # Tables, extras, and orders are preserved; orders contain their own snapshots.
    delete_result = await db.products.delete_many({"id": {"$nin": product_ids}})
    for collection_name in ("products", "tables", "extras"):
        for document in catalog.get(collection_name, []):
            await db[collection_name].replace_one({"id": document["id"]}, document, upsert=True)
    await db.settings.update_one(
        {"_id": "app"},
        {"$set": {"catalog_sync_version": PREVIEW_CATALOG_VERSION, "catalog_synced_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    logger.info(
        "Preview catalog synced: %s products (%s old products removed), %s tables, %s extras",
        len(product_documents),
        delete_result.deleted_count,
        len(catalog.get("tables", [])),
        len(catalog.get("extras", [])),
    )


async def ensure_display_defaults():
    if await db.settings.find_one({"_id": "display_config"}, {"_id": 1}):
        return
    catalog_path = ROOT_DIR / "preview_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.exists() else {"products": []}
    products = catalog.get("products", [])
    hot_ids = [p["id"] for p in products if p.get("category") == "hot"]
    non_hot_ids = [p["id"] for p in products if p.get("category") in ("cold", "other")]
    default_screen = {"product_ids": hot_ids[:12], "media_urls": ["/real-coffee-menu.jpg", "/real-coffee-cup.png", "/real-coffee-loop.gif"], "rotation_seconds": 12, "rotation_degrees": 0}
    second_screen = {"product_ids": non_hot_ids[:12], "media_urls": ["/real-coffee-menu.jpg", "/real-coffee-cup.png", "/real-coffee-loop.gif"], "rotation_seconds": 12, "rotation_degrees": 0}
    await db.settings.insert_one({"_id": "display_config", "screen1": default_screen, "screen2": second_screen})
    logger.info("Default TV display configuration created for screen1 and screen2")


@app.on_event("startup")
async def startup_catalog_sync():
    await sync_preview_catalog()
    await ensure_display_defaults()


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
