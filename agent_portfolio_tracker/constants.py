APP_NAME = "Agent Portfolio Tracker"
DATABASE_FILENAME = "agent_portfolio_tracker.xlsx"
CMC_QUOTES_URL = "https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest"
CMC_KEY_INFO_URL = "https://pro-api.coinmarketcap.com/v1/key/info"

TOP_50_COINS = [
    ("BTC", "Bitcoin"),
    ("ETH", "Ethereum"),
    ("USDT", "Tether"),
    ("XRP", "XRP"),
    ("BNB", "BNB"),
    ("SOL", "Solana"),
    ("USDC", "USD Coin"),
    ("DOGE", "Dogecoin"),
    ("ADA", "Cardano"),
    ("TRX", "TRON"),
    ("STETH", "Lido Staked Ether"),
    ("WBTC", "Wrapped Bitcoin"),
    ("SUI", "Sui"),
    ("LINK", "Chainlink"),
    ("AVAX", "Avalanche"),
    ("XLM", "Stellar"),
    ("TON", "Toncoin"),
    ("SHIB", "Shiba Inu"),
    ("HBAR", "Hedera"),
    ("BCH", "Bitcoin Cash"),
    ("DOT", "Polkadot"),
    ("LEO", "UNUS SED LEO"),
    ("LTC", "Litecoin"),
    ("HYPE", "Hyperliquid"),
    ("PI", "Pi"),
    ("WEETH", "Wrapped eETH"),
    ("BGB", "Bitget Token"),
    ("USDE", "Ethena USDe"),
    ("WBT", "WhiteBIT Coin"),
    ("XMR", "Monero"),
    ("PEPE", "Pepe"),
    ("AAVE", "Aave"),
    ("UNI", "Uniswap"),
    ("APT", "Aptos"),
    ("NEAR", "NEAR Protocol"),
    ("DAI", "Dai"),
    ("ONDO", "Ondo"),
    ("OKB", "OKB"),
    ("MNT", "Mantle"),
    ("ICP", "Internet Computer"),
    ("ETC", "Ethereum Classic"),
    ("KAS", "Kaspa"),
    ("CRO", "Cronos"),
    ("POL", "POL"),
    ("TAO", "Bittensor"),
    ("RENDER", "Render"),
    ("VET", "VeChain"),
    ("FIL", "Filecoin"),
    ("ARB", "Arbitrum"),
    ("ATOM", "Cosmos"),
]

DEFAULT_SETTINGS = {
    "coinmarketcap_api_key": "07af61ff-8f34-47ea-8f5e-94f161861357",
    "default_usdt_irt": "85000",
}

PERSIAN_MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]

TRADE_COLUMNS = [
    "trade_id",
    "coin_symbol",
    "coin_name",
    "quantity",
    "buy_price_usd",
    "buy_usdt_irt",
    "trade_date",
    "created_at",
]

CASHFLOW_COLUMNS = [
    "entry_id",
    "entry_type",
    "amount_irt",
    "entry_date",
    "description",
    "created_at",
]

BANK_ACCOUNT_COLUMNS = [
    "account_id",
    "account_name",
    "created_at",
]

MONTHLY_BALANCE_COLUMNS = [
    "year",
    "month_index",
    "account_id",
    "amount_irt",
]

MONTHLY_INVESTMENT_COLUMNS = [
    "year",
    "month_index",
    "investment_irt",
]

MONTHLY_SELF_DECLARATION_COLUMNS = [
    "year",
    "month_index",
    "income_label_1",
    "income_value_1",
    "income_label_2",
    "income_value_2",
    "income_label_3",
    "income_value_3",
    "income_label_4",
    "income_value_4",
    "declared_expense_irt",
]

EXPENSE_FUND_COLUMNS = [
    "fund_id",
    "fund_name",
    "created_at",
]

MONTHLY_EXPENSE_FUND_COLUMNS = [
    "year",
    "month_index",
    "fund_id",
    "allocation_percent",
    "spent_amount_irt",
]

INVESTMENT_BASKET_COLUMNS = [
    "bucket_id",
    "bucket_name",
    "is_default",
    "sort_order",
    "created_at",
]

INVESTMENT_BASKET_VALUE_COLUMNS = [
    "bucket_id",
    "asset_value_irt",
    "target_percent",
    "is_manual",
    "updated_at",
]

INVESTMENT_BASKET_SETTING_COLUMNS = [
    "key",
    "value",
]

DEFAULT_INVESTMENT_BUCKETS = [
    "رمز ارز",
    "ریال",
    "دلار",
    "طلا",
    "بورس",
    "صندوق‌های سرمایه‌گذاری",
    "پرریسک",
]
