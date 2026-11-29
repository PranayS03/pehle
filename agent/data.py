"""Loads the synthetic Marico workbook into plain Python structures.

Only openpyxl is needed, so the prototype runs on any laptop with Python 3.9+.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date, datetime

from openpyxl import load_workbook

DEFAULT_XLSX = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "marico_synthetic_data.xlsx")


@dataclass
class Product:
    sku: str
    brand: str
    name: str
    pack: str
    category: str
    mrp: float
    price: float  # distributor billing price, used for order value
    unit: str
    moq: int

    @property
    def label(self) -> str:
        return f"{self.name} {self.pack}"


@dataclass
class Purchase:
    sku: str
    order_date: date | None
    last_qty: int
    prev_qty: int
    avg_monthly: int
    days_since: int


@dataclass
class Retailer:
    rid: str
    name: str
    city: str
    state: str
    language: str
    outlet_type: str
    segment: str
    distributor: str
    contact: str
    monthly_sales: float
    calling_window: str = ""
    preferred_brands: list[str] = field(default_factory=list)
    purchase_frequency_days: int = 30
    typical_order_value: float = 0.0
    cross_sell: str = "No clear opportunity"
    do_not_call: bool = False
    history: dict[str, Purchase] = field(default_factory=dict)

    @property
    def days_since_last_order(self) -> int:
        return min((p.days_since for p in self.history.values()), default=999)


class DataStore:
    """All synthetic data, indexed for fast lookups by the agent."""

    def __init__(self, path: str = DEFAULT_XLSX):
        self.path = path
        wb = load_workbook(path, data_only=True, read_only=True)
        self.products: dict[str, Product] = {}
        self.retailers: dict[str, Retailer] = {}
        self.inventory: dict[tuple[str, str], dict] = {}
        self.scenarios: list[dict] = []
        self.data_notes: list[str] = []

        for r in self._rows(wb, "Product_Master"):
            p = Product(
                sku=r["SKU_ID"], brand=r["Brand"], name=r["Product_Name"], pack=str(r["Pack_Size"]),
                category=r["Category"], mrp=float(r["MRP_INR"]), price=float(r["Distributor_Billing_Price_INR"]),
                unit=str(r["Selling_Unit"]), moq=int(r["MOQ_Units"] or 1),
            )
            self.products[p.sku] = p

        for r in self._rows(wb, "Retailer_Master"):
            self.retailers[r["Retailer_ID"]] = Retailer(
                rid=r["Retailer_ID"], name=r["Retailer_Name"], city=r["City"], state=r["State"],
                language=r["Preferred_Language"], outlet_type=r["Outlet_Type"], segment=r["Retailer_Segment"],
                distributor=r["Distributor_ID"], contact=r["Synthetic_Contact_ID"],
                monthly_sales=float(r["Estimated_Monthly_Sales_INR"] or 0),
            )

        for r in self._rows(wb, "Retailer_Preferences"):
            ret = self.retailers.get(r["Retailer_ID"])
            if not ret:
                self.data_notes.append(f"Preference row for unknown retailer {r['Retailer_ID']} skipped")
                continue
            if r["Preferred_Language"] and r["Preferred_Language"] != ret.language:
                self.data_notes.append(f"{ret.rid}: language differs between sheets; using Retailer_Master")
            ret.calling_window = str(r["Preferred_Calling_Window"] or "")
            ret.preferred_brands = [b.strip() for b in str(r["Preferred_Brands"] or "").split(",") if b.strip()]
            ret.purchase_frequency_days = int(r["Purchase_Frequency_Days"] or 30)
            ret.typical_order_value = float(r["Typical_Order_Value_INR"] or 0)
            ret.cross_sell = str(r["Cross_Sell_Opportunity"] or "No clear opportunity")
            ret.do_not_call = str(r["Do_Not_Call_Flag"]).strip().lower() == "yes"

        for r in self._rows(wb, "Purchase_History"):
            ret = self.retailers.get(r["Retailer_ID"])
            if not ret or r["SKU_ID"] not in self.products:
                self.data_notes.append(f"History row {r['Transaction_ID']} has unknown retailer or SKU; skipped")
                continue
            d = r["Order_Date"]
            if isinstance(d, datetime):
                d = d.date()
            elif isinstance(d, str):
                try:
                    d = date.fromisoformat(d[:10])
                except ValueError:
                    d = None
            ret.history[r["SKU_ID"]] = Purchase(
                sku=r["SKU_ID"], order_date=d, last_qty=int(r["Last_Order_Quantity_Units"] or 0),
                prev_qty=int(r["Previous_Order_Quantity_Units"] or 0),
                avg_monthly=int(r["Average_Monthly_Quantity_Units"] or 0),
                days_since=int(r["Days_Since_Last_Order"] or 0),
            )

        for r in self._rows(wb, "Distributor_Inventory"):
            self.inventory[(r["Distributor_ID"], r["SKU_ID"])] = {
                "available": int(r["Available_Stock_Units"] or 0),
                "status": str(r["Stock_Status"] or ""),
                "updated": str(r["Last_Updated"])[:10],
            }

        for r in self._rows(wb, "Call_Scenarios"):
            self.scenarios.append({k: (str(v) if v is not None else "") for k, v in r.items()})

        # Record differences between the README and the actual data, for transparency.
        if len(self.scenarios) != 20:
            self.data_notes.append(f"README says 20 call scenarios; workbook has {len(self.scenarios)}")
        if len(self.inventory) != 100:
            self.data_notes.append(f"README says 100 inventory rows; workbook has {len(self.inventory)}")
        wb.close()

    @staticmethod
    def _rows(wb, sheet: str):
        ws = wb[sheet]
        it = ws.iter_rows(values_only=True)
        header = [str(h).strip() if h is not None else "" for h in next(it)]
        for row in it:
            if row is None or all(v is None for v in row):
                continue
            yield dict(zip(header, row))

    # ---- lookups -------------------------------------------------------
    def stock(self, distributor: str, sku: str) -> int:
        return self.inventory.get((distributor, sku), {}).get("available", 0)

    def stock_status(self, distributor: str, sku: str) -> str:
        return self.inventory.get((distributor, sku), {}).get("status", "Unknown")

    def reserve(self, distributor: str, sku: str, qty: int) -> None:
        """Reduce the snapshot after a confirmed order, so the next call sees updated stock."""
        row = self.inventory.get((distributor, sku))
        if row:
            row["available"] = max(0, row["available"] - qty)
            if row["available"] == 0:
                row["status"] = "Out of stock"
            elif row["available"] <= 15:
                row["status"] = "Low stock"
