from __future__ import annotations

import os
from pathlib import Path
from typing import Dict
from uuid import uuid4

import pandas as pd

from agent_portfolio_tracker.constants import (
    BANK_ACCOUNT_COLUMNS,
    CASHFLOW_COLUMNS,
    DATABASE_FILENAME,
    DEFAULT_INVESTMENT_BUCKETS,
    DEFAULT_SETTINGS,
    EXPENSE_FUND_COLUMNS,
    INVESTMENT_BASKET_COLUMNS,
    INVESTMENT_BASKET_SETTING_COLUMNS,
    INVESTMENT_BASKET_VALUE_COLUMNS,
    MONTHLY_BALANCE_COLUMNS,
    MONTHLY_EXPENSE_FUND_COLUMNS,
    MONTHLY_INVESTMENT_COLUMNS,
    MONTHLY_SELF_DECLARATION_COLUMNS,
    TRADE_COLUMNS,
)


class ExcelStorage:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or self._default_base_dir()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_dir / DATABASE_FILENAME
        self._migrate_legacy_database()
        self._ensure_workbook()

    def _default_base_dir(self) -> Path:
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "AgentPortfolioTracker"
        return Path.home() / "AppData" / "Roaming" / "AgentPortfolioTracker"

    def _migrate_legacy_database(self) -> None:
        legacy_path = Path.cwd() / DATABASE_FILENAME
        if self.db_path.exists() or not legacy_path.exists() or legacy_path == self.db_path:
            return
        legacy_path.replace(self.db_path)

    def _ensure_workbook(self) -> None:
        if self.db_path.exists():
            return

        with pd.ExcelWriter(self.db_path, engine="openpyxl") as writer:
            pd.DataFrame(columns=TRADE_COLUMNS).to_excel(
                writer, sheet_name="trades", index=False
            )
            pd.DataFrame(columns=CASHFLOW_COLUMNS).to_excel(
                writer, sheet_name="cashflow", index=False
            )
            pd.DataFrame(columns=BANK_ACCOUNT_COLUMNS).to_excel(
                writer, sheet_name="bank_accounts", index=False
            )
            pd.DataFrame(columns=MONTHLY_BALANCE_COLUMNS).to_excel(
                writer, sheet_name="monthly_balances", index=False
            )
            pd.DataFrame(columns=MONTHLY_INVESTMENT_COLUMNS).to_excel(
                writer, sheet_name="monthly_investments", index=False
            )
            pd.DataFrame(columns=MONTHLY_SELF_DECLARATION_COLUMNS).to_excel(
                writer, sheet_name="monthly_self_declaration", index=False
            )
            pd.DataFrame(columns=EXPENSE_FUND_COLUMNS).to_excel(
                writer, sheet_name="expense_funds", index=False
            )
            pd.DataFrame(columns=MONTHLY_EXPENSE_FUND_COLUMNS).to_excel(
                writer, sheet_name="monthly_expense_funds", index=False
            )
            pd.DataFrame(columns=INVESTMENT_BASKET_COLUMNS).to_excel(
                writer, sheet_name="investment_baskets", index=False
            )
            pd.DataFrame(columns=INVESTMENT_BASKET_VALUE_COLUMNS).to_excel(
                writer, sheet_name="investment_basket_values", index=False
            )
            pd.DataFrame([{"key": "tolerance_percent", "value": "5"}]).to_excel(
                writer, sheet_name="investment_basket_settings", index=False
            )
            pd.DataFrame(
                [{"key": key, "value": value} for key, value in DEFAULT_SETTINGS.items()]
            ).to_excel(writer, sheet_name="settings", index=False)

    def load_trades(self) -> pd.DataFrame:
        return self._read_sheet("trades", TRADE_COLUMNS)

    def load_cashflow(self) -> pd.DataFrame:
        return self._read_sheet("cashflow", CASHFLOW_COLUMNS)

    def load_settings(self) -> Dict[str, str]:
        frame = self._read_sheet("settings", ["key", "value"])
        if frame.empty:
            return DEFAULT_SETTINGS.copy()
        values = {
            str(row["key"]): "" if pd.isna(row["value"]) else str(row["value"])
            for _, row in frame.iterrows()
        }
        merged = DEFAULT_SETTINGS.copy()
        merged.update(values)
        return merged

    def save_settings(self, settings: Dict[str, str]) -> None:
        existing = DEFAULT_SETTINGS.copy()
        existing.update(settings)
        frame = pd.DataFrame(
            [{"key": key, "value": value} for key, value in existing.items()]
        )
        self._write_sheet("settings", frame)

    def add_trade(self, payload: Dict[str, object]) -> None:
        trades = self.load_trades()
        payload = {"trade_id": uuid4().hex[:8], **payload}
        updated = pd.concat([trades, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("trades", updated[TRADE_COLUMNS])

    def update_trade(self, trade_id: str, payload: Dict[str, object]) -> None:
        trades = self.load_trades()
        if trades.empty:
            return
        mask = trades["trade_id"].astype(str) == str(trade_id)
        if not mask.any():
            return
        for key, value in payload.items():
            if key in trades.columns:
                trades.loc[mask, key] = value
        self._write_sheet("trades", trades[TRADE_COLUMNS])

    def delete_trade(self, trade_id: str) -> None:
        trades = self.load_trades()
        if trades.empty:
            return
        updated = trades[trades["trade_id"].astype(str) != str(trade_id)].copy()
        self._write_sheet("trades", updated[TRADE_COLUMNS])

    def add_cashflow(self, payload: Dict[str, object]) -> None:
        entries = self.load_cashflow()
        payload = {"entry_id": uuid4().hex[:8], **payload}
        updated = pd.concat([entries, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("cashflow", updated[CASHFLOW_COLUMNS])

    def load_bank_accounts(self) -> pd.DataFrame:
        return self._read_sheet("bank_accounts", BANK_ACCOUNT_COLUMNS)

    def add_bank_account(self, account_name: str) -> str:
        accounts = self.load_bank_accounts()
        account_id = uuid4().hex[:8]
        payload = {
            "account_id": account_id,
            "account_name": account_name,
            "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        }
        updated = pd.concat([accounts, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("bank_accounts", updated[BANK_ACCOUNT_COLUMNS])
        return account_id

    def update_bank_account(self, account_id: str, account_name: str) -> None:
        accounts = self.load_bank_accounts()
        if accounts.empty:
            return
        mask = accounts["account_id"].astype(str) == str(account_id)
        if not mask.any():
            return
        accounts.loc[mask, "account_name"] = account_name
        self._write_sheet("bank_accounts", accounts[BANK_ACCOUNT_COLUMNS])

    def delete_bank_account(self, account_id: str) -> None:
        accounts = self.load_bank_accounts()
        balances = self.load_monthly_balances()
        updated_accounts = accounts[accounts["account_id"].astype(str) != str(account_id)].copy()
        updated_balances = balances[balances["account_id"].astype(str) != str(account_id)].copy()
        self._write_sheet("bank_accounts", updated_accounts[BANK_ACCOUNT_COLUMNS])
        self._write_sheet("monthly_balances", updated_balances[MONTHLY_BALANCE_COLUMNS])

    def load_monthly_balances(self) -> pd.DataFrame:
        return self._read_sheet("monthly_balances", MONTHLY_BALANCE_COLUMNS)

    def set_monthly_balance(
        self, year: int, month_index: int, account_id: str, amount_irt: float
    ) -> None:
        balances = self.load_monthly_balances()
        mask = (
            balances["year"].astype(str) == str(year)
        ) & (
            balances["month_index"].astype(str) == str(month_index)
        ) & (
            balances["account_id"].astype(str) == str(account_id)
        )
        payload = {
            "year": year,
            "month_index": month_index,
            "account_id": account_id,
            "amount_irt": amount_irt,
        }
        if mask.any():
            for key, value in payload.items():
                balances.loc[mask, key] = value
            updated = balances
        else:
            updated = pd.concat([balances, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("monthly_balances", updated[MONTHLY_BALANCE_COLUMNS])

    def load_monthly_investments(self) -> pd.DataFrame:
        return self._read_sheet("monthly_investments", MONTHLY_INVESTMENT_COLUMNS)

    def set_monthly_investment(self, year: int, month_index: int, investment_irt: float) -> None:
        investments = self.load_monthly_investments()
        mask = (
            investments["year"].astype(str) == str(year)
        ) & (
            investments["month_index"].astype(str) == str(month_index)
        )
        payload = {
            "year": year,
            "month_index": month_index,
            "investment_irt": investment_irt,
        }
        if mask.any():
            for key, value in payload.items():
                investments.loc[mask, key] = value
            updated = investments
        else:
            updated = pd.concat([investments, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("monthly_investments", updated[MONTHLY_INVESTMENT_COLUMNS])

    def load_monthly_self_declaration(self) -> pd.DataFrame:
        return self._read_sheet("monthly_self_declaration", MONTHLY_SELF_DECLARATION_COLUMNS)

    def set_monthly_self_declaration(self, year: int, month_index: int, payload: Dict[str, object]) -> None:
        declarations = self.load_monthly_self_declaration()
        mask = (
            declarations["year"].astype(str) == str(year)
        ) & (
            declarations["month_index"].astype(str) == str(month_index)
        )
        full_payload = {"year": year, "month_index": month_index, **payload}
        if mask.any():
            for key, value in full_payload.items():
                if key in declarations.columns:
                    declarations.loc[mask, key] = value
            updated = declarations
        else:
            updated = pd.concat([declarations, pd.DataFrame([full_payload])], ignore_index=True)
        self._write_sheet("monthly_self_declaration", updated[MONTHLY_SELF_DECLARATION_COLUMNS])

    def load_expense_funds(self) -> pd.DataFrame:
        return self._read_sheet("expense_funds", EXPENSE_FUND_COLUMNS)

    def add_expense_fund(self, fund_name: str) -> str:
        funds = self.load_expense_funds()
        fund_id = uuid4().hex[:8]
        payload = {
            "fund_id": fund_id,
            "fund_name": fund_name,
            "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        }
        updated = pd.concat([funds, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("expense_funds", updated[EXPENSE_FUND_COLUMNS])
        return fund_id

    def update_expense_fund(self, fund_id: str, fund_name: str) -> None:
        funds = self.load_expense_funds()
        if funds.empty:
            return
        mask = funds["fund_id"].astype(str) == str(fund_id)
        if not mask.any():
            return
        funds.loc[mask, "fund_name"] = fund_name
        self._write_sheet("expense_funds", funds[EXPENSE_FUND_COLUMNS])

    def delete_expense_fund(self, fund_id: str) -> None:
        funds = self.load_expense_funds()
        monthly = self.load_monthly_expense_funds()
        updated_funds = funds[funds["fund_id"].astype(str) != str(fund_id)].copy()
        updated_monthly = monthly[monthly["fund_id"].astype(str) != str(fund_id)].copy()
        self._write_sheet("expense_funds", updated_funds[EXPENSE_FUND_COLUMNS])
        self._write_sheet("monthly_expense_funds", updated_monthly[MONTHLY_EXPENSE_FUND_COLUMNS])

    def load_monthly_expense_funds(self) -> pd.DataFrame:
        return self._read_sheet("monthly_expense_funds", MONTHLY_EXPENSE_FUND_COLUMNS)

    def set_monthly_expense_fund(
        self,
        year: int,
        month_index: int,
        fund_id: str,
        allocation_percent: float,
        spent_amount_irt: float,
    ) -> None:
        funds = self.load_monthly_expense_funds()
        year_values = pd.to_numeric(funds["year"], errors="coerce").fillna(0).astype(int)
        month_values = pd.to_numeric(funds["month_index"], errors="coerce").fillna(0).astype(int)
        mask = (
            year_values == int(year)
        ) & (
            month_values == int(month_index)
        ) & (
            funds["fund_id"].astype(str) == str(fund_id)
        )
        payload = {
            "year": year,
            "month_index": month_index,
            "fund_id": fund_id,
            "allocation_percent": allocation_percent,
            "spent_amount_irt": spent_amount_irt,
        }
        if mask.any():
            for key, value in payload.items():
                funds.loc[mask, key] = value
            updated = funds
        else:
            updated = pd.concat([funds, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("monthly_expense_funds", updated[MONTHLY_EXPENSE_FUND_COLUMNS])

    def load_investment_baskets(self) -> pd.DataFrame:
        baskets = self._read_sheet("investment_baskets", INVESTMENT_BASKET_COLUMNS)
        existing_names = set(baskets["bucket_name"].astype(str)) if not baskets.empty else set()
        default_rows = []
        for index, bucket_name in enumerate(DEFAULT_INVESTMENT_BUCKETS, start=1):
            if bucket_name in existing_names:
                continue
            default_rows.append(
                {
                    "bucket_id": uuid4().hex[:8],
                    "bucket_name": bucket_name,
                    "is_default": True,
                    "sort_order": index,
                    "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                }
            )
        if default_rows:
            baskets = pd.concat([baskets, pd.DataFrame(default_rows)], ignore_index=True)
            self._write_sheet("investment_baskets", baskets[INVESTMENT_BASKET_COLUMNS])
        return baskets[INVESTMENT_BASKET_COLUMNS].copy()

    def add_investment_basket(self, bucket_name: str) -> str:
        baskets = self.load_investment_baskets()
        sort_order = len(baskets) + 1
        bucket_id = uuid4().hex[:8]
        payload = {
            "bucket_id": bucket_id,
            "bucket_name": bucket_name,
            "is_default": False,
            "sort_order": sort_order,
            "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        }
        updated = pd.concat([baskets, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("investment_baskets", updated[INVESTMENT_BASKET_COLUMNS])
        return bucket_id

    def update_investment_basket(self, bucket_id: str, bucket_name: str) -> None:
        baskets = self.load_investment_baskets()
        if baskets.empty:
            return
        mask = baskets["bucket_id"].astype(str) == str(bucket_id)
        if not mask.any():
            return
        baskets.loc[mask, "bucket_name"] = bucket_name
        self._write_sheet("investment_baskets", baskets[INVESTMENT_BASKET_COLUMNS])

    def delete_investment_basket(self, bucket_id: str) -> None:
        baskets = self.load_investment_baskets()
        values = self.load_investment_basket_values()
        updated_baskets = baskets[baskets["bucket_id"].astype(str) != str(bucket_id)].copy()
        updated_values = values[values["bucket_id"].astype(str) != str(bucket_id)].copy()
        self._write_sheet("investment_baskets", updated_baskets[INVESTMENT_BASKET_COLUMNS])
        self._write_sheet("investment_basket_values", updated_values[INVESTMENT_BASKET_VALUE_COLUMNS])

    def load_investment_basket_values(self) -> pd.DataFrame:
        return self._read_sheet("investment_basket_values", INVESTMENT_BASKET_VALUE_COLUMNS)

    def set_investment_basket_value(
        self,
        bucket_id: str,
        asset_value_irt: float,
        target_percent: float,
        is_manual: bool,
    ) -> None:
        values = self.load_investment_basket_values()
        mask = values["bucket_id"].astype(str) == str(bucket_id)
        payload = {
            "bucket_id": bucket_id,
            "asset_value_irt": asset_value_irt,
            "target_percent": target_percent,
            "is_manual": is_manual,
            "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        }
        if mask.any():
            for key, value in payload.items():
                values.loc[mask, key] = value
            updated = values
        else:
            updated = pd.concat([values, pd.DataFrame([payload])], ignore_index=True)
        self._write_sheet("investment_basket_values", updated[INVESTMENT_BASKET_VALUE_COLUMNS])

    def load_investment_basket_settings(self) -> Dict[str, str]:
        frame = self._read_sheet("investment_basket_settings", INVESTMENT_BASKET_SETTING_COLUMNS)
        defaults = {"tolerance_percent": "5"}
        if frame.empty:
            return defaults
        values = {
            str(row["key"]): "" if pd.isna(row["value"]) else str(row["value"])
            for _, row in frame.iterrows()
        }
        defaults.update(values)
        return defaults

    def save_investment_basket_settings(self, settings: Dict[str, str]) -> None:
        defaults = {"tolerance_percent": "5"}
        defaults.update(settings)
        frame = pd.DataFrame(
            [{"key": key, "value": value} for key, value in defaults.items()]
        )
        self._write_sheet("investment_basket_settings", frame[INVESTMENT_BASKET_SETTING_COLUMNS])

    def export_section(self, section_key: str, file_path: str | Path, year: int | None = None) -> None:
        export_map = {
            "trades": self._export_trades_section,
            "income_expense": self._export_income_expense_section,
            "expense_funds": self._export_expense_funds_section,
            "investment_basket": self._export_investment_basket_section,
            "settings": self._export_settings_section,
        }
        handler = export_map.get(section_key)
        if not handler:
            raise ValueError(f"Unknown section key: {section_key}")
        handler(Path(file_path), year)

    def import_section(self, section_key: str, file_path: str | Path, year: int | None = None) -> None:
        import_map = {
            "trades": self._import_trades_section,
            "income_expense": self._import_income_expense_section,
            "expense_funds": self._import_expense_funds_section,
            "investment_basket": self._import_investment_basket_section,
            "settings": self._import_settings_section,
        }
        handler = import_map.get(section_key)
        if not handler:
            raise ValueError(f"Unknown section key: {section_key}")
        handler(Path(file_path), year)

    def _recent_years_window(self, years: list[int]) -> list[int]:
        clean_years = sorted({int(year) for year in years if int(year) > 0})
        if not clean_years:
            return []
        max_year = max(clean_years)
        min_year = max_year - 9
        return [year for year in clean_years if year >= min_year]

    def _read_sheet(self, sheet_name: str, columns: list[str]) -> pd.DataFrame:
        try:
            frame = pd.read_excel(self.db_path, sheet_name=sheet_name, engine="openpyxl")
        except ValueError:
            frame = pd.DataFrame(columns=columns)

        for column in columns:
            if column not in frame.columns:
                frame[column] = pd.Series(dtype="object")
        return frame[columns].copy()

    def _write_sheet(self, sheet_name: str, frame: pd.DataFrame) -> None:
        with pd.ExcelWriter(
            self.db_path,
            engine="openpyxl",
            mode="a",
            if_sheet_exists="replace",
        ) as writer:
            frame.to_excel(writer, sheet_name=sheet_name, index=False)

    def _read_external_sheet(self, file_path: Path, sheet_name: str, columns: list[str]) -> pd.DataFrame:
        try:
            frame = pd.read_excel(file_path, sheet_name=sheet_name, engine="openpyxl")
        except ValueError:
            frame = pd.DataFrame(columns=columns)

        for column in columns:
            if column not in frame.columns:
                frame[column] = pd.Series(dtype="object")
        return frame[columns].copy()

    def _export_trades_section(self, file_path: Path, year: int | None = None) -> None:
        trades = self.load_trades().copy()
        export_frame = trades[
            ["coin_symbol", "coin_name", "quantity", "buy_price_usd", "buy_usdt_irt", "trade_date", "created_at"]
        ] if not trades.empty else pd.DataFrame(
            columns=["coin_symbol", "coin_name", "quantity", "buy_price_usd", "buy_usdt_irt", "trade_date", "created_at"]
        )
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            export_frame.to_excel(writer, sheet_name="trades", index=False)

    def _import_trades_section(self, file_path: Path, year: int | None = None) -> None:
        columns = ["coin_symbol", "coin_name", "quantity", "buy_price_usd", "buy_usdt_irt", "trade_date", "created_at"]
        frame = self._read_external_sheet(file_path, "trades", columns)
        if frame.empty:
            updated = pd.DataFrame(columns=TRADE_COLUMNS)
        else:
            frame["trade_id"] = [uuid4().hex[:8] for _ in range(len(frame))]
            updated = frame[TRADE_COLUMNS]
        self._write_sheet("trades", updated)

    def _export_income_expense_section(self, file_path: Path, year: int | None = None) -> None:
        accounts = self.load_bank_accounts()
        balances = self.load_monthly_balances()
        investments = self.load_monthly_investments()
        declarations = self.load_monthly_self_declaration()

        account_names = accounts["account_name"].astype(str).tolist()
        account_lookup = {
            str(row["account_id"]): str(row["account_name"])
            for _, row in accounts.iterrows()
        }
        years = sorted(
            {
                int(value)
                for value in pd.concat(
                    [
                        balances["year"] if not balances.empty else pd.Series(dtype="float"),
                        investments["year"] if not investments.empty else pd.Series(dtype="float"),
                        declarations["year"] if not declarations.empty else pd.Series(dtype="float"),
                    ]
                ).dropna().astype(float).astype(int).tolist()
            }
        )
        years = self._recent_years_window(years)

        metadata = pd.DataFrame(
            {
                "field": ["account_names", "export_scope"],
                "value": [" | ".join(account_names), "10_years_recent"],
            }
        )

        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            metadata.to_excel(writer, sheet_name="metadata", index=False)
            for year in years:
                rows = []
                for month_index in range(1, 13):
                    row = {
                        "ماه": month_index,
                        "سرمایه‌گذاری": 0.0,
                        "خوداظهاری هزینه": 0.0,
                        "عنوان درآمد 1": f"درآمد 1",
                        "مقدار درآمد 1": 0.0,
                        "عنوان درآمد 2": f"درآمد 2",
                        "مقدار درآمد 2": 0.0,
                        "عنوان درآمد 3": f"درآمد 3",
                        "مقدار درآمد 3": 0.0,
                        "عنوان درآمد 4": f"درآمد 4",
                        "مقدار درآمد 4": 0.0,
                    }
                    for account_name in account_names:
                        row[account_name] = 0.0

                    year_balances = balances[
                        (balances["year"].astype(float).astype(int) == year)
                        & (balances["month_index"].astype(float).astype(int) == month_index)
                    ] if not balances.empty else pd.DataFrame()
                    for _, balance_row in year_balances.iterrows():
                        account_name = account_lookup.get(str(balance_row["account_id"]), "")
                        if account_name:
                            row[account_name] = balance_row["amount_irt"]

                    year_investments = investments[
                        (investments["year"].astype(float).astype(int) == year)
                        & (investments["month_index"].astype(float).astype(int) == month_index)
                    ] if not investments.empty else pd.DataFrame()
                    if not year_investments.empty:
                        row["سرمایه‌گذاری"] = year_investments.iloc[0]["investment_irt"]

                    year_declarations = declarations[
                        (declarations["year"].astype(float).astype(int) == year)
                        & (declarations["month_index"].astype(float).astype(int) == month_index)
                    ] if not declarations.empty else pd.DataFrame()
                    if not year_declarations.empty:
                        declaration = year_declarations.iloc[0]
                        row["خوداظهاری هزینه"] = declaration["declared_expense_irt"]
                        for idx in range(1, 5):
                            row[f"عنوان درآمد {idx}"] = declaration[f"income_label_{idx}"]
                            row[f"مقدار درآمد {idx}"] = declaration[f"income_value_{idx}"]

                    rows.append(row)

                pd.DataFrame(rows).to_excel(writer, sheet_name=f"year_{year}", index=False)

    def _import_income_expense_section(self, file_path: Path, year: int | None = None) -> None:
        workbook = pd.ExcelFile(file_path, engine="openpyxl")
        metadata = self._read_external_sheet(file_path, "metadata", ["field", "value"])
        account_names = []
        if not metadata.empty:
            account_names_text = str(
                metadata.loc[metadata["field"].astype(str) == "account_names", "value"].iloc[0]
            ) if (metadata["field"].astype(str) == "account_names").any() else ""
            account_names = [name.strip() for name in account_names_text.split("|") if name.strip()]

        accounts_payload = pd.DataFrame(
            [
                {
                    "account_id": uuid4().hex[:8],
                    "account_name": account_name,
                    "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                }
                for account_name in account_names
            ],
            columns=BANK_ACCOUNT_COLUMNS,
        )
        account_lookup = {
            str(row["account_name"]): str(row["account_id"])
            for _, row in accounts_payload.iterrows()
        }

        balances_rows = []
        investment_rows = []
        declaration_rows = []
        source_years = []
        for sheet_name in workbook.sheet_names:
            if sheet_name.startswith("year_"):
                try:
                    source_years.append(int(sheet_name.split("_", 1)[1]))
                except ValueError:
                    continue
        allowed_years = set(self._recent_years_window(source_years))
        for sheet_name in workbook.sheet_names:
            if not sheet_name.startswith("year_"):
                continue
            source_year = int(sheet_name.split("_", 1)[1])
            if allowed_years and source_year not in allowed_years:
                continue
            import_year = source_year
            frame = pd.read_excel(file_path, sheet_name=sheet_name, engine="openpyxl").fillna("")
            for _, row in frame.iterrows():
                month_index = int(float(row.get("ماه", 0) or 0))
                if not 1 <= month_index <= 12:
                    continue
                for account_name in account_names:
                    balances_rows.append(
                        {
                            "year": import_year,
                            "month_index": month_index,
                            "account_id": account_lookup[account_name],
                            "amount_irt": row.get(account_name, 0),
                        }
                    )
                investment_rows.append(
                    {
                        "year": import_year,
                        "month_index": month_index,
                        "investment_irt": row.get("سرمایه‌گذاری", 0),
                    }
                )
                declaration_rows.append(
                    {
                        "year": import_year,
                        "month_index": month_index,
                        "income_label_1": row.get("عنوان درآمد 1", "درآمد 1"),
                        "income_value_1": row.get("مقدار درآمد 1", 0),
                        "income_label_2": row.get("عنوان درآمد 2", "درآمد 2"),
                        "income_value_2": row.get("مقدار درآمد 2", 0),
                        "income_label_3": row.get("عنوان درآمد 3", "درآمد 3"),
                        "income_value_3": row.get("مقدار درآمد 3", 0),
                        "income_label_4": row.get("عنوان درآمد 4", "درآمد 4"),
                        "income_value_4": row.get("مقدار درآمد 4", 0),
                        "declared_expense_irt": row.get("خوداظهاری هزینه", 0),
                    }
                )

        self._write_sheet("bank_accounts", pd.DataFrame(accounts_payload, columns=BANK_ACCOUNT_COLUMNS))
        self._write_sheet("monthly_balances", pd.DataFrame(balances_rows, columns=MONTHLY_BALANCE_COLUMNS))
        self._write_sheet("monthly_investments", pd.DataFrame(investment_rows, columns=MONTHLY_INVESTMENT_COLUMNS))
        self._write_sheet("monthly_self_declaration", pd.DataFrame(declaration_rows, columns=MONTHLY_SELF_DECLARATION_COLUMNS))

    def _export_expense_funds_section(self, file_path: Path, year: int | None = None) -> None:
        funds = self.load_expense_funds()
        monthly = self.load_monthly_expense_funds()
        fund_lookup = {
            str(row["fund_id"]): str(row["fund_name"])
            for _, row in funds.iterrows()
        }
        export_rows = []
        for _, row in monthly.iterrows():
            export_rows.append(
                {
                    "سال": row["year"],
                    "ماه": row["month_index"],
                    "نام صندوق": fund_lookup.get(str(row["fund_id"]), ""),
                    "درصد تخصیص": row["allocation_percent"],
                    "هزینه مصرف‌شده": row["spent_amount_irt"],
                }
            )
        funds_only = pd.DataFrame({"نام صندوق": list(fund_lookup.values())})
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            funds_only.to_excel(writer, sheet_name="fund_names", index=False)
            pd.DataFrame(export_rows).to_excel(writer, sheet_name="expense_funds_data", index=False)

    def _import_expense_funds_section(self, file_path: Path, year: int | None = None) -> None:
        fund_names = self._read_external_sheet(file_path, "fund_names", ["نام صندوق"])
        raw_rows = self._read_external_sheet(
            file_path,
            "expense_funds_data",
            ["سال", "ماه", "نام صندوق", "درصد تخصیص", "هزینه مصرف‌شده"],
        )
        funds_payload = []
        fund_id_lookup: Dict[str, str] = {}
        for _, row in fund_names.iterrows():
            fund_name = str(row["نام صندوق"]).strip()
            if not fund_name:
                continue
            fund_id = uuid4().hex[:8]
            fund_id_lookup[fund_name] = fund_id
            funds_payload.append(
                {
                    "fund_id": fund_id,
                    "fund_name": fund_name,
                    "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                }
            )
        monthly_payload = []
        for _, row in raw_rows.iterrows():
            fund_name = str(row["نام صندوق"]).strip()
            if not fund_name:
                continue
            if fund_name not in fund_id_lookup:
                fund_id = uuid4().hex[:8]
                fund_id_lookup[fund_name] = fund_id
                funds_payload.append(
                    {
                        "fund_id": fund_id,
                        "fund_name": fund_name,
                        "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                    }
                )
            monthly_payload.append(
                {
                    "year": row["سال"],
                    "month_index": row["ماه"],
                    "fund_id": fund_id_lookup[fund_name],
                    "allocation_percent": row["درصد تخصیص"],
                    "spent_amount_irt": row["هزینه مصرف‌شده"],
                }
            )
        self._write_sheet("expense_funds", pd.DataFrame(funds_payload, columns=EXPENSE_FUND_COLUMNS))
        self._write_sheet("monthly_expense_funds", pd.DataFrame(monthly_payload, columns=MONTHLY_EXPENSE_FUND_COLUMNS))

    def _export_investment_basket_section(self, file_path: Path, year: int | None = None) -> None:
        baskets = self.load_investment_baskets()
        values = self.load_investment_basket_values()
        settings = self._read_sheet("investment_basket_settings", INVESTMENT_BASKET_SETTING_COLUMNS)
        merged = baskets.merge(values, on="bucket_id", how="left") if not baskets.empty else pd.DataFrame()
        export_frame = pd.DataFrame(
            {
                "نام باکس": merged["bucket_name"] if not merged.empty else pd.Series(dtype="object"),
                "پیش‌فرض": merged["is_default"] if not merged.empty else pd.Series(dtype="object"),
                "ترتیب": merged["sort_order"] if not merged.empty else pd.Series(dtype="object"),
                "ارزش دارایی": merged["asset_value_irt"] if not merged.empty else pd.Series(dtype="object"),
                "درصد هدف": merged["target_percent"] if not merged.empty else pd.Series(dtype="object"),
                "دستی": merged["is_manual"] if not merged.empty else pd.Series(dtype="object"),
            }
        )
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            export_frame.to_excel(writer, sheet_name="investment_basket", index=False)
            settings.to_excel(writer, sheet_name="basket_settings", index=False)

    def _import_investment_basket_section(self, file_path: Path, year: int | None = None) -> None:
        basket_frame = self._read_external_sheet(
            file_path,
            "investment_basket",
            ["نام باکس", "پیش‌فرض", "ترتیب", "ارزش دارایی", "درصد هدف", "دستی"],
        )
        settings = self._read_external_sheet(
            file_path,
            "basket_settings",
            INVESTMENT_BASKET_SETTING_COLUMNS,
        )
        baskets_payload = []
        values_payload = []
        for _, row in basket_frame.iterrows():
            bucket_name = str(row["نام باکس"]).strip()
            if not bucket_name:
                continue
            bucket_id = uuid4().hex[:8]
            baskets_payload.append(
                {
                    "bucket_id": bucket_id,
                    "bucket_name": bucket_name,
                    "is_default": row["پیش‌فرض"],
                    "sort_order": row["ترتیب"],
                    "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                }
            )
            values_payload.append(
                {
                    "bucket_id": bucket_id,
                    "asset_value_irt": row["ارزش دارایی"],
                    "target_percent": row["درصد هدف"],
                    "is_manual": row["دستی"],
                    "updated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                }
            )
        self._write_sheet("investment_baskets", pd.DataFrame(baskets_payload, columns=INVESTMENT_BASKET_COLUMNS))
        self._write_sheet("investment_basket_values", pd.DataFrame(values_payload, columns=INVESTMENT_BASKET_VALUE_COLUMNS))
        self._write_sheet("investment_basket_settings", settings[INVESTMENT_BASKET_SETTING_COLUMNS])

    def _export_settings_section(self, file_path: Path, year: int | None = None) -> None:
        settings = self._read_sheet("settings", ["key", "value"])
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            settings.to_excel(writer, sheet_name="settings", index=False)

    def _import_settings_section(self, file_path: Path, year: int | None = None) -> None:
        settings = self._read_external_sheet(file_path, "settings", ["key", "value"])
        self._write_sheet("settings", settings[["key", "value"]])
