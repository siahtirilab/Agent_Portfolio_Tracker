from __future__ import annotations

import math
import os
import re
import sys
from pathlib import Path

import pandas as pd
from PySide6.QtCore import QCalendar, QDate, QLocale, QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QInputDialog,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from agent_portfolio_tracker.coinmarketcap import CoinMarketCapClient
from agent_portfolio_tracker.constants import APP_NAME, PERSIAN_MONTHS, TOP_50_COINS
from agent_portfolio_tracker.storage import ExcelStorage
from agent_portfolio_tracker.theme import STYLESHEET

PERSIAN_DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def resource_path(relative_path: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(str(getattr(sys, "_MEIPASS"))) / relative_path
    return Path(__file__).resolve().parent.parent / relative_path


def format_irt(value: float) -> str:
    return f"{value:,.0f} تومان"


def format_usd(value: float) -> str:
    return f"${value:,.2f}"


def safe_float(value: object, default: float = 0.0) -> float:
    try:
        return float(str(value).translate(PERSIAN_DIGIT_MAP).replace(",", "").strip())
    except (TypeError, ValueError):
        return default


def format_number_text(value: object) -> str:
    text = str(value).translate(PERSIAN_DIGIT_MAP).replace(",", "").strip()
    if not text:
        return ""

    sign = ""
    if text.startswith("-"):
        sign = "-"
        text = text[1:]

    has_decimal = "." in text
    integer_part, decimal_part = (text.split(".", 1) + [""])[:2] if has_decimal else (text, "")
    integer_digits = re.sub(r"\D", "", integer_part)
    decimal_digits = re.sub(r"\D", "", decimal_part)

    if not integer_digits and not decimal_digits:
        return ""

    formatted_integer = f"{int(integer_digits):,}" if integer_digits else "0"
    if has_decimal:
        return f"{sign}{formatted_integer}.{decimal_digits}"
    return f"{sign}{formatted_integer}"


def format_integer_number_text(value: object) -> str:
    text = str(value).translate(PERSIAN_DIGIT_MAP).replace(",", "").strip()
    if not text:
        return ""

    sign = ""
    if text.startswith("-"):
        sign = "-"
        text = text[1:]

    integer_part = text.split(".", 1)[0]
    integer_digits = re.sub(r"\D", "", integer_part)
    if not integer_digits:
        return ""
    return f"{sign}{int(integer_digits):,}"


def today_jalali_qdate() -> QDate:
    return QDate.currentDate()


def current_jalali_year() -> int:
    text = format_jalali_date(QDate.currentDate()).translate(PERSIAN_DIGIT_MAP)
    parts = re.split(r"\D+", text)
    for part in parts:
        if part:
            return int(part)
    return QDate.currentDate().year()


def current_jalali_month() -> int:
    text = format_jalali_date(QDate.currentDate()).translate(PERSIAN_DIGIT_MAP)
    parts = [part for part in re.split(r"\D+", text) if part]
    if len(parts) >= 2:
        return max(1, min(12, int(parts[1])))
    return QDate.currentDate().month()


def format_jalali_date(date_value: object) -> str:
    if isinstance(date_value, QDate):
        qdate = date_value
    else:
        qdate = QDate.fromString(str(date_value), "yyyy-MM-dd")
    if not qdate.isValid():
        return str(date_value)
    locale = QLocale(QLocale.Persian, QLocale.Iran)
    return locale.toString(
        qdate,
        QLocale.FormatType.ShortFormat,
        QCalendar(QCalendar.System.Jalali),
    )


def apply_shadow(widget: QWidget) -> None:
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(30)
    shadow.setOffset(0, 12)
    shadow.setColor(QColor(0, 0, 0, 110))
    widget.setGraphicsEffect(shadow)


class LineChartWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.points: list[float] = [10.0, 12.0,
                                    11.0, 14.0, 13.0, 16.0, 15.0, 18.0]
        self.x_labels: list[str] = []
        self.tooltip_labels: list[str] = []
        self.point_positions: list[tuple[float, float]] = []
        self.setMinimumHeight(220)
        self.setMouseTracking(True)

    def set_points(
        self,
        points: list[float],
        x_labels: list[str] | None = None,
        tooltip_labels: list[str] | None = None,
    ) -> None:
        self.points = points or [0.0, 0.0]
        self.x_labels = x_labels or []
        self.tooltip_labels = tooltip_labels or []
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(52, 16, -16, -36)
        self.point_positions = []

        grid_pen = QPen(QColor(255, 255, 255, 24), 1)
        painter.setPen(grid_pen)
        for index in range(5):
            y = rect.top() + (rect.height() * index / 4)
            painter.drawLine(rect.left(), int(y), rect.right(), int(y))

        if len(self.points) < 2:
            return

        max_value = max(self.points)
        min_value = min(self.points)
        span = max(max_value - min_value, 1.0)
        label_font = QFont(self.font())
        label_font.setPointSize(8)
        painter.setFont(label_font)
        painter.setPen(QColor("#99a3b4"))
        for index in range(5):
            y = rect.top() + (rect.height() * index / 4)
            value = max_value - (span * index / 4)
            painter.drawText(8, int(y) + 4, format_number_text(f"{value:.0f}"))

        points = []
        for index, value in enumerate(self.points):
            x = rect.left() + (rect.width() * index / (len(self.points) - 1))
            y_ratio = (value - min_value) / span
            y = rect.bottom() - (rect.height() * y_ratio)
            points.append((x, y))
            self.point_positions.append((x, y))

        if self.x_labels:
            painter.setPen(QColor("#8f98ac"))
            for index, label in enumerate(self.x_labels[: len(points)]):
                x = points[index][0]
                painter.drawText(int(x) - 18, rect.bottom() + 18, 42, 14, Qt.AlignCenter, label)

        path = QPainterPath()
        path.moveTo(points[0][0], points[0][1])
        for x, y in points[1:]:
            path.lineTo(x, y)

        glow_pen = QPen(QColor(34, 197, 94, 70), 8)
        painter.setPen(glow_pen)
        painter.drawPath(path)

        line_pen = QPen(QColor("#22c55e"), 3)
        painter.setPen(line_pen)
        painter.drawPath(path)

    def mouseMoveEvent(self, event) -> None:  # noqa: ANN001
        if not self.point_positions or not self.tooltip_labels:
            QToolTip.hideText()
            super().mouseMoveEvent(event)
            return

        cursor_pos = event.position()
        nearest_index = min(
            range(len(self.point_positions)),
            key=lambda idx: abs(self.point_positions[idx][0] - cursor_pos.x()),
        )
        point_x, point_y = self.point_positions[nearest_index]
        if abs(point_x - cursor_pos.x()) <= 24 and abs(point_y - cursor_pos.y()) <= 40:
            tooltip = self.tooltip_labels[nearest_index] if nearest_index < len(self.tooltip_labels) else ""
            if tooltip:
                QToolTip.showText(self.mapToGlobal(QPoint(int(point_x), int(point_y))), tooltip, self)
        else:
            QToolTip.hideText()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: ANN001
        QToolTip.hideText()
        super().leaveEvent(event)


class AllocationRow(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent; border: none;")
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 8, 0, 8)
        layout.setHorizontalSpacing(12)

        self.asset_label = QLabel("بدون داده")
        self.asset_label.setObjectName("BodyText")
        self.value_label = QLabel("$0")
        self.value_label.setObjectName("BodyText")
        self.percent_label = QLabel("0.0%")
        self.percent_label.setObjectName("BodyText")

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)

        layout.addWidget(self.asset_label, 0, 0)
        layout.addWidget(self.value_label, 0, 1, alignment=Qt.AlignCenter)
        layout.addWidget(self.progress, 0, 2)
        layout.addWidget(self.percent_label, 0, 3,
                         alignment=Qt.AlignLeft | Qt.AlignVCenter)
        layout.setColumnStretch(2, 1)

    def update_row(self, asset: str, value: str, percent: float) -> None:
        self.asset_label.setText(asset)
        self.value_label.setText(value)
        self.progress.setValue(max(0, min(100, int(percent))))
        self.percent_label.setText(f"{percent:.1f}%")


class PieChartWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.labels: list[str] = []
        self.values: list[float] = []
        self.colors: list[QColor] = []
        self.slices: list[tuple[float, float, str]] = []
        self.setMinimumHeight(260)
        self.setMouseTracking(True)

    def set_data(
        self,
        labels: list[str],
        values: list[float],
        colors: list[str] | None = None,
    ) -> None:
        clean_pairs = [
            (str(label), max(0.0, float(value)))
            for label, value in zip(labels, values)
            if float(value) > 0
        ]
        self.labels = [item[0] for item in clean_pairs]
        self.values = [item[1] for item in clean_pairs]
        default_palette = [
            "#E87F24",
            "#FFC81E",
            "#73A5CA",
            "#22c55e",
            "#ef4444",
            "#d97706",
            "#38bdf8",
            "#a3e635",
        ]
        palette = colors or default_palette
        self.colors = [QColor(palette[index % len(palette)]) for index in range(len(self.values))]
        self.update()

    def paintEvent(self, event) -> None:  # noqa: ANN001
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self.slices = []

        content_rect = self.rect().adjusted(18, 16, -18, -16)
        chart_rect = content_rect.adjusted(0, 0, -220, 0) if content_rect.width() > 420 else content_rect
        legend_rect = content_rect.adjusted(chart_rect.width() + 16, 10, 0, -10) if content_rect.width() > 420 else content_rect.adjusted(0, chart_rect.height() - 72, 0, 0)

        size = min(chart_rect.width(), chart_rect.height())
        pie_rect = chart_rect.adjusted(
            (chart_rect.width() - size) // 2,
            (chart_rect.height() - size) // 2,
            -(chart_rect.width() - size) // 2,
            -(chart_rect.height() - size) // 2,
        )
        pie_rect = pie_rect.adjusted(12, 12, -12, -12)

        if not self.values or sum(self.values) <= 0:
            painter.setPen(QColor("#8f98ac"))
            painter.drawText(content_rect, Qt.AlignCenter, "داده‌ای برای نمایش نمودار دایره‌ای وجود ندارد")
            return

        total = sum(self.values)
        start_angle = 90 * 16
        for index, value in enumerate(self.values):
            span_angle = int(round((value / total) * 360 * 16))
            color = self.colors[index]
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawPie(pie_rect, start_angle, -span_angle)
            self.slices.append((start_angle / 16.0, span_angle / 16.0, self.labels[index]))
            start_angle -= span_angle

        inner_rect = pie_rect.adjusted(52, 52, -52, -52)
        painter.setBrush(QColor("#0d1524"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(inner_rect)

        painter.setPen(QColor("#f4f7fb"))
        center_font = QFont(self.font())
        center_font.setPointSize(11)
        center_font.setBold(True)
        painter.setFont(center_font)
        painter.drawText(inner_rect, Qt.AlignCenter, "تقسیم دارایی")

        legend_font = QFont(self.font())
        legend_font.setPointSize(9)
        painter.setFont(legend_font)
        for index, (label, value) in enumerate(zip(self.labels[:8], self.values[:8])):
            y = legend_rect.top() + index * 24
            color = self.colors[index]
            painter.setBrush(color)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(legend_rect.right() - 18, y + 4, 10, 10, 3, 3)
            painter.setPen(QColor("#d8deea"))
            percent = (value / total * 100.0) if total else 0.0
            painter.drawText(
                legend_rect.left(),
                y,
                legend_rect.width() - 28,
                18,
                Qt.AlignRight | Qt.AlignVCenter,
                f"{label} - {percent:.1f}%",
            )

    def mouseMoveEvent(self, event) -> None:  # noqa: ANN001
        if not self.values or not self.slices:
            QToolTip.hideText()
            super().mouseMoveEvent(event)
            return
        center = self.rect().center()
        dx = event.position().x() - center.x()
        dy = center.y() - event.position().y()
        if dx == 0 and dy == 0:
            QToolTip.hideText()
            super().mouseMoveEvent(event)
            return
        angle = math.degrees(math.atan2(dy, dx))
        normalized = (angle + 360) % 360
        total = sum(self.values) or 1.0
        cursor_angle = (90 - normalized) % 360
        traversed = 0.0
        for index, value in enumerate(self.values):
            sweep = (value / total) * 360.0
            if traversed <= cursor_angle <= traversed + sweep:
                tooltip = f"{self.labels[index]}\n{format_irt(value)}\n{(value / total * 100.0):.2f}%"
                QToolTip.showText(event.globalPosition().toPoint(), tooltip, self)
                break
            traversed += sweep
        else:
            QToolTip.hideText()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: ANN001
        QToolTip.hideText()
        super().leaveEvent(event)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1480, 940)
        self.setLayoutDirection(Qt.RightToLeft)

        self.storage = ExcelStorage(Path.cwd())
        self.settings = self.storage.load_settings()
        self.latest_prices: dict[str, float] = {}
        self.api_usage_info: dict[str, object] = {}
        self.selected_trade_id: str | None = None
        self.selected_trade_ids: set[str] = set()
        self.current_trades = pd.DataFrame()
        self.trade_checkboxes: list[QFrame] = []
        self.trade_sort_column: int | None = None
        self.trade_sort_ascending = True
        self.income_year = current_jalali_year()
        self.dashboard_income_year = current_jalali_year()
        self.annual_sort_column: int | None = None
        self.annual_sort_ascending = True
        self.income_month_widgets: dict[int, dict[str, object]] = {}
        self.bank_accounts = pd.DataFrame()
        self.expense_funds = pd.DataFrame()
        self.investment_baskets = pd.DataFrame()
        self.investment_basket_settings = self.storage.load_investment_basket_settings()
        self.jalali_calendar = QCalendar(QCalendar.System.Jalali)

        shell = QFrame()
        shell.setObjectName("Shell")
        apply_shadow(shell)

        root = QHBoxLayout(shell)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = self._build_sidebar()
        self.content = self._build_content()
        root.addWidget(self.sidebar, 0)
        root.addWidget(self.content, 1)

        self.setCentralWidget(shell)
        self._setup_numeric_inputs()
        self.refresh_all_views()
        QTimer.singleShot(150, self._load_startup_prices)

    def _load_startup_prices(self) -> None:
        self.refresh_prices(show_message=False, include_usage_info=False)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(214)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(26, 26, 26, 26)
        layout.setSpacing(18)

        brand_row = QHBoxLayout()
        brand_icon = QLabel("⬢")
        brand_icon.setStyleSheet("color:#ffb020; font-size:30px;")
        brand_text = QLabel("AGENT TRACKER")
        brand_text.setObjectName("LogoText")
        brand_row.addWidget(brand_icon)
        brand_row.addWidget(brand_text)
        brand_row.addStretch(1)
        layout.addLayout(brand_row)
        layout.addSpacing(8)

        self.nav_buttons: list[QFrame] = []
        nav_items = [
            ("◫", "داشبورد"),
            ("◔", "معاملات"),
            ("↕", "درآمد/هزینه"),
            ("◉", "صندوق هزینه‌ها"),
            ("◌", "سبدسرمایه"),
            ("⇅", "ایمپورت/اکسپورت"),
            ("ℹ", "درباره ما"),
            ("⚙", "تنظیمات"),
        ]
        for index, (icon, label_text) in enumerate(nav_items):
            card = QFrame()
            card.setObjectName("MenuActive" if index == 0 else "MenuIdle")
            card.setCursor(Qt.PointingHandCursor)
            row = QHBoxLayout(card)
            row.setContentsMargins(18, 14, 18, 14)
            row.setSpacing(12)

            icon_label = QLabel(icon)
            icon_label.setStyleSheet(
                f"color: {'#09101c' if index == 0 else '#cfd6e4'}; font-size: 18px;")
            text_label = QLabel(label_text)
            text_label.setObjectName(
                "MenuTextLight" if index == 0 else "MenuText")
            row.addWidget(icon_label)
            row.addWidget(text_label)
            row.addStretch(1)

            card._icon_label = icon_label  # type: ignore[attr-defined]
            card._text_label = text_label  # type: ignore[attr-defined]
            card.mousePressEvent = lambda event, idx=index: self._switch_page(
                idx)  # type: ignore[method-assign]
            layout.addWidget(card)
            self.nav_buttons.append(card)

        layout.addStretch(1)
        footer = QLabel(
            "ساخته شده با ♥️ توسط محمد سیاه‌تیری - "
            "<a style='color:#99a3b4; text-decoration:none;' href='https://siahtiri.ir'>"
            "siahtiri.ir</a>"
        )
        footer.setObjectName("TitleMuted")
        footer.setWordWrap(True)
        footer.setOpenExternalLinks(True)
        footer.setTextFormat(Qt.RichText)
        footer.setTextInteractionFlags(Qt.TextBrowserInteraction)
        layout.addWidget(footer)
        return sidebar

    def _build_content(self) -> QWidget:
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_topbar())

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_dashboard_page())
        self.pages.addWidget(self._build_trades_page())
        self.pages.addWidget(self._build_income_expense_page())
        self.pages.addWidget(self._build_expense_funds_page())
        self.pages.addWidget(self._build_investment_basket_page())
        self.pages.addWidget(self._build_import_export_page())
        self.pages.addWidget(self._build_about_page())
        self.pages.addWidget(self._build_settings_page())
        layout.addWidget(self.pages, 1)
        return wrapper

    def _build_topbar(self) -> QFrame:
        topbar = QFrame()
        topbar.setObjectName("Topbar")
        topbar.setFixedHeight(88)

        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(16)

        self.top_title = QLabel("داشبورد")
        self.top_title.setObjectName("TopTitle")

        usdt_label = QLabel("قیمت تتر به تومان")
        usdt_label.setObjectName("TitleMuted")
        self.top_usdt_input = QLineEdit()
        self.top_usdt_input.setText(
            format_number_text(self.settings.get("default_usdt_irt", "85000")))
        self.top_usdt_input.setPlaceholderText("قیمت تتر به تومان")
        self.top_usdt_input.setFixedWidth(110)
        self.save_usdt_btn = QPushButton("ثبت/به‌روزرسانی")
        self.save_usdt_btn.setObjectName("PrimaryButton")
        self.save_usdt_btn.clicked.connect(self.save_live_usdt_rate)

        layout.addWidget(self.top_title)
        layout.addStretch(1)
        layout.addWidget(usdt_label)
        layout.addWidget(self.top_usdt_input)
        layout.addWidget(self.save_usdt_btn)
        return topbar

    def _page_wrapper(self) -> tuple[QWidget, QVBoxLayout]:
        wrapper = QWidget()
        outer = QVBoxLayout(wrapper)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(18)
        scroll.setWidget(inner)

        outer.addWidget(scroll)
        return wrapper, layout

    def _panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("Panel")
        apply_shadow(panel)
        return panel


    def _build_dashboard_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        basket_panel = self._panel()
        basket_layout = QHBoxLayout(basket_panel)
        basket_layout.setContentsMargins(22, 18, 22, 18)
        basket_layout.setSpacing(18)

        basket_info_col = QVBoxLayout()
        basket_info_col.setSpacing(10)
        basket_title = QLabel("کل دارایی سبدسرمایه")
        basket_title.setObjectName("SectionTitle")
        self.dashboard_basket_total_label = QLabel("0 تومان")
        self.dashboard_basket_total_label.setObjectName("ValueMain")
        self.dashboard_basket_total_label.setStyleSheet(
            "color:#ffffff; font-size:34px; font-weight:900; background:transparent;"
        )
        self.dashboard_basket_meta_label = QLabel("جمع تمام باکس‌های تعریف‌شده در سبدسرمایه")
        self.dashboard_basket_meta_label.setObjectName("TitleMuted")
        self.dashboard_basket_unallocated_label = QLabel("میزان درصد تخصیص نیافته: 100.00%")
        self.dashboard_basket_unallocated_label.setObjectName("TitleMuted")
        basket_info_col.addWidget(basket_title)
        basket_info_col.addWidget(self.dashboard_basket_total_label)
        basket_info_col.addWidget(self.dashboard_basket_meta_label)
        basket_info_col.addWidget(self.dashboard_basket_unallocated_label)
        basket_info_col.addStretch(1)

        self.dashboard_basket_pie = PieChartWidget()
        self.dashboard_basket_pie.setMinimumHeight(280)

        basket_layout.addWidget(self.dashboard_basket_pie, 3)
        basket_layout.addLayout(basket_info_col, 2)
        layout.addWidget(basket_panel)

        top_grid = QGridLayout()
        top_grid.setHorizontalSpacing(18)
        top_grid.setVerticalSpacing(18)

        summary_panel = self._panel()
        summary_layout = QVBoxLayout(summary_panel)
        summary_layout.setContentsMargins(22, 18, 22, 18)
        summary_layout.setSpacing(12)
        summary_title = QLabel("سود و زیان پورتفولیو")
        summary_title.setObjectName("SectionTitle")
        value_row = QHBoxLayout()
        value_row.setSpacing(14)
        value_row.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.total_asset_meta_label = QLabel("کل دارایی رمزارزی")
        self.total_asset_meta_label.setObjectName("TitleMuted")
        self.total_asset_delta_label = QLabel("+0.00%")
        self.total_asset_delta_label.setObjectName("ValueGreen")
        self.total_value_label = QLabel("0 تومان")
        self.total_value_label.setObjectName("ValueMain")
        self.total_change_label = QLabel("سود/زیان: 0 تومان | +0.00%")
        self.total_change_label.setObjectName("ValueGreen")
        self.chart = LineChartWidget()
        summary_layout.addWidget(summary_title)
        value_row.addWidget(self.total_asset_meta_label, 0, Qt.AlignVCenter)
        value_row.addWidget(self.total_asset_delta_label, 0, Qt.AlignVCenter)
        value_row.addStretch(1)
        value_row.addWidget(self.total_value_label, 0, Qt.AlignVCenter)
        summary_layout.addLayout(value_row)
        summary_layout.addWidget(self.total_change_label)
        summary_layout.addWidget(self.chart)

        allocation_panel = self._panel()
        allocation_layout = QVBoxLayout(allocation_panel)
        allocation_layout.setContentsMargins(22, 18, 22, 18)
        allocation_layout.setSpacing(1)
        allocation_title = QLabel("خلاصه دارایی‌ها")
        allocation_title.setObjectName("SectionTitle")
        allocation_layout.addWidget(allocation_title)

        headers = QHBoxLayout()
        for text, stretch, align in [
            ("دارایی", 2, Qt.AlignRight),
            ("ارزش", 1, Qt.AlignCenter),
            ("نسبت", 2, Qt.AlignLeft),
        ]:
            label = QLabel(text)
            label.setObjectName("TitleMuted")
            headers.addWidget(label, stretch, align)
        allocation_layout.addLayout(headers)

        self.allocation_rows: list[AllocationRow] = []
        for _ in range(5):
            row = AllocationRow()
            self.allocation_rows.append(row)
            allocation_layout.addWidget(row)
        allocation_layout.addStretch(1)

        top_grid.addWidget(summary_panel, 0, 0, 1, 2)
        top_grid.addWidget(allocation_panel, 0, 2, 1, 1)

        top_grid.setColumnStretch(0, 2)
        top_grid.setColumnStretch(1, 2)
        top_grid.setColumnStretch(2, 3)

        layout.addLayout(top_grid)

        annual_panel = self._panel()
        annual_layout = QVBoxLayout(annual_panel)
        annual_layout.setContentsMargins(22, 18, 22, 18)
        annual_layout.setSpacing(12)

        annual_header = QHBoxLayout()
        annual_header.setSpacing(12)
        annual_title = QLabel("جمع‌بندی سالانه درآمد/هزینه")
        annual_title.setObjectName("SectionTitle")
        annual_year_label = QLabel("سال")
        annual_year_label.setObjectName("TitleMuted")
        self.dashboard_year_combo = QComboBox()
        current_year = current_jalali_year()
        for year in range(current_year - 3, current_year + 4):
            self.dashboard_year_combo.addItem(str(year), year)
        dashboard_year_index = max(0, self.dashboard_year_combo.findData(self.dashboard_income_year))
        self.dashboard_year_combo.setCurrentIndex(dashboard_year_index)
        self.dashboard_year_combo.currentIndexChanged.connect(self.handle_dashboard_year_changed)
        annual_header.addWidget(annual_title)
        annual_header.addStretch(1)
        annual_header.addWidget(annual_year_label)
        annual_header.addWidget(self.dashboard_year_combo)
        annual_layout.addLayout(annual_header)

        self.annual_income_chart = LineChartWidget()
        self.annual_income_chart.setMinimumHeight(180)
        annual_layout.addWidget(self.annual_income_chart)

        self.annual_table = QTableWidget()
        self.annual_table.setColumnCount(7)
        self.annual_table.setHorizontalHeaderLabels(
            ["ماه", "سود/هزینه نهایی", "هزینه ماهیانه", "درآمد ۱", "درآمد ۲", "درآمد ۳", "درآمد ۴"]
        )
        self.annual_table.verticalHeader().setVisible(False)
        self.annual_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.annual_table.setSelectionMode(QTableWidget.NoSelection)
        self.annual_table.setFocusPolicy(Qt.NoFocus)
        self.annual_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.annual_table.horizontalHeader().sectionClicked.connect(self.handle_annual_header_click)
        self.annual_table.setMinimumHeight(280)
        annual_layout.addWidget(self.annual_table)
        layout.addWidget(annual_panel)

        funds_panel = self._panel()
        funds_layout = QVBoxLayout(funds_panel)
        funds_layout.setContentsMargins(22, 18, 22, 18)
        funds_layout.setSpacing(12)

        funds_title = QLabel("جمع‌بندی صندوق هزینه‌ها")
        funds_title.setObjectName("SectionTitle")
        self.dashboard_funds_summary_label = QLabel("موجودی کل صندوق‌ها: 0 تومان")
        self.dashboard_funds_summary_label.setObjectName("TitleMuted")
        funds_layout.addWidget(funds_title)
        funds_layout.addWidget(self.dashboard_funds_summary_label)

        self.dashboard_funds_chart = LineChartWidget()
        self.dashboard_funds_chart.setMinimumHeight(180)
        funds_layout.addWidget(self.dashboard_funds_chart)

        self.dashboard_funds_table = QTableWidget()
        self.dashboard_funds_table.setColumnCount(5)
        self.dashboard_funds_table.setHorizontalHeaderLabels(
            ["صندوق", "درصد فعال", "جمع تخصیص", "موجودی جاری", "هزینه مصرف‌شده جدید"]
        )
        self.dashboard_funds_table.verticalHeader().setVisible(False)
        self.dashboard_funds_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.dashboard_funds_table.setSelectionMode(QTableWidget.NoSelection)
        self.dashboard_funds_table.setFocusPolicy(Qt.NoFocus)
        self.dashboard_funds_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.dashboard_funds_table.setMinimumHeight(220)
        funds_layout.addWidget(self.dashboard_funds_table)

        layout.addWidget(funds_panel)

        return page

    def _build_trades_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        form_panel = self._panel()
        form_panel.setMaximumHeight(310)
        form_layout = QVBoxLayout(form_panel)
        form_layout.setContentsMargins(22, 16, 22, 16)
        form_layout.setSpacing(8)
        title = QLabel("معاملات")
        title.setObjectName("SectionTitle")
        form_layout.addWidget(title)

        body = QHBoxLayout()
        body.setSpacing(14)
        body.setDirection(QBoxLayout.RightToLeft)

        form_col = QVBoxLayout()
        form_col.setSpacing(8)
        form_body = QHBoxLayout()
        form_body.setSpacing(14)
        form_body.setDirection(QBoxLayout.LeftToRight)
        right_form = QFormLayout()
        right_form.setSpacing(10)
        right_form.setLabelAlignment(Qt.AlignRight)
        left_form = QFormLayout()
        left_form.setSpacing(10)
        left_form.setLabelAlignment(Qt.AlignRight)

        self.coin_combo = QComboBox()
        for symbol, name in TOP_50_COINS:
            self.coin_combo.addItem(f"{name} ({symbol})", {
                                    "symbol": symbol, "name": name})
        self.coin_combo.currentIndexChanged.connect(self.handle_coin_changed)

        self.quantity_input = QLineEdit()
        self.buy_price_input = QLineEdit()
        self.usdt_irt_input = QLineEdit()
        self.trade_date_input = QDateEdit()
        self.trade_date_input.setCalendarPopup(True)
        self.trade_date_input.setCalendar(self.jalali_calendar)
        self.trade_date_input.setDisplayFormat("yyyy/MM/dd")
        self.trade_date_input.setDate(today_jalali_qdate())

        right_form.addRow("رمزارز", self.coin_combo)
        right_form.addRow("مقدار خرید", self.quantity_input)
        right_form.addRow("قیمت خرید دلاری", self.buy_price_input)

        left_form.addRow("قیمت تتر معامله (تومان)", self.usdt_irt_input)
        left_form.addRow("تاریخ معامله", self.trade_date_input)

        form_body.addLayout(right_form, 3)
        form_body.addLayout(left_form, 2)
        form_col.addLayout(form_body)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 8, 0, 0)
        buttons.setSpacing(10)
        buttons.setDirection(QBoxLayout.RightToLeft)
        save_btn = QPushButton("ثبت معامله")
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self.save_trade)
        self.update_trade_btn = QPushButton("ویرایش معامله")
        self.update_trade_btn.setObjectName("GhostButton")
        self.update_trade_btn.clicked.connect(self.update_trade)
        self.update_trade_btn.setEnabled(False)
        self.delete_trade_btn = QPushButton("حذف معامله")
        self.delete_trade_btn.setObjectName("GhostButton")
        self.delete_trade_btn.clicked.connect(self.delete_trade)
        self.delete_trade_btn.setEnabled(False)
        self.clear_trade_btn = QPushButton("پاک کردن فرم")
        self.clear_trade_btn.setObjectName("GhostButton")
        self.clear_trade_btn.clicked.connect(self.clear_trade_form)
        refresh_btn = QPushButton("بروزرسانی قیمت")
        refresh_btn.setObjectName("GhostButton")
        refresh_btn.clicked.connect(self.refresh_prices)
        buttons.addWidget(save_btn)
        buttons.addWidget(self.update_trade_btn)
        buttons.addWidget(self.delete_trade_btn)
        buttons.addWidget(self.clear_trade_btn)
        buttons.addWidget(refresh_btn)

        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(4)
        info_title = QLabel("قیمت لحظه‌ای")
        info_title.setObjectName("SectionTitle")
        info_title.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.live_price_label = QLabel("$0.00")
        self.live_price_label.setObjectName("ValueMain")
        self.live_price_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        info_hint = QLabel("منطبق با API شما ")
        info_hint.setObjectName("TitleMuted")
        info_hint.setWordWrap(True)
        info_hint.setAlignment(Qt.AlignRight | Qt.AlignTop)
        info_col.addWidget(info_title, 0, Qt.AlignRight)
        info_col.addWidget(self.live_price_label, 0, Qt.AlignRight)
        info_col.addWidget(info_hint, 0, Qt.AlignRight)
        info_col.addStretch(1)

        body.addLayout(info_col, 2)
        body.addLayout(form_col, 5)
        body.setAlignment(info_col, Qt.AlignTop)
        body.setAlignment(form_col, Qt.AlignTop)
        form_layout.addLayout(body)
        form_layout.addLayout(buttons)
        layout.addWidget(form_panel)

        table_panel = self._panel()
        table_layout = QVBoxLayout(table_panel)
        table_layout.setContentsMargins(22, 18, 22, 18)
        table_layout.setSpacing(10)
        table_title = QLabel("لیست معاملات")
        table_title.setObjectName("SectionTitle")
        self.trades_table = QTableWidget()
        self.trades_table.setColumnCount(10)
        self.trades_table.setHorizontalHeaderLabels(
            ["", "تاریخ", "رمزارز", "مقدار", "قیمت خرید", "نرخ تتر",
                "ارزش گذشته دارایی", "ارزش کنونی دارایی", "مدت زمان", "سود/زیان"]
        )
        self.trades_table.verticalHeader().setVisible(False)
        self.trades_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.trades_table.setSelectionMode(QTableWidget.NoSelection)
        self.trades_table.setFocusPolicy(Qt.NoFocus)
        self.trades_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.trades_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.trades_table.horizontalHeader().sectionClicked.connect(self.handle_trades_header_click)
        self.trades_table.setColumnWidth(0, 64)
        self.trades_table.verticalHeader().setDefaultSectionSize(30)
        self.trades_table.setMinimumHeight(420)
        table_layout.addWidget(table_title)
        table_layout.addWidget(self.trades_table)
        layout.addWidget(table_panel)
        return page

    def _build_income_expense_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)
        title = QLabel("درآمد/هزینه")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)
        year_label = QLabel("سال")
        year_label.setObjectName("TitleMuted")
        self.income_year_combo = QComboBox()
        current_year = current_jalali_year()
        for year in range(current_year - 3, current_year + 4):
            self.income_year_combo.addItem(str(year), year)
        selected_index = max(0, self.income_year_combo.findData(self.income_year))
        self.income_year_combo.setCurrentIndex(selected_index)
        self.income_year_combo.currentIndexChanged.connect(self.handle_income_year_changed)

        self.add_account_btn = QPushButton("افزودن حساب")
        self.add_account_btn.setObjectName("PrimaryButton")
        self.add_account_btn.clicked.connect(self.add_bank_account)
        self.edit_account_btn = QPushButton("ویرایش نام حساب")
        self.edit_account_btn.setObjectName("GhostButton")
        self.edit_account_btn.clicked.connect(self.edit_bank_account)
        self.delete_account_btn = QPushButton("حذف حساب")
        self.delete_account_btn.setObjectName("GhostButton")
        self.delete_account_btn.clicked.connect(self.delete_bank_account)

        top_row.addWidget(year_label)
        top_row.addWidget(self.income_year_combo)
        top_row.addStretch(1)
        top_row.addWidget(self.delete_account_btn)
        top_row.addWidget(self.edit_account_btn)
        top_row.addWidget(self.add_account_btn)
        panel_layout.addLayout(top_row)

        helper = QLabel("برای هر ماه مانده هر حساب بانکی را وارد کنید. اختلاف مجموع مانده‌ها با ماه قبل، به‌همراه «سرمایه‌گذاری»، سود/هزینه نهایی آن ماه را می‌سازد.")
        helper.setObjectName("TitleMuted")
        helper.setWordWrap(True)
        panel_layout.addWidget(helper)

        self.income_tabs = QTabWidget()
        self.income_tabs.setDocumentMode(True)
        self.income_month_widgets = {}
        for month_index, month_name in enumerate(PERSIAN_MONTHS, start=1):
            month_page = QWidget()
            month_layout = QVBoxLayout(month_page)
            month_layout.setContentsMargins(12, 12, 12, 12)
            month_layout.setSpacing(10)

            month_info = QLabel(f"{month_name} - مانده حساب‌ها، سرمایه‌گذاری و سود/هزینه نهایی")
            month_info.setObjectName("TitleMuted")

            accounts_table = QTableWidget()
            accounts_table.setColumnCount(5)
            accounts_table.setHorizontalHeaderLabels(
                ["نام حساب", "آی‌دی", "مانده این ماه", "مانده ماه قبل", "اختلاف"]
            )
            accounts_table.verticalHeader().setVisible(False)
            accounts_table.setEditTriggers(QTableWidget.NoEditTriggers)
            accounts_table.setSelectionBehavior(QTableWidget.SelectRows)
            accounts_table.setSelectionMode(QTableWidget.SingleSelection)
            accounts_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            accounts_table.setMinimumHeight(330)

            investment_row = QHBoxLayout()
            investment_row.setSpacing(12)
            investment_label = QLabel("سرمایه‌گذاری")
            investment_label.setObjectName("SectionTitle")
            investment_input = QLineEdit()
            investment_input.setPlaceholderText("مبلغ سرمایه‌گذاری این ماه")
            investment_input.editingFinished.connect(
                lambda m=month_index: self.save_monthly_investment(m)
            )
            investment_row.addWidget(investment_label)
            investment_row.addWidget(investment_input, 1)

            declared_income_title = QLabel("خوداظهاری درآمد")
            declared_income_title.setObjectName("SectionTitle")
            declared_income_grid = QGridLayout()
            declared_income_grid.setHorizontalSpacing(12)
            declared_income_grid.setVerticalSpacing(10)
            income_label_inputs: list[QLineEdit] = []
            income_value_inputs: list[QLineEdit] = []
            for idx in range(4):
                label_input = QLineEdit()
                label_input.setPlaceholderText(f"عنوان درآمد {idx + 1}")
                value_input = QLineEdit()
                value_input.setPlaceholderText(f"مبلغ درآمد {idx + 1}")
                value_input.textEdited.connect(
                    lambda _text, widget=value_input: self.format_numeric_line_edit(widget)
                )
                label_input.editingFinished.connect(
                    lambda m=month_index: self.save_monthly_self_declaration(m)
                )
                value_input.editingFinished.connect(
                    lambda m=month_index: self.save_monthly_self_declaration(m)
                )
                declared_income_grid.addWidget(label_input, idx, 0)
                declared_income_grid.addWidget(value_input, idx, 1)
                income_label_inputs.append(label_input)
                income_value_inputs.append(value_input)

            declared_expense_row = QHBoxLayout()
            declared_expense_row.setSpacing(12)
            declared_expense_label = QLabel("خوداظهاری هزینه")
            declared_expense_label.setObjectName("SectionTitle")
            declared_expense_input = QLineEdit()
            declared_expense_input.setPlaceholderText("مبلغ هزینه ماه")
            declared_expense_input.textEdited.connect(
                lambda _text, widget=declared_expense_input: self.format_numeric_line_edit(widget)
            )
            declared_expense_input.editingFinished.connect(
                lambda m=month_index: self.save_monthly_self_declaration(m)
            )
            declared_expense_row.addWidget(declared_expense_label)
            declared_expense_row.addWidget(declared_expense_input, 1)

            bank_total_title = QLabel("موجودی حساب بانکی")
            bank_total_title.setObjectName("SectionTitle")
            bank_total_label = QLabel("0 تومان")
            bank_total_label.setObjectName("ValueMain")

            declared_income_total_title = QLabel("درآمد خوداظهاری")
            declared_income_total_title.setObjectName("SectionTitle")
            declared_income_total_label = QLabel("0 تومان")
            declared_income_total_label.setObjectName("ValueMain")

            monthly_cost_title = QLabel("هزینه ماهیانه")
            monthly_cost_title.setObjectName("SectionTitle")
            monthly_cost_label = QLabel("0 تومان")
            monthly_cost_label.setObjectName("ValueMain")

            result_label = QLabel("0 تومان")
            result_label.setObjectName("ValueMain")
            result_title = QLabel("سود/هزینه نهایی")
            result_title.setObjectName("SectionTitle")
            result_hint = QLabel("سبز یعنی سود و قرمز یعنی هزینه")
            result_hint.setObjectName("TitleMuted")

            result_box = QVBoxLayout()
            result_box.setSpacing(4)
            result_box.addWidget(result_title)
            result_box.addWidget(result_label)
            result_box.addWidget(result_hint)

            summary_box = QVBoxLayout()
            summary_box.setSpacing(8)
            for title_widget, value_widget in [
                (bank_total_title, bank_total_label),
                (declared_income_total_title, declared_income_total_label),
                (monthly_cost_title, monthly_cost_label),
            ]:
                summary_box.addWidget(title_widget)
                summary_box.addWidget(value_widget)

            footer_row = QHBoxLayout()
            footer_row.setSpacing(16)
            footer_row.addLayout(investment_row, 3)
            footer_row.addLayout(summary_box, 2)
            footer_row.addLayout(result_box, 2)

            month_layout.addWidget(month_info)
            month_layout.addWidget(accounts_table)
            month_layout.addWidget(declared_income_title)
            month_layout.addLayout(declared_income_grid)
            month_layout.addLayout(declared_expense_row)
            month_layout.addLayout(footer_row)

            self.income_tabs.addTab(month_page, month_name)
            self.income_month_widgets[month_index] = {
                "table": accounts_table,
                "investment_input": investment_input,
                "income_label_inputs": income_label_inputs,
                "income_value_inputs": income_value_inputs,
                "declared_expense_input": declared_expense_input,
                "bank_total_label": bank_total_label,
                "declared_income_total_label": declared_income_total_label,
                "monthly_cost_label": monthly_cost_label,
                "result_label": result_label,
            }

        panel_layout.addWidget(self.income_tabs)
        layout.addWidget(panel)
        return page

    def _build_expense_funds_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)
        title = QLabel("صندوق هزینه‌ها")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)
        year_label = QLabel("سال")
        year_label.setObjectName("TitleMuted")
        self.expense_fund_year_combo = QComboBox()
        current_year = current_jalali_year()
        for year in range(current_year - 3, current_year + 4):
            self.expense_fund_year_combo.addItem(str(year), year)
        selected_index = max(0, self.expense_fund_year_combo.findData(self.expense_fund_year))
        self.expense_fund_year_combo.setCurrentIndex(selected_index)
        self.expense_fund_year_combo.currentIndexChanged.connect(self.handle_expense_fund_year_changed)

        self.add_fund_btn = QPushButton("افزودن صندوق")
        self.add_fund_btn.setObjectName("PrimaryButton")
        self.add_fund_btn.clicked.connect(self.add_expense_fund)
        self.edit_fund_btn = QPushButton("ویرایش صندوق")
        self.edit_fund_btn.setObjectName("GhostButton")
        self.edit_fund_btn.clicked.connect(self.edit_expense_fund)
        self.delete_fund_btn = QPushButton("حذف صندوق")
        self.delete_fund_btn.setObjectName("GhostButton")
        self.delete_fund_btn.clicked.connect(self.delete_expense_fund)

        top_row.addWidget(year_label)
        top_row.addWidget(self.expense_fund_year_combo)
        top_row.addStretch(1)
        top_row.addWidget(self.delete_fund_btn)
        top_row.addWidget(self.edit_fund_btn)
        top_row.addWidget(self.add_fund_btn)
        panel_layout.addLayout(top_row)

        helper = QLabel("در هر ماه برای هر صندوق درصد از درآمد ماهیانه وارد کنید. سیستم بر اساس درآمد همان ماه تخصیص می‌دهد و پس از ثبت هزینه مصرف‌شده، موجودی جاری صندوق را کم می‌کند.")
        helper.setObjectName("TitleMuted")
        helper.setWordWrap(True)
        panel_layout.addWidget(helper)

        self.expense_fund_tabs = QTabWidget()
        self.expense_fund_tabs.setDocumentMode(True)
        self.expense_fund_month_widgets = {}
        for month_index, month_name in enumerate(PERSIAN_MONTHS, start=1):
            month_page = QWidget()
            month_layout = QVBoxLayout(month_page)
            month_layout.setContentsMargins(12, 12, 12, 12)
            month_layout.setSpacing(10)

            month_info = QLabel(f"{month_name} - درصد تخصیص، مبلغ تخصیص‌یافته، موجودی جاری و هزینه‌های مصرف‌شده صندوق‌ها")
            month_info.setObjectName("TitleMuted")

            funds_table = QTableWidget()
            funds_table.setColumnCount(7)
            funds_table.setHorizontalHeaderLabels(
                ["صندوق", "آی‌دی", "درصد", "تخصیص شده", "موجودی جاری", "هزینه مصرف‌شده", "تایید"]
            )
            funds_table.verticalHeader().setVisible(False)
            funds_table.setEditTriggers(QTableWidget.NoEditTriggers)
            funds_table.setSelectionBehavior(QTableWidget.SelectRows)
            funds_table.setSelectionMode(QTableWidget.SingleSelection)
            funds_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            funds_table.setMinimumHeight(360)

            month_layout.addWidget(month_info)
            month_layout.addWidget(funds_table)

            self.expense_fund_tabs.addTab(month_page, month_name)
            self.expense_fund_month_widgets[month_index] = {
                "funds_table": funds_table,
            }

        panel_layout.addWidget(self.expense_fund_tabs)
        layout.addWidget(panel)
        return page

    def _build_settings_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)
        title = QLabel("تنظیمات")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignRight)
        self.api_key_input = QLineEdit(
            self.settings.get("coinmarketcap_api_key", ""))
        self.default_usdt_input = QLineEdit(
            format_number_text(self.settings.get("default_usdt_irt", "85000")))
        form.addRow("کلید API", self.api_key_input)
        form.addRow("تتر پیش‌فرض", self.default_usdt_input)
        panel_layout.addLayout(form)

        guide_title = QLabel("راهنمای سریع نرم‌افزار")
        guide_title.setObjectName("SectionTitle")
        guide_body = QLabel(
            "داشبورد: خلاصه دارایی‌ها، سود و زیان و نمودارها را نشان می‌دهد.\n"
            "معاملات: ثبت، ویرایش و حذف معاملات رمزارزی و مشاهده ارزش گذشته و فعلی.\n"
            "درآمد/هزینه: ثبت حساب‌های بانکی، مانده ماهانه، سرمایه‌گذاری و خوداظهاری درآمد/هزینه.\n"
            "صندوق هزینه‌ها: تعریف صندوق‌ها، درصد تخصیص و ثبت هزینه‌های مصرف‌شده.\n"
            "سبدسرمایه: مدیریت باکس‌های دارایی، درصد هدف، وضعیت تخصیص و نمودار دایره‌ای.\n"
            "ایمپورت/اکسپورت: دریافت و بازگردانی داده‌های هر بخش در قالب فایل اکسل.\n"
            "تنظیمات: مدیریت API کوین‌مارکت‌کپ و مقادیر پیش‌فرض برنامه.\n\n"
            "دریافت API رایگان CoinMarketCap:\n"
            "1. وارد سایت coinmarketcap.com/api شوید و گزینه Get Your API Key Now را بزنید.\n"
            "2. یک حساب رایگان بسازید یا وارد حساب خود شوید.\n"
            "3. در پنل API، پلن Basic Free را فعال کنید.\n"
            "4. کلید اختصاصی ساخته‌شده را کپی و در فیلد کلید API این نرم‌افزار وارد کنید.\n"
            "5. سپس روی تست اتصال یا بروزرسانی قیمت بزنید تا قیمت‌ها و وضعیت اعتبار بررسی شود."
        )
        guide_body.setObjectName("TitleMuted")
        guide_body.setWordWrap(True)
        panel_layout.addWidget(guide_title)
        panel_layout.addWidget(guide_body)

        api_help_title = QLabel("راهنمای کوتاه API اختصاصی")
        api_help_title.setObjectName("SectionTitle")
        api_help_body = QLabel(
            "اگر نمی‌خواهید از کلید پیش‌فرض استفاده کنید، از مسیر "
            "<a href='https://coinmarketcap.com/api/'>coinmarketcap.com/api</a> "
            "ثبت‌نام کنید، پلن رایگان را فعال کنید، سپس API Key اختصاصی را در این صفحه وارد کنید. "
            "بعد از ثبت کلید، این نرم‌افزار با endpoint رسمی CoinMarketCap وضعیت اتصال و اعتبار باقی‌مانده ماهانه را هم نمایش می‌دهد."
        )
        api_help_body.setObjectName("TitleMuted")
        api_help_body.setWordWrap(True)
        api_help_body.setOpenExternalLinks(True)
        api_help_body.setTextFormat(Qt.RichText)
        api_help_body.setTextInteractionFlags(Qt.TextBrowserInteraction)
        panel_layout.addWidget(api_help_title)
        panel_layout.addWidget(api_help_body)

        status_title = QLabel("وضعیت API")
        status_title.setObjectName("SectionTitle")
        panel_layout.addWidget(status_title)

        status_grid = QGridLayout()
        status_grid.setHorizontalSpacing(18)
        status_grid.setVerticalSpacing(10)

        status_labels = [
            "وضعیت اتصال",
            "ریکوئست باقی‌مانده ماهانه",
            "اعتبار مصرف‌شده ماهانه",
            "ریکوئست باقی‌مانده این دقیقه",
            "زمان ریست اعتبار ماهانه",
        ]
        for row, label_text in enumerate(status_labels):
            label = QLabel(label_text)
            label.setObjectName("BodyText")
            value = QLabel("در حال بررسی")
            value.setObjectName("TitleMuted")
            status_grid.addWidget(label, row, 0)
            status_grid.addWidget(value, row, 1)
            if row == 0:
                self.api_status_value = value
            elif row == 1:
                self.api_monthly_left_value = value
            elif row == 2:
                self.api_monthly_used_value = value
            elif row == 3:
                self.api_minute_left_value = value
            else:
                self.api_reset_value = value

        status_grid.setColumnStretch(1, 1)
        panel_layout.addLayout(status_grid)

        actions = QHBoxLayout()
        self.connection_status = QLabel("اتصال بررسی نشده")
        self.connection_status.setObjectName("TitleMuted")
        save_btn = QPushButton("ذخیره تنظیمات")
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self.save_settings)
        test_btn = QPushButton("تست اتصال")
        test_btn.setObjectName("GhostButton")
        test_btn.clicked.connect(self.refresh_prices)
        actions.addWidget(self.connection_status)
        actions.addStretch(1)
        actions.addWidget(test_btn)
        actions.addWidget(save_btn)
        panel_layout.addLayout(actions)
        layout.addWidget(panel)
        return page

    def _build_about_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)

        title = QLabel("درباره ما")
        title.setObjectName("SectionTitle")
        app_name = QLabel("Agent Portfolio Tracker")
        app_name.setObjectName("ValueMain")
        github_label = QLabel(
            "گیت‌هاب پروژه: "
            "<a style='color:#ffffff; text-decoration:none;' href='https://github.com/siahtirilab/Agent_Portfolio_Tracker'>"
            "github.com/siahtirilab/Agent_Portfolio_Tracker</a>"
        )
        github_label.setObjectName("TitleMuted")
        github_label.setOpenExternalLinks(True)
        github_label.setTextFormat(Qt.RichText)
        github_label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        website_label = QLabel(
            "سایت سازنده: "
            "<a style='color:#ffffff; text-decoration:none;' href='https://siahtiri.ir'>"
            "siahtiri.ir</a>"
        )
        website_label.setObjectName("TitleMuted")
        website_label.setOpenExternalLinks(True)
        website_label.setTextFormat(Qt.RichText)
        website_label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        email_label = QLabel(
            "ایمیل: "
            "<a style='color:#ffffff; text-decoration:none;' href='mailto:siahtirim@gmail.com'>"
            "siahtirim@gmail.com</a>"
        )
        email_label.setObjectName("TitleMuted")
        email_label.setOpenExternalLinks(True)
        email_label.setTextFormat(Qt.RichText)
        email_label.setTextInteractionFlags(Qt.TextBrowserInteraction)

        panel_layout.addWidget(title)
        panel_layout.addWidget(app_name)
        panel_layout.addWidget(github_label)
        panel_layout.addWidget(website_label)
        panel_layout.addWidget(email_label)
        panel_layout.addStretch(1)

        layout.addWidget(panel)
        return page

    def _build_import_export_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        sections = [
            ("trades", "معاملات", "تمام داده‌های ثبت‌شده در بخش معاملات در قالب اکسل."),
            ("income_expense", "درآمد/هزینه", "حساب‌ها، مانده‌های ماهانه، سرمایه‌گذاری و خوداظهاری درآمد/هزینه."),
            ("expense_funds", "صندوق هزینه‌ها", "تعریف صندوق‌ها و داده‌های تخصیص و هزینه‌های ثبت‌شده."),
            ("investment_basket", "سبدسرمایه", "باکس‌های سبد، درصدها، مقادیر و تنظیمات سبدسرمایه."),
            ("settings", "تنظیمات", "تنظیمات عمومی برنامه مثل API و مقادیر پیش‌فرض."),
        ]

        for section_key, title_text, description in sections:
            panel = self._panel()
            panel_layout = QVBoxLayout(panel)
            panel_layout.setContentsMargins(22, 18, 22, 18)
            panel_layout.setSpacing(12)

            title = QLabel(title_text)
            title.setObjectName("SectionTitle")
            body = QLabel(description)
            body.setObjectName("TitleMuted")
            body.setWordWrap(True)
            panel_layout.addWidget(title)
            panel_layout.addWidget(body)
            if section_key == "income_expense":
                scope_label = QLabel("اکسل این بخش به‌صورت خودکار شامل تمام داده‌های ۱۰ سال اخیر شما خواهد بود و نیازی به انتخاب سال نیست.")
                scope_label.setObjectName("TitleMuted")
                scope_label.setWordWrap(True)
                panel_layout.addWidget(scope_label)

            actions = QHBoxLayout()
            actions.setSpacing(10)
            export_btn = QPushButton("اکسپورت اکسل")
            export_btn.setObjectName("PrimaryButton")
            export_btn.clicked.connect(
                lambda _checked=False, key=section_key, label=title_text: self.export_section_data(key, label)
            )
            import_btn = QPushButton("ایمپورت اکسل")
            import_btn.setObjectName("GhostButton")
            import_btn.clicked.connect(
                lambda _checked=False, key=section_key, label=title_text: self.import_section_data(key, label)
            )
            actions.addStretch(1)
            actions.addWidget(import_btn)
            actions.addWidget(export_btn)

            panel_layout.addLayout(actions)
            layout.addWidget(panel)

        layout.addStretch(1)
        return page

    def _switch_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        titles = ["داشبورد", "معاملات", "درآمد/هزینه", "صندوق هزینه‌ها", "سبدسرمایه", "ایمپورت/اکسپورت", "درباره ما", "تنظیمات"]
        self.top_title.setText(titles[index])

        for button_index, card in enumerate(self.nav_buttons):
            active = button_index == index
            card.setObjectName("MenuActive" if active else "MenuIdle")
            card._icon_label.setStyleSheet(
                # type: ignore[attr-defined]
                f"color: {'#09101c' if active else '#cfd6e4'}; font-size: 18px;")
            # type: ignore[attr-defined]
            card._text_label.setObjectName(
                "MenuTextLight" if active else "MenuText")
            card.style().unpolish(card)
            card.style().polish(card)
            card._text_label.style().unpolish(
                card._text_label)  # type: ignore[attr-defined]
            card._text_label.style().polish(
                card._text_label)  # type: ignore[attr-defined]

    def export_section_data(self, section_key: str, section_label: str) -> None:
        suggested_name = f"{section_key}.xlsx"
        file_path, _selected_filter = QFileDialog.getSaveFileName(
            self,
            f"اکسپورت {section_label}",
            str(Path.cwd() / suggested_name),
            "Excel Files (*.xlsx)",
        )
        if not file_path:
            return
        if not file_path.lower().endswith(".xlsx"):
            file_path += ".xlsx"
        self.storage.export_section(section_key, file_path)
        self.show_info(f"اکسپورت بخش {section_label} با موفقیت انجام شد.")

    def import_section_data(self, section_key: str, section_label: str) -> None:
        file_path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            f"ایمپورت {section_label}",
            str(Path.cwd()),
            "Excel Files (*.xlsx)",
        )
        if not file_path:
            return
        self.storage.import_section(section_key, file_path)
        self.settings = self.storage.load_settings()
        if hasattr(self, "api_key_input"):
            self.api_key_input.setText(self.settings.get("coinmarketcap_api_key", ""))
        if hasattr(self, "default_usdt_input"):
            self.set_numeric_line_edit_value(
                self.default_usdt_input,
                self.settings.get("default_usdt_irt", "85000"),
            )
        if hasattr(self, "top_usdt_input"):
            self.set_numeric_line_edit_value(
                self.top_usdt_input,
                self.settings.get("default_usdt_irt", "85000"),
            )
        self.refresh_all_views()
        self.show_info(f"ایمپورت بخش {section_label} با موفقیت انجام شد.")

    def _setup_numeric_inputs(self) -> None:
        numeric_inputs = [
            self.top_usdt_input,
            self.quantity_input,
            self.buy_price_input,
            self.usdt_irt_input,
            self.default_usdt_input,
        ]
        for line_edit in numeric_inputs:
            line_edit.textEdited.connect(
                lambda _text, widget=line_edit: self.format_numeric_line_edit(widget)
            )
            self.format_numeric_line_edit(line_edit)

    def format_numeric_line_edit(self, widget: QLineEdit) -> None:
        formatted = format_number_text(widget.text())
        if formatted == widget.text():
            return
        cursor_from_end = len(widget.text()) - widget.cursorPosition()
        widget.blockSignals(True)
        widget.setText(formatted)
        widget.blockSignals(False)
        widget.setCursorPosition(max(0, len(formatted) - cursor_from_end))

    def format_integer_line_edit(self, widget: QLineEdit) -> None:
        formatted = format_integer_number_text(widget.text())
        if formatted == widget.text():
            return
        cursor_from_end = len(widget.text()) - widget.cursorPosition()
        widget.blockSignals(True)
        widget.setText(formatted)
        widget.blockSignals(False)
        widget.setCursorPosition(max(0, len(formatted) - cursor_from_end))

    def set_numeric_line_edit_value(self, widget: QLineEdit, value: object) -> None:
        widget.setText(format_number_text(value))

    def handle_coin_changed(self) -> None:
        data = self.coin_combo.currentData()
        if not data:
            return
        symbol = data["symbol"]
        price = self.latest_prices.get(symbol)
        if price:
            self.live_price_label.setText(format_usd(price))
            self.set_numeric_line_edit_value(self.buy_price_input, f"{price:.6f}")
        else:
            self.live_price_label.setText("$0.00")
        if not self.usdt_irt_input.text().strip():
            self.set_numeric_line_edit_value(
                self.usdt_irt_input,
                self.top_usdt_input.text().strip() or self.settings.get("default_usdt_irt", "85000"),
            )

    def save_live_usdt_rate(self) -> None:
        usdt_rate = safe_float(self.top_usdt_input.text())
        if usdt_rate <= 0:
            self.show_error("قیمت تتر به تومان باید بزرگ‌تر از صفر باشد.")
            return

        self.set_numeric_line_edit_value(self.default_usdt_input, f"{usdt_rate:.0f}")
        self.save_settings(show_message=False)
        self.refresh_all_views()
        self.show_info("قیمت لحظه‌ای تتر ذخیره و اعمال شد.")

    def save_trade(self) -> None:
        data = self.coin_combo.currentData()
        quantity = safe_float(self.quantity_input.text())
        buy_price = safe_float(self.buy_price_input.text())
        usdt_irt = safe_float(self.usdt_irt_input.text())
        if not data or quantity <= 0 or buy_price <= 0 or usdt_irt <= 0:
            self.show_error("لطفاً اطلاعات معامله را کامل و صحیح وارد کنید.")
            return

        self.storage.add_trade(
            {
                "coin_symbol": data["symbol"],
                "coin_name": data["name"],
                "quantity": quantity,
                "buy_price_usd": buy_price,
                "buy_usdt_irt": usdt_irt,
                "trade_date": self.trade_date_input.date().toString("yyyy-MM-dd"),
                "created_at": pd.Timestamp.now().isoformat(timespec="seconds"),
            }
        )
        self.clear_trade_form(reset_price=False)
        self.refresh_all_views()
        self.show_info("معامله با موفقیت ثبت شد.")

    def update_trade(self) -> None:
        if not self.selected_trade_id:
            self.show_error("ابتدا یک معامله را از جدول انتخاب کنید.")
            return

        data = self.coin_combo.currentData()
        quantity = safe_float(self.quantity_input.text())
        buy_price = safe_float(self.buy_price_input.text())
        usdt_irt = safe_float(self.usdt_irt_input.text())
        if not data or quantity <= 0 or buy_price <= 0 or usdt_irt <= 0:
            self.show_error("لطفاً اطلاعات معامله را کامل و صحیح وارد کنید.")
            return

        self.storage.update_trade(
            self.selected_trade_id,
            {
                "coin_symbol": data["symbol"],
                "coin_name": data["name"],
                "quantity": quantity,
                "buy_price_usd": buy_price,
                "buy_usdt_irt": usdt_irt,
                "trade_date": self.trade_date_input.date().toString("yyyy-MM-dd"),
            },
        )
        self.clear_trade_form(reset_price=False)
        self.refresh_all_views()
        self.show_info("معامله با موفقیت ویرایش شد.")

    def delete_trade(self) -> None:
        if not self.selected_trade_ids:
            self.show_error("ابتدا یک معامله را از جدول انتخاب کنید.")
            return
        deleted_count = len(self.selected_trade_ids)
        for trade_id in list(self.selected_trade_ids):
            self.storage.delete_trade(trade_id)
        self.clear_trade_form(reset_price=False)
        self.refresh_all_views()
        if deleted_count > 1:
            self.show_info("معامله‌های انتخاب‌شده حذف شدند.")
        else:
            self.show_info("معامله حذف شد.")

    def clear_trade_form(self, reset_price: bool = True) -> None:
        self.selected_trade_id = None
        self.selected_trade_ids.clear()
        self.quantity_input.clear()
        if reset_price:
            self.buy_price_input.clear()
        self.usdt_irt_input.clear()
        self.trade_date_input.setDate(today_jalali_qdate())
        for checkbox in self.trade_checkboxes:
            self.set_trade_button_selected(checkbox, False)
        self.update_trade_btn.setEnabled(False)
        self.delete_trade_btn.setEnabled(False)

    def handle_trade_selector_click(self, row_index: int) -> None:
        if row_index >= len(self.current_trades):
            self.selected_trade_id = None
            self.selected_trade_ids.clear()
            self.update_trade_btn.setEnabled(False)
            self.delete_trade_btn.setEnabled(False)
            return

        trade = self.current_trades.iloc[row_index]
        trade_id = str(trade["trade_id"])
        ctrl_pressed = bool(QApplication.keyboardModifiers() & Qt.ControlModifier)
        is_selected = trade_id in self.selected_trade_ids

        if ctrl_pressed:
            if is_selected:
                self.selected_trade_ids.discard(trade_id)
                if self.selected_trade_id == trade_id:
                    self.selected_trade_id = None
            else:
                self.selected_trade_ids.add(trade_id)
                self.selected_trade_id = trade_id
                self.load_trade_into_form(row_index)
        else:
            self.selected_trade_ids = {trade_id}
            self.selected_trade_id = trade_id
            self.load_trade_into_form(row_index)

        if len(self.selected_trade_ids) == 1 and self.selected_trade_id not in self.selected_trade_ids:
            self.selected_trade_id = next(iter(self.selected_trade_ids))

        if len(self.selected_trade_ids) == 1 and self.selected_trade_id:
            selected_index = self.find_trade_row_index(self.selected_trade_id)
            if selected_index is not None:
                self.load_trade_into_form(selected_index)
        elif not self.selected_trade_ids:
            self.selected_trade_id = None

        self.sync_trade_selection_ui()

    def sync_trade_selection_ui(self) -> None:
        for row_index, checkbox in enumerate(self.trade_checkboxes):
            if row_index >= len(self.current_trades):
                self.set_trade_button_selected(checkbox, False)
                continue
            trade_id = str(self.current_trades.iloc[row_index]["trade_id"])
            self.set_trade_button_selected(checkbox, trade_id in self.selected_trade_ids)

        self.update_trade_btn.setEnabled(len(self.selected_trade_ids) == 1)
        self.delete_trade_btn.setEnabled(bool(self.selected_trade_ids))

    def set_trade_button_selected(self, button: QWidget, selected: bool) -> None:
        button.setProperty("selected", selected)
        button.style().unpolish(button)
        button.style().polish(button)

    def on_trade_checkbox_changed(self, row_index: int, checked: bool) -> None:
        # Kept for backward compatibility with any old signal wiring.
        if checked:
            self.handle_trade_selector_click(row_index)
        else:
            trade = self.current_trades.iloc[row_index] if row_index < len(self.current_trades) else None
            if trade is not None:
                self.selected_trade_ids.discard(str(trade["trade_id"]))
                if self.selected_trade_id == str(trade["trade_id"]):
                    self.selected_trade_id = None
            self.sync_trade_selection_ui()

    def load_trade_into_form(self, row_index: int) -> None:
        if row_index >= len(self.current_trades):
            return
        trade = self.current_trades.iloc[row_index]
        coin_text = f'{trade["coin_name"]} ({trade["coin_symbol"]})'
        index = self.coin_combo.findText(coin_text)
        if index >= 0:
            self.coin_combo.setCurrentIndex(index)
        self.set_numeric_line_edit_value(self.quantity_input, trade["quantity"])
        self.set_numeric_line_edit_value(self.buy_price_input, trade["buy_price_usd"])
        self.set_numeric_line_edit_value(self.usdt_irt_input, trade["buy_usdt_irt"])
        self.trade_date_input.setDate(QDate.fromString(
            str(trade["trade_date"]), "yyyy-MM-dd"))

    def find_trade_row_index(self, trade_id: str) -> int | None:
        for row_index, (_, row) in enumerate(self.current_trades.iterrows()):
            if str(row["trade_id"]) == trade_id:
                return row_index
        return None

    def handle_trades_header_click(self, column_index: int) -> None:
        if column_index == 0:
            return
        if self.trade_sort_column == column_index:
            self.trade_sort_ascending = not self.trade_sort_ascending
        else:
            self.trade_sort_column = column_index
            self.trade_sort_ascending = True
        self.refresh_trades_table()

    def get_selected_income_year(self) -> int:
        combo = getattr(self, "income_year_combo", None)
        if isinstance(combo, QComboBox):
            return int(combo.currentData() or self.income_year)
        return self.income_year

    def handle_income_year_changed(self) -> None:
        self.income_year = self.get_selected_income_year()
        self.refresh_income_expense_page()

    def get_selected_expense_fund_year(self) -> int:
        return int(self.expense_fund_year_combo.currentData() or self.expense_fund_year)

    def handle_expense_fund_year_changed(self) -> None:
        self.expense_fund_year = self.get_selected_expense_fund_year()
        self.refresh_expense_funds_page()

    def get_selected_dashboard_year(self) -> int:
        return int(self.dashboard_year_combo.currentData() or self.dashboard_income_year)

    def handle_dashboard_year_changed(self) -> None:
        self.dashboard_income_year = self.get_selected_dashboard_year()
        self.refresh_dashboard()

    def handle_annual_header_click(self, column_index: int) -> None:
        if self.annual_sort_column == column_index:
            self.annual_sort_ascending = not self.annual_sort_ascending
        else:
            self.annual_sort_column = column_index
            self.annual_sort_ascending = True
        self.refresh_dashboard_income_summary()

    def get_previous_period(self, year: int, month_index: int) -> tuple[int, int]:
        if month_index == 1:
            return year - 1, 12
        return year, month_index - 1

    def get_selected_bank_account_id(self) -> str | None:
        month_widgets = self.income_month_widgets.get(self.income_tabs.currentIndex() + 1)
        if not month_widgets:
            return None
        table = month_widgets["table"]
        assert isinstance(table, QTableWidget)
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 1)
        return item.text() if item else None

    def add_bank_account(self) -> None:
        accounts = self.storage.load_bank_accounts()
        if len(accounts) >= 10:
            self.show_error("حداکثر ۱۰ حساب بانکی می‌توانید تعریف کنید.")
            return
        name, accepted = QInputDialog.getText(self, "افزودن حساب", "نام حساب بانکی:")
        if not accepted or not name.strip():
            return
        self.storage.add_bank_account(name.strip())
        self.refresh_income_expense_page()
        self.show_info("حساب بانکی جدید اضافه شد.")

    def edit_bank_account(self) -> None:
        account_id = self.get_selected_bank_account_id()
        if not account_id:
            self.show_error("ابتدا یک حساب را از جدول ماه انتخاب کنید.")
            return
        accounts = self.storage.load_bank_accounts()
        match = accounts[accounts["account_id"].astype(str) == str(account_id)]
        if match.empty:
            self.show_error("حساب بانکی انتخاب‌شده پیدا نشد.")
            return
        current_name = str(match.iloc[0]["account_name"])
        name, accepted = QInputDialog.getText(
            self, "ویرایش حساب", "نام جدید حساب بانکی:", text=current_name
        )
        if not accepted or not name.strip():
            return
        self.storage.update_bank_account(account_id, name.strip())
        self.refresh_income_expense_page()
        self.show_info("نام حساب بانکی ویرایش شد.")

    def delete_bank_account(self) -> None:
        account_id = self.get_selected_bank_account_id()
        if not account_id:
            self.show_error("ابتدا یک حساب را از جدول ماه انتخاب کنید.")
            return
        result = QMessageBox.question(
            self,
            "حذف حساب",
            "این حساب بانکی و همه مانده‌های ماهانه‌اش حذف شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if result != QMessageBox.Yes:
            return
        self.storage.delete_bank_account(account_id)
        self.refresh_income_expense_page()
        self.show_info("حساب بانکی حذف شد.")

    def get_selected_expense_fund_id(self) -> str | None:
        month_widgets = self.expense_fund_month_widgets.get(self.expense_fund_tabs.currentIndex() + 1)
        if not month_widgets:
            return None
        table = month_widgets["funds_table"]
        assert isinstance(table, QTableWidget)
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 1)
        return item.text() if item else None

    def add_expense_fund(self) -> None:
        name, accepted = QInputDialog.getText(self, "افزودن صندوق", "نام صندوق هزینه:")
        if not accepted or not name.strip():
            return
        self.storage.add_expense_fund(name.strip())
        self.refresh_income_expense_page()
        self.show_info("صندوق هزینه جدید اضافه شد.")

    def edit_expense_fund(self) -> None:
        fund_id = self.get_selected_expense_fund_id()
        if not fund_id:
            self.show_error("ابتدا یک صندوق را از جدول ماه انتخاب کنید.")
            return
        funds = self.storage.load_expense_funds()
        match = funds[funds["fund_id"].astype(str) == str(fund_id)]
        if match.empty:
            self.show_error("صندوق انتخاب‌شده پیدا نشد.")
            return
        current_name = str(match.iloc[0]["fund_name"])
        name, accepted = QInputDialog.getText(
            self, "ویرایش صندوق", "نام جدید صندوق:", text=current_name
        )
        if not accepted or not name.strip():
            return
        self.storage.update_expense_fund(fund_id, name.strip())
        self.refresh_income_expense_page()
        self.show_info("نام صندوق ویرایش شد.")

    def delete_expense_fund(self) -> None:
        fund_id = self.get_selected_expense_fund_id()
        if not fund_id:
            self.show_error("ابتدا یک صندوق را از جدول ماه انتخاب کنید.")
            return
        result = QMessageBox.question(
            self,
            "حذف صندوق",
            "این صندوق و همه داده‌های ماهانه‌اش حذف شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if result != QMessageBox.Yes:
            return
        self.storage.delete_expense_fund(fund_id)
        self.refresh_income_expense_page()
        self.show_info("صندوق حذف شد.")

    def save_monthly_expense_fund_percent(self, month_index: int, fund_id: str, widget: QLineEdit) -> None:
        self.format_integer_line_edit(widget)
        percent = max(0.0, safe_float(widget.text()))
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_spent = 0.0
        if not monthly_funds.empty:
            match = monthly_funds[
                (monthly_funds["year"].astype(str) == str(self.get_selected_expense_fund_year()))
                & (monthly_funds["month_index"].astype(str) == str(month_index))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty:
                current_spent = safe_float(match.iloc[0]["spent_amount_irt"])
        self.storage.set_monthly_expense_fund(
            self.get_selected_expense_fund_year(),
            month_index,
            fund_id,
            percent,
            current_spent,
        )
        self.refresh_expense_funds_page()

    def confirm_monthly_expense_fund_spent(self, month_index: int, fund_id: str, widget: QLineEdit) -> None:
        self.format_numeric_line_edit(widget)
        spent_amount = max(0.0, safe_float(widget.text()))
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_percent = 0.0
        if not monthly_funds.empty:
            match = monthly_funds[
                (monthly_funds["year"].astype(str) == str(self.get_selected_expense_fund_year()))
                & (monthly_funds["month_index"].astype(str) == str(month_index))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty:
                current_percent = safe_float(match.iloc[0]["allocation_percent"])
        self.storage.set_monthly_expense_fund(
            self.get_selected_expense_fund_year(),
            month_index,
            fund_id,
            current_percent,
            spent_amount,
        )
        self.refresh_expense_funds_page()

    def save_monthly_balance(self, month_index: int, account_id: str, widget: QLineEdit) -> None:
        self.format_integer_line_edit(widget)
        amount = safe_float(widget.text())
        self.storage.set_monthly_balance(self.get_selected_income_year(), month_index, account_id, amount)
        self.refresh_income_expense_page()

    def save_monthly_investment(self, month_index: int) -> None:
        month_widgets = self.income_month_widgets.get(month_index)
        if not month_widgets:
            return
        investment_input = month_widgets["investment_input"]
        assert isinstance(investment_input, QLineEdit)
        self.format_numeric_line_edit(investment_input)
        amount = safe_float(investment_input.text())
        self.storage.set_monthly_investment(self.get_selected_income_year(), month_index, amount)
        self.refresh_income_expense_page()

    def save_monthly_self_declaration(self, month_index: int) -> None:
        month_widgets = self.income_month_widgets.get(month_index)
        if not month_widgets:
            return
        income_label_inputs = month_widgets["income_label_inputs"]
        income_value_inputs = month_widgets["income_value_inputs"]
        declared_expense_input = month_widgets["declared_expense_input"]
        assert isinstance(declared_expense_input, QLineEdit)
        payload: dict[str, object] = {}
        for idx, label_input in enumerate(income_label_inputs, start=1):
            value_input = income_value_inputs[idx - 1]
            assert isinstance(label_input, QLineEdit)
            assert isinstance(value_input, QLineEdit)
            self.format_numeric_line_edit(value_input)
            payload[f"income_label_{idx}"] = label_input.text().strip() or f"درآمد {idx}"
            payload[f"income_value_{idx}"] = safe_float(value_input.text())
        self.format_numeric_line_edit(declared_expense_input)
        payload["declared_expense_irt"] = safe_float(declared_expense_input.text())
        self.storage.set_monthly_self_declaration(
            self.get_selected_income_year(),
            month_index,
            payload,
        )
        self.refresh_income_expense_page()
        self.refresh_expense_funds_page()
        self.refresh_dashboard()

    def build_income_expense_year_data(self, year: int) -> list[dict[str, object]]:
        accounts = self.storage.load_bank_accounts().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        balances = self.storage.load_monthly_balances()
        investments = self.storage.load_monthly_investments()
        self_declarations = self.storage.load_monthly_self_declaration()
        monthly_funds = self.storage.load_monthly_expense_funds()

        balance_lookup: dict[tuple[int, int, str], float] = {}
        for _, row in balances.iterrows():
            key = (int(safe_float(row["year"])), int(safe_float(row["month_index"])), str(row["account_id"]))
            balance_lookup[key] = safe_float(row["amount_irt"])

        investment_lookup: dict[tuple[int, int], float] = {}
        for _, row in investments.iterrows():
            key = (int(safe_float(row["year"])), int(safe_float(row["month_index"])))
            investment_lookup[key] = safe_float(row["investment_irt"])

        declaration_lookup: dict[tuple[int, int], dict[str, object]] = {}
        for _, row in self_declarations.iterrows():
            key = (int(safe_float(row["year"])), int(safe_float(row["month_index"])))
            declaration_lookup[key] = row.to_dict()

        fund_lookup: dict[tuple[int, int, str], dict[str, float]] = {}
        for _, row in monthly_funds.iterrows():
            key = (
                int(safe_float(row["year"])),
                int(safe_float(row["month_index"])),
                str(row["fund_id"]),
            )
            fund_lookup[key] = {
                "allocation_percent": safe_float(row["allocation_percent"]),
                "spent_amount_irt": safe_float(row["spent_amount_irt"]),
            }

        running_fund_balances: dict[str, float] = {
            str(row["fund_id"]): 0.0 for _, row in funds.iterrows()
        }

        rows: list[dict[str, object]] = []
        for month_index, month_name in enumerate(PERSIAN_MONTHS, start=1):
            month_total = 0.0
            bank_total = 0.0
            previous_year, previous_month = self.get_previous_period(year, month_index)
            for _, account_row in accounts.iterrows():
                account_id = str(account_row["account_id"])
                current_amount = balance_lookup.get((year, month_index, account_id), 0.0)
                previous_amount = balance_lookup.get((previous_year, previous_month, account_id), 0.0)
                month_total += current_amount - previous_amount
                bank_total += current_amount

            declaration = declaration_lookup.get((year, month_index), {})
            income_labels = []
            income_values = []
            declared_income_total = 0.0
            for idx in range(1, 5):
                label = str(declaration.get(f"income_label_{idx}", "") or f"درآمد {idx}")
                value = safe_float(declaration.get(f"income_value_{idx}", 0.0))
                income_labels.append(label)
                income_values.append(value)
                declared_income_total += value

            investment_value = investment_lookup.get((year, month_index), 0.0)
            final_value = month_total + investment_value
            monthly_cost = declared_income_total - final_value
            declared_expense = safe_float(declaration.get("declared_expense_irt", 0.0))
            fund_rows: list[dict[str, object]] = []
            for _, fund_row in funds.iterrows():
                fund_id = str(fund_row["fund_id"])
                fund_name = str(fund_row["fund_name"])
                fund_data = fund_lookup.get((year, month_index, fund_id), {})
                allocation_percent = safe_float(fund_data.get("allocation_percent", 0.0))
                spent_amount = safe_float(fund_data.get("spent_amount_irt", 0.0))
                allocation_amount = declared_income_total * (allocation_percent / 100.0)
                current_balance = running_fund_balances.get(fund_id, 0.0) + allocation_amount - spent_amount
                running_fund_balances[fund_id] = current_balance
                fund_rows.append(
                    {
                        "fund_id": fund_id,
                        "fund_name": fund_name,
                        "allocation_percent": allocation_percent,
                        "allocation_amount": allocation_amount,
                        "spent_amount": spent_amount,
                        "current_balance": current_balance,
                    }
                )

            rows.append(
                {
                    "month_index": month_index,
                    "month_name": month_name,
                    "bank_total": bank_total,
                    "investment": investment_value,
                    "profit": final_value,
                    "monthly_cost": monthly_cost,
                    "declared_expense": declared_expense,
                    "income_labels": income_labels,
                    "income_values": income_values,
                    "fund_rows": fund_rows,
                }
            )
        return rows

    def refresh_income_expense_page(self) -> None:
        self.bank_accounts = self.storage.load_bank_accounts().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        self.expense_funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        year = self.get_selected_income_year()
        balances = self.storage.load_monthly_balances()
        balance_lookup: dict[tuple[int, int, str], float] = {}
        for _, balance_row in balances.iterrows():
            key = (
                int(safe_float(balance_row["year"])),
                int(safe_float(balance_row["month_index"])),
                str(balance_row["account_id"]),
            )
            balance_lookup[key] = safe_float(balance_row["amount_irt"])
        year_rows = self.build_income_expense_year_data(year)
        year_lookup = {int(row["month_index"]): row for row in year_rows}

        for month_index, month_name in enumerate(PERSIAN_MONTHS, start=1):
            month_widgets = self.income_month_widgets.get(month_index)
            if not month_widgets:
                continue
            table = month_widgets["table"]
            investment_input = month_widgets["investment_input"]
            income_label_inputs = month_widgets["income_label_inputs"]
            income_value_inputs = month_widgets["income_value_inputs"]
            declared_expense_input = month_widgets["declared_expense_input"]
            bank_total_label = month_widgets["bank_total_label"]
            declared_income_total_label = month_widgets["declared_income_total_label"]
            monthly_cost_label = month_widgets["monthly_cost_label"]
            result_label = month_widgets["result_label"]
            assert isinstance(table, QTableWidget)
            assert isinstance(investment_input, QLineEdit)
            assert isinstance(declared_expense_input, QLineEdit)
            assert isinstance(bank_total_label, QLabel)
            assert isinstance(declared_income_total_label, QLabel)
            assert isinstance(monthly_cost_label, QLabel)
            assert isinstance(result_label, QLabel)

            month_data = year_lookup.get(month_index, {})
            investment_value = safe_float(month_data.get("investment", 0.0))
            investment_input.blockSignals(True)
            investment_input.setText(format_number_text(investment_value))
            investment_input.blockSignals(False)

            income_labels = month_data.get("income_labels", [f"درآمد {idx}" for idx in range(1, 5)])
            income_values = month_data.get("income_values", [0.0, 0.0, 0.0, 0.0])
            declared_income_total = 0.0
            for idx, label_input in enumerate(income_label_inputs, start=1):
                value_input = income_value_inputs[idx - 1]
                assert isinstance(label_input, QLineEdit)
                assert isinstance(value_input, QLineEdit)
                label_text = str(income_labels[idx - 1] if idx - 1 < len(income_labels) else f"درآمد {idx}")
                value_amount = safe_float(income_values[idx - 1] if idx - 1 < len(income_values) else 0.0)
                declared_income_total += value_amount
                label_input.blockSignals(True)
                label_input.setText(label_text)
                label_input.blockSignals(False)
                value_input.blockSignals(True)
                value_input.setText(format_number_text(value_amount))
                value_input.blockSignals(False)

            declared_expense_value = safe_float(month_data.get("declared_expense", 0.0))
            declared_expense_input.blockSignals(True)
            declared_expense_input.setText(format_number_text(declared_expense_value))
            declared_expense_input.blockSignals(False)

            table.setRowCount(len(self.bank_accounts))
            table.clearSelection()
            bank_total = safe_float(month_data.get("bank_total", 0.0))
            for row_index, (_, account_row) in enumerate(self.bank_accounts.iterrows()):
                account_id = str(account_row["account_id"])
                account_name = str(account_row["account_name"])
                previous_year, previous_month = self.get_previous_period(year, month_index)
                current_amount = balance_lookup.get((year, month_index, account_id), 0.0)
                previous_amount = balance_lookup.get((previous_year, previous_month, account_id), 0.0)
                delta = current_amount - previous_amount

                name_item = QTableWidgetItem(account_name)
                id_item = QTableWidgetItem(account_id)
                previous_item = QTableWidgetItem(format_irt(previous_amount))
                delta_item = QTableWidgetItem(format_irt(delta))
                for item in [name_item, id_item, previous_item, delta_item]:
                    item.setTextAlignment(Qt.AlignCenter)
                if delta > 0:
                    delta_item.setForeground(QColor("#22c55e"))
                elif delta < 0:
                    delta_item.setForeground(QColor("#ef4444"))

                amount_input = QLineEdit()
                amount_input.setObjectName("MonthlyBalanceInput")
                amount_input.setText(format_integer_number_text(current_amount))
                amount_input.setPlaceholderText(f"مانده {month_name}")
                amount_input.setFixedHeight(20)
                amount_input.textEdited.connect(
                    lambda _text, widget=amount_input: self.format_integer_line_edit(widget)
                )
                amount_input.editingFinished.connect(
                    lambda m=month_index, aid=account_id, widget=amount_input: self.save_monthly_balance(m, aid, widget)
                )

                table.setItem(row_index, 0, name_item)
                table.setItem(row_index, 1, id_item)
                table.setCellWidget(row_index, 2, amount_input)
                table.setItem(row_index, 3, previous_item)
                table.setItem(row_index, 4, delta_item)

            final_value = safe_float(month_data.get("profit", 0.0))
            monthly_cost = safe_float(month_data.get("monthly_cost", 0.0))
            bank_total_label.setText(format_irt(bank_total))
            declared_income_total_label.setText(format_irt(declared_income_total))
            monthly_cost_label.setText(format_irt(monthly_cost))
            if monthly_cost > 0:
                monthly_cost_label.setStyleSheet(
                    "color:#ef4444; font-size:24px; font-weight:900; background:transparent;"
                )
            elif monthly_cost < 0:
                monthly_cost_label.setStyleSheet(
                    "color:#22c55e; font-size:24px; font-weight:900; background:transparent;"
                )
            else:
                monthly_cost_label.setStyleSheet(
                    "color:#ffffff; font-size:24px; font-weight:900; background:transparent;"
                )
            label_prefix = "سود" if final_value >= 0 else "هزینه"
            result_label.setText(f"{label_prefix} {month_name}: {format_irt(final_value)}")
            if final_value > 0:
                result_label.setStyleSheet(
                    "color:#22c55e; font-size:24px; font-weight:900; background:transparent;"
                )
            elif final_value < 0:
                result_label.setStyleSheet(
                    "color:#ef4444; font-size:24px; font-weight:900; background:transparent;"
                )
            else:
                result_label.setStyleSheet(
                    "color:#ffffff; font-size:24px; font-weight:900; background:transparent;"
                )

        has_accounts = not self.bank_accounts.empty
        self.edit_account_btn.setEnabled(has_accounts)
        self.delete_account_btn.setEnabled(has_accounts)

    def refresh_expense_funds_page(self) -> None:
        self.expense_funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        year = self.get_selected_expense_fund_year()
        year_rows = self.build_income_expense_year_data(year)
        year_lookup = {int(row["month_index"]): row for row in year_rows}

        for month_index, _month_name in enumerate(PERSIAN_MONTHS, start=1):
            month_widgets = self.expense_fund_month_widgets.get(month_index)
            if not month_widgets:
                continue
            funds_table = month_widgets["funds_table"]
            assert isinstance(funds_table, QTableWidget)

            month_data = year_lookup.get(month_index, {})
            fund_rows = month_data.get("fund_rows", [])
            funds_table.setRowCount(len(fund_rows))
            funds_table.clearSelection()
            for fund_row_index, fund_row in enumerate(fund_rows):
                fund_name_item = QTableWidgetItem(str(fund_row["fund_name"]))
                fund_id_item = QTableWidgetItem(str(fund_row["fund_id"]))
                allocation_item = QTableWidgetItem(format_irt(float(fund_row["allocation_amount"])))
                balance_item = QTableWidgetItem(format_irt(float(fund_row["current_balance"])))
                for item in [fund_name_item, fund_id_item, allocation_item, balance_item]:
                    item.setTextAlignment(Qt.AlignCenter)

                percent_input = QLineEdit()
                percent_input.setPlaceholderText("درصد")
                percent_input.setText(format_number_text(fund_row["allocation_percent"]))
                percent_input.textEdited.connect(
                    lambda _text, widget=percent_input: self.format_numeric_line_edit(widget)
                )
                percent_input.editingFinished.connect(
                    lambda m=month_index, fid=str(fund_row["fund_id"]), widget=percent_input: self.save_monthly_expense_fund_percent(m, fid, widget)
                )

                spent_input = QLineEdit()
                spent_input.setPlaceholderText("هزینه مصرف‌شده")
                spent_input.setText(format_number_text(fund_row["spent_amount"]))
                spent_input.textEdited.connect(
                    lambda _text, widget=spent_input: self.format_numeric_line_edit(widget)
                )

                confirm_btn = QPushButton("تایید")
                confirm_btn.setObjectName("ConfirmButton")
                confirm_btn.clicked.connect(
                    lambda _checked=False, m=month_index, fid=str(fund_row["fund_id"]), widget=spent_input: self.confirm_monthly_expense_fund_spent(m, fid, widget)
                )

                funds_table.setItem(fund_row_index, 0, fund_name_item)
                funds_table.setItem(fund_row_index, 1, fund_id_item)
                funds_table.setCellWidget(fund_row_index, 2, percent_input)
                funds_table.setItem(fund_row_index, 3, allocation_item)
                funds_table.setItem(fund_row_index, 4, balance_item)
                funds_table.setCellWidget(fund_row_index, 5, spent_input)
                funds_table.setCellWidget(fund_row_index, 6, confirm_btn)

        has_funds = not self.expense_funds.empty
        self.edit_fund_btn.setEnabled(has_funds)
        self.delete_fund_btn.setEnabled(has_funds)

    def _build_expense_funds_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)

        title = QLabel("صندوق هزینه‌ها")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.add_fund_btn = QPushButton("افزودن صندوق")
        self.add_fund_btn.setObjectName("PrimaryButton")
        self.add_fund_btn.clicked.connect(self.add_expense_fund)
        self.edit_fund_btn = QPushButton("ویرایش صندوق")
        self.edit_fund_btn.setObjectName("GhostButton")
        self.edit_fund_btn.clicked.connect(self.edit_expense_fund)
        self.delete_fund_btn = QPushButton("حذف صندوق")
        self.delete_fund_btn.setObjectName("GhostButton")
        self.delete_fund_btn.clicked.connect(self.delete_expense_fund)

        top_row.addStretch(1)
        top_row.addWidget(self.delete_fund_btn)
        top_row.addWidget(self.edit_fund_btn)
        top_row.addWidget(self.add_fund_btn)
        panel_layout.addLayout(top_row)

        helper = QLabel(
            "صندوق‌ها به سال خاصی وابسته نیستند. موجودی هر صندوق با درنظر گرفتن همه درآمدهای ماهانه ثبت‌شده در تمام سال‌ها محاسبه می‌شود و همه هزینه‌های ثبت‌شده هم به صورت تجمعی از آن کسر می‌شوند."
        )
        helper.setObjectName("TitleMuted")
        helper.setWordWrap(True)
        panel_layout.addWidget(helper)

        self.expense_fund_scope_label = QLabel("مبنای محاسبه: تمام ماه‌های ثبت‌شده در همه سال‌ها")
        self.expense_fund_scope_label.setObjectName("TitleMuted")
        panel_layout.addWidget(self.expense_fund_scope_label)

        self.expense_funds_table = QTableWidget()
        self.expense_funds_table.setColumnCount(7)
        self.expense_funds_table.setHorizontalHeaderLabels(
            ["صندوق", "آی‌دی", "درصد فعال", "جمع تخصیص", "موجودی جاری", "هزینه مصرف‌شده جدید", "تایید"]
        )
        self.expense_funds_table.verticalHeader().setVisible(False)
        self.expense_funds_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.expense_funds_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.expense_funds_table.setSelectionMode(QTableWidget.SingleSelection)
        self.expense_funds_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.expense_funds_table.setMinimumHeight(420)
        panel_layout.addWidget(self.expense_funds_table)

        layout.addWidget(panel)
        return page

    def get_current_expense_fund_period(self) -> tuple[int, int]:
        monthly_funds = self.storage.load_monthly_expense_funds()
        all_periods: list[tuple[int, int]] = []
        for _, row in monthly_funds.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            if year > 0 and 1 <= month <= 12:
                all_periods.append((year, month))

        self_declarations = self.storage.load_monthly_self_declaration()
        for _, row in self_declarations.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            income_total = sum(
                safe_float(row.get(f"income_value_{idx}", 0.0)) for idx in range(1, 5)
            )
            if year > 0 and 1 <= month <= 12 and income_total != 0:
                all_periods.append((year, month))

        if all_periods:
            return max(all_periods)
        return current_jalali_year(), current_jalali_month()

    def build_expense_fund_summary_rows(self) -> list[dict[str, object]]:
        funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        monthly_funds = self.storage.load_monthly_expense_funds()
        self_declarations = self.storage.load_monthly_self_declaration()

        declared_income_lookup: dict[tuple[int, int], float] = {}
        periods: set[tuple[int, int]] = set()
        for _, row in self_declarations.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            if year <= 0 or not 1 <= month <= 12:
                continue
            periods.add((year, month))
            declared_income_lookup[(year, month)] = sum(
                safe_float(row.get(f"income_value_{idx}", 0.0)) for idx in range(1, 5)
            )

        fund_lookup: dict[tuple[int, int, str], dict[str, float]] = {}
        for _, row in monthly_funds.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            fund_id = str(row.get("fund_id", ""))
            if year <= 0 or not 1 <= month <= 12:
                continue
            periods.add((year, month))
            fund_lookup[(year, month, fund_id)] = {
                "allocation_percent": safe_float(row.get("allocation_percent", 0.0)),
                "spent_amount_irt": safe_float(row.get("spent_amount_irt", 0.0)),
            }

        sorted_periods = sorted(periods)
        latest_period = sorted_periods[-1] if sorted_periods else self.get_current_expense_fund_period()
        running_balances: dict[str, float] = {
            str(row["fund_id"]): 0.0 for _, row in funds.iterrows()
        }
        total_allocations: dict[str, float] = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}
        total_spent: dict[str, float] = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}
        latest_percent: dict[str, float] = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}
        latest_spent_input: dict[str, float] = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}

        for year, month in sorted_periods:
            declared_income_total = declared_income_lookup.get((year, month), 0.0)
            for _, fund in funds.iterrows():
                fund_id = str(fund["fund_id"])
                fund_data = fund_lookup.get((year, month, fund_id), {})
                allocation_percent = safe_float(fund_data.get("allocation_percent", 0.0))
                spent_amount = safe_float(fund_data.get("spent_amount_irt", 0.0))
                allocation_amount = declared_income_total * (allocation_percent / 100.0)

                total_allocations[fund_id] += allocation_amount
                total_spent[fund_id] += spent_amount
                running_balances[fund_id] += allocation_amount - spent_amount

                if (year, month) == latest_period:
                    latest_percent[fund_id] = allocation_percent
                    latest_spent_input[fund_id] = spent_amount

        rows: list[dict[str, object]] = []
        for _, fund in funds.iterrows():
            fund_id = str(fund["fund_id"])
            rows.append(
                {
                    "fund_id": fund_id,
                    "fund_name": str(fund["fund_name"]),
                    "allocation_percent": latest_percent.get(fund_id, 0.0),
                    "allocation_amount": total_allocations.get(fund_id, 0.0),
                    "spent_amount": latest_spent_input.get(fund_id, 0.0),
                    "current_balance": running_balances.get(fund_id, 0.0),
                    "latest_period": latest_period,
                    "total_spent": total_spent.get(fund_id, 0.0),
                }
            )
        return rows

    def save_monthly_expense_fund_percent(self, month_index: int, fund_id: str, widget: QLineEdit) -> None:
        self.format_numeric_line_edit(widget)
        percent = max(0.0, safe_float(widget.text()))
        year, active_month = self.get_current_expense_fund_period()
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_spent = 0.0
        if not monthly_funds.empty:
            year_values = pd.to_numeric(monthly_funds["year"], errors="coerce").fillna(0).astype(int)
            month_values = pd.to_numeric(monthly_funds["month_index"], errors="coerce").fillna(0).astype(int)
            match = monthly_funds[
                (year_values == int(year))
                & (month_values == int(active_month))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty:
                current_spent = safe_float(match.iloc[0]["spent_amount_irt"])
        self.storage.set_monthly_expense_fund(
            year,
            active_month,
            fund_id,
            percent,
            current_spent,
        )
        self.refresh_expense_funds_page()

    def confirm_monthly_expense_fund_spent(
        self,
        month_index: int,
        fund_id: str,
        widget: QLineEdit,
        percent_widget: QLineEdit | None = None,
    ) -> None:
        self.format_integer_line_edit(widget)
        spent_amount = max(0.0, safe_float(widget.text()))
        year, active_month = self.get_current_expense_fund_period()
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_percent = max(0.0, safe_float(percent_widget.text())) if percent_widget else 0.0
        if not monthly_funds.empty:
            year_values = pd.to_numeric(monthly_funds["year"], errors="coerce").fillna(0).astype(int)
            month_values = pd.to_numeric(monthly_funds["month_index"], errors="coerce").fillna(0).astype(int)
            match = monthly_funds[
                (year_values == int(year))
                & (month_values == int(active_month))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty and percent_widget is None:
                current_percent = safe_float(match.iloc[0]["allocation_percent"])
        self.storage.set_monthly_expense_fund(
            year,
            active_month,
            fund_id,
            current_percent,
            spent_amount,
        )
        self.refresh_expense_funds_page()

    def refresh_expense_funds_page(self) -> None:
        self.expense_funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)

        table = getattr(self, "expense_funds_table", None)
        if not isinstance(table, QTableWidget):
            return

        fund_rows = self.build_expense_fund_summary_rows()
        table.setRowCount(len(fund_rows))
        table.clearSelection()

        latest_period = self.get_current_expense_fund_period()
        if hasattr(self, "expense_fund_scope_label"):
            self.expense_fund_scope_label.setText(
                f"مبنای محاسبه: تمام ماه‌های ثبت‌شده در همه سال‌ها - آخرین دوره ویرایش: {PERSIAN_MONTHS[latest_period[1] - 1]} {latest_period[0]}"
            )

        for fund_row_index, fund_row in enumerate(fund_rows):
            fund_name_item = QTableWidgetItem(str(fund_row["fund_name"]))
            fund_id_item = QTableWidgetItem(str(fund_row["fund_id"]))
            allocation_item = QTableWidgetItem(format_irt(float(fund_row["allocation_amount"])))
            balance_item = QTableWidgetItem(format_irt(float(fund_row["current_balance"])))
            for item in [fund_name_item, fund_id_item, allocation_item, balance_item]:
                item.setTextAlignment(Qt.AlignCenter)

            percent_input = QLineEdit()
            percent_input.setPlaceholderText("درصد")
            percent_input.setText(format_number_text(fund_row["allocation_percent"]))
            percent_input.textEdited.connect(
                lambda _text, widget=percent_input: self.format_numeric_line_edit(widget)
            )
            percent_input.editingFinished.connect(
                lambda _m=latest_period[1], fid=str(fund_row["fund_id"]), widget=percent_input: self.save_monthly_expense_fund_percent(_m, fid, widget)
            )

            spent_input = QLineEdit()
            spent_input.setPlaceholderText("هزینه مصرف‌شده")
            spent_input.setText(format_integer_number_text(fund_row["spent_amount"]))
            spent_input.textEdited.connect(
                lambda _text, widget=spent_input: self.format_integer_line_edit(widget)
            )

            confirm_btn = QPushButton("تایید")
            confirm_btn.setObjectName("ConfirmButton")
            confirm_btn.clicked.connect(
                lambda _checked=False, _m=latest_period[1], fid=str(fund_row["fund_id"]), widget=spent_input: self.confirm_monthly_expense_fund_spent(_m, fid, widget)
            )

            table.setItem(fund_row_index, 0, fund_name_item)
            table.setItem(fund_row_index, 1, fund_id_item)
            table.setCellWidget(fund_row_index, 2, percent_input)
            table.setItem(fund_row_index, 3, allocation_item)
            table.setItem(fund_row_index, 4, balance_item)
            table.setCellWidget(fund_row_index, 5, spent_input)
            table.setCellWidget(fund_row_index, 6, confirm_btn)

        has_funds = not self.expense_funds.empty
        self.edit_fund_btn.setEnabled(has_funds)
        self.delete_fund_btn.setEnabled(has_funds)

    def _build_expense_funds_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)

        title = QLabel("صندوق هزینه‌ها")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.add_fund_btn = QPushButton("افزودن صندوق")
        self.add_fund_btn.setObjectName("PrimaryButton")
        self.add_fund_btn.clicked.connect(self.add_expense_fund)
        self.edit_fund_btn = QPushButton("ویرایش صندوق")
        self.edit_fund_btn.setObjectName("GhostButton")
        self.edit_fund_btn.clicked.connect(self.edit_expense_fund)
        self.delete_fund_btn = QPushButton("حذف صندوق")
        self.delete_fund_btn.setObjectName("GhostButton")
        self.delete_fund_btn.clicked.connect(self.delete_expense_fund)

        top_row.addStretch(1)
        top_row.addWidget(self.delete_fund_btn)
        top_row.addWidget(self.edit_fund_btn)
        top_row.addWidget(self.add_fund_btn)
        panel_layout.addLayout(top_row)

        helper = QLabel(
            "در این بخش سال و تاریخ از رابط کاربری حذف شده‌اند. درصد تخصیص و هزینه مصرف‌شده برای ماه جاری شمسی ثبت می‌شود و موجودی صندوق‌ها به صورت تجمعی محاسبه می‌شود."
        )
        helper.setObjectName("TitleMuted")
        helper.setWordWrap(True)
        panel_layout.addWidget(helper)

        current_year, current_month = self.get_current_expense_fund_period()
        current_period = QLabel(
            f"دوره فعال صندوق‌ها: {PERSIAN_MONTHS[current_month - 1]} {current_year}"
        )
        current_period.setObjectName("TitleMuted")
        panel_layout.addWidget(current_period)

        self.expense_funds_table = QTableWidget()
        self.expense_funds_table.setColumnCount(7)
        self.expense_funds_table.setHorizontalHeaderLabels(
            ["صندوق", "آی‌دی", "درصد", "تخصیص این ماه", "موجودی جاری", "هزینه مصرف‌شده", "تایید"]
        )
        self.expense_funds_table.verticalHeader().setVisible(False)
        self.expense_funds_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.expense_funds_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.expense_funds_table.setSelectionMode(QTableWidget.SingleSelection)
        self.expense_funds_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.expense_funds_table.setMinimumHeight(420)
        panel_layout.addWidget(self.expense_funds_table)

        layout.addWidget(panel)
        return page

    def get_current_expense_fund_period(self) -> tuple[int, int]:
        self_declarations = self.storage.load_monthly_self_declaration()
        populated_income_periods: list[tuple[int, int]] = []
        for _, row in self_declarations.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            income_total = sum(
                safe_float(row.get(f"income_value_{idx}", 0.0)) for idx in range(1, 5)
            )
            if year > 0 and 1 <= month <= 12 and income_total != 0:
                populated_income_periods.append((year, month))

        monthly_funds = self.storage.load_monthly_expense_funds()
        populated_fund_periods: list[tuple[int, int]] = []
        for _, row in monthly_funds.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            if year > 0 and 1 <= month <= 12:
                populated_fund_periods.append((year, month))

        candidate_periods = populated_income_periods + populated_fund_periods
        if candidate_periods:
            return max(candidate_periods)

        return current_jalali_year(), current_jalali_month()

    def build_expense_fund_summary_rows(self) -> list[dict[str, object]]:
        funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        monthly_funds = self.storage.load_monthly_expense_funds()
        self_declarations = self.storage.load_monthly_self_declaration()
        current_year, current_month = self.get_current_expense_fund_period()

        declared_income_lookup: dict[tuple[int, int], float] = {}
        for _, row in self_declarations.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            declared_income_lookup[(year, month)] = sum(
                safe_float(row.get(f"income_value_{idx}", 0.0)) for idx in range(1, 5)
            )
        latest_declared_income_total = 0.0
        if declared_income_lookup:
            latest_declared_income_total = declared_income_lookup[max(declared_income_lookup)]

        fund_lookup: dict[tuple[int, int, str], dict[str, float]] = {}
        periods: set[tuple[int, int]] = {(current_year, current_month)}
        for _, row in monthly_funds.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            fund_id = str(row.get("fund_id", ""))
            periods.add((year, month))
            fund_lookup[(year, month, fund_id)] = {
                "allocation_percent": safe_float(row.get("allocation_percent", 0.0)),
                "spent_amount_irt": safe_float(row.get("spent_amount_irt", 0.0)),
            }

        sorted_periods = sorted(periods)
        running_balances = {
            str(row["fund_id"]): 0.0 for _, row in funds.iterrows()
        }
        current_rows: dict[str, dict[str, object]] = {}

        for year, month in sorted_periods:
            declared_income_total = declared_income_lookup.get((year, month), latest_declared_income_total)
            for _, fund in funds.iterrows():
                fund_id = str(fund["fund_id"])
                fund_name = str(fund["fund_name"])
                fund_data = fund_lookup.get((year, month, fund_id), {})
                allocation_percent = safe_float(fund_data.get("allocation_percent", 0.0))
                spent_amount = safe_float(fund_data.get("spent_amount_irt", 0.0))
                allocation_amount = declared_income_total * (allocation_percent / 100.0)
                running_balances[fund_id] = running_balances.get(fund_id, 0.0) + allocation_amount - spent_amount

                if (year, month) == (current_year, current_month):
                    current_rows[fund_id] = {
                        "fund_id": fund_id,
                        "fund_name": fund_name,
                        "allocation_percent": allocation_percent,
                        "allocation_amount": allocation_amount,
                        "spent_amount": spent_amount,
                        "current_balance": running_balances[fund_id],
                    }

        rows: list[dict[str, object]] = []
        for _, fund in funds.iterrows():
            fund_id = str(fund["fund_id"])
            row = current_rows.get(
                fund_id,
                {
                    "fund_id": fund_id,
                    "fund_name": str(fund["fund_name"]),
                    "allocation_percent": 0.0,
                    "allocation_amount": 0.0,
                    "spent_amount": 0.0,
                    "current_balance": running_balances.get(fund_id, 0.0),
                },
            )
            rows.append(row)
        return rows

    def get_selected_expense_fund_id(self) -> str | None:
        table = getattr(self, "expense_funds_table", None)
        if not isinstance(table, QTableWidget):
            return None
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 1)
        return item.text() if item else None

    def add_expense_fund(self) -> None:
        name, accepted = QInputDialog.getText(self, "افزودن صندوق", "نام صندوق هزینه:")
        if not accepted or not name.strip():
            return
        self.storage.add_expense_fund(name.strip())
        self.refresh_expense_funds_page()
        self.show_info("صندوق هزینه جدید اضافه شد.")

    def edit_expense_fund(self) -> None:
        fund_id = self.get_selected_expense_fund_id()
        if not fund_id:
            self.show_error("ابتدا یک صندوق را از جدول انتخاب کنید.")
            return
        funds = self.storage.load_expense_funds()
        match = funds[funds["fund_id"].astype(str) == str(fund_id)]
        if match.empty:
            self.show_error("صندوق انتخاب‌شده پیدا نشد.")
            return
        current_name = str(match.iloc[0]["fund_name"])
        name, accepted = QInputDialog.getText(
            self, "ویرایش صندوق", "نام جدید صندوق:", text=current_name
        )
        if not accepted or not name.strip():
            return
        self.storage.update_expense_fund(fund_id, name.strip())
        self.refresh_expense_funds_page()
        self.show_info("نام صندوق ویرایش شد.")

    def delete_expense_fund(self) -> None:
        fund_id = self.get_selected_expense_fund_id()
        if not fund_id:
            self.show_error("ابتدا یک صندوق را از جدول انتخاب کنید.")
            return
        result = QMessageBox.question(
            self,
            "حذف صندوق",
            "این صندوق و تمام داده‌های ثبت‌شده آن حذف شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if result != QMessageBox.Yes:
            return
        self.storage.delete_expense_fund(fund_id)
        self.refresh_expense_funds_page()
        self.show_info("صندوق حذف شد.")

    def save_monthly_expense_fund_percent(self, month_index: int, fund_id: str, widget: QLineEdit) -> None:
        self.format_numeric_line_edit(widget)
        percent = max(0.0, safe_float(widget.text()))
        year, active_month = self.get_current_expense_fund_period()
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_spent = 0.0
        if not monthly_funds.empty:
            year_values = pd.to_numeric(monthly_funds["year"], errors="coerce").fillna(0).astype(int)
            month_values = pd.to_numeric(monthly_funds["month_index"], errors="coerce").fillna(0).astype(int)
            match = monthly_funds[
                (year_values == int(year))
                & (month_values == int(active_month))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty:
                current_spent = safe_float(match.iloc[0]["spent_amount_irt"])
        self.storage.set_monthly_expense_fund(
            year,
            active_month,
            fund_id,
            percent,
            current_spent,
        )
        self.refresh_expense_funds_page()

    def confirm_monthly_expense_fund_spent(self, month_index: int, fund_id: str, widget: QLineEdit) -> None:
        self.format_numeric_line_edit(widget)
        spent_amount = max(0.0, safe_float(widget.text()))
        year, active_month = self.get_current_expense_fund_period()
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_percent = 0.0
        if not monthly_funds.empty:
            match = monthly_funds[
                (monthly_funds["year"].astype(str) == str(year))
                & (monthly_funds["month_index"].astype(str) == str(active_month))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty:
                current_percent = safe_float(match.iloc[0]["allocation_percent"])
        self.storage.set_monthly_expense_fund(
            year,
            active_month,
            fund_id,
            current_percent,
            spent_amount,
        )
        self.refresh_expense_funds_page()

    def refresh_expense_funds_page(self) -> None:
        self.expense_funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)

        table = getattr(self, "expense_funds_table", None)
        if not isinstance(table, QTableWidget):
            return

        fund_rows = self.build_expense_fund_summary_rows()
        table.setRowCount(len(fund_rows))
        table.clearSelection()

        current_year, current_month = self.get_current_expense_fund_period()

        for fund_row_index, fund_row in enumerate(fund_rows):
            fund_name_item = QTableWidgetItem(str(fund_row["fund_name"]))
            fund_id_item = QTableWidgetItem(str(fund_row["fund_id"]))
            allocation_item = QTableWidgetItem(format_irt(float(fund_row["allocation_amount"])))
            balance_item = QTableWidgetItem(format_irt(float(fund_row["current_balance"])))
            for item in [fund_name_item, fund_id_item, allocation_item, balance_item]:
                item.setTextAlignment(Qt.AlignCenter)

            percent_input = QLineEdit()
            percent_input.setPlaceholderText("درصد")
            percent_input.setText(format_number_text(fund_row["allocation_percent"]))
            percent_input.textEdited.connect(
                lambda _text, widget=percent_input: self.format_numeric_line_edit(widget)
            )
            percent_input.editingFinished.connect(
                lambda m=current_month, fid=str(fund_row["fund_id"]), widget=percent_input: self.save_monthly_expense_fund_percent(m, fid, widget)
            )

            spent_input = QLineEdit()
            spent_input.setPlaceholderText("هزینه مصرف‌شده")
            spent_input.setText(format_integer_number_text(fund_row["spent_amount"]))
            spent_input.textEdited.connect(
                lambda _text, widget=spent_input: self.format_integer_line_edit(widget)
            )

            confirm_btn = QPushButton("تایید")
            confirm_btn.setObjectName("ConfirmButton")
            confirm_btn.clicked.connect(
                lambda _checked=False, m=current_month, fid=str(fund_row["fund_id"]), widget=spent_input: self.confirm_monthly_expense_fund_spent(m, fid, widget)
            )

            table.setItem(fund_row_index, 0, fund_name_item)
            table.setItem(fund_row_index, 1, fund_id_item)
            table.setCellWidget(fund_row_index, 2, percent_input)
            table.setItem(fund_row_index, 3, allocation_item)
            table.setItem(fund_row_index, 4, balance_item)
            table.setCellWidget(fund_row_index, 5, spent_input)
            table.setCellWidget(fund_row_index, 6, confirm_btn)

        has_funds = not self.expense_funds.empty
        self.edit_fund_btn.setEnabled(has_funds)
        self.delete_fund_btn.setEnabled(has_funds)

    def _build_expense_funds_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)

        title = QLabel("صندوق هزینه‌ها")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.add_fund_btn = QPushButton("افزودن صندوق")
        self.add_fund_btn.setObjectName("PrimaryButton")
        self.add_fund_btn.clicked.connect(self.add_expense_fund)
        self.edit_fund_btn = QPushButton("ویرایش صندوق")
        self.edit_fund_btn.setObjectName("GhostButton")
        self.edit_fund_btn.clicked.connect(self.edit_expense_fund)
        self.delete_fund_btn = QPushButton("حذف صندوق")
        self.delete_fund_btn.setObjectName("GhostButton")
        self.delete_fund_btn.clicked.connect(self.delete_expense_fund)

        top_row.addStretch(1)
        top_row.addWidget(self.delete_fund_btn)
        top_row.addWidget(self.edit_fund_btn)
        top_row.addWidget(self.add_fund_btn)
        panel_layout.addLayout(top_row)

        helper = QLabel(
            "صندوق‌ها به سال خاصی وابسته نیستند. موجودی هر صندوق با درنظر گرفتن همه درآمدهای ماهانه ثبت‌شده در تمام سال‌ها محاسبه می‌شود و همه هزینه‌های ثبت‌شده هم به صورت تجمعی از آن کسر می‌شوند."
        )
        helper.setObjectName("TitleMuted")
        helper.setWordWrap(True)
        panel_layout.addWidget(helper)

        self.expense_fund_scope_label = QLabel("مبنای محاسبه: تمام ماه‌های ثبت‌شده در همه سال‌ها")
        self.expense_fund_scope_label.setObjectName("TitleMuted")
        panel_layout.addWidget(self.expense_fund_scope_label)

        self.expense_funds_table = QTableWidget()
        self.expense_funds_table.setColumnCount(7)
        self.expense_funds_table.setHorizontalHeaderLabels(
            ["صندوق", "آی‌دی", "درصد فعال", "جمع تخصیص", "موجودی جاری", "هزینه مصرف‌شده جدید", "تایید"]
        )
        self.expense_funds_table.verticalHeader().setVisible(False)
        self.expense_funds_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.expense_funds_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.expense_funds_table.setSelectionMode(QTableWidget.SingleSelection)
        self.expense_funds_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.expense_funds_table.setMinimumHeight(420)
        panel_layout.addWidget(self.expense_funds_table)

        layout.addWidget(panel)
        return page

    def get_current_expense_fund_period(self) -> tuple[int, int]:
        all_periods: list[tuple[int, int]] = []

        monthly_funds = self.storage.load_monthly_expense_funds()
        for _, row in monthly_funds.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            if year > 0 and 1 <= month <= 12:
                all_periods.append((year, month))

        self_declarations = self.storage.load_monthly_self_declaration()
        for _, row in self_declarations.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            income_total = sum(
                safe_float(row.get(f"income_value_{idx}", 0.0)) for idx in range(1, 5)
            )
            if year > 0 and 1 <= month <= 12 and income_total != 0:
                all_periods.append((year, month))

        if all_periods:
            return max(all_periods)
        return current_jalali_year(), current_jalali_month()

    def build_expense_fund_summary_rows(self) -> list[dict[str, object]]:
        funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)
        monthly_funds = self.storage.load_monthly_expense_funds()
        self_declarations = self.storage.load_monthly_self_declaration()

        declared_income_lookup: dict[tuple[int, int], float] = {}
        periods: set[tuple[int, int]] = set()
        for _, row in self_declarations.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            if year <= 0 or not 1 <= month <= 12:
                continue
            periods.add((year, month))
            declared_income_lookup[(year, month)] = sum(
                safe_float(row.get(f"income_value_{idx}", 0.0)) for idx in range(1, 5)
            )

        fund_lookup: dict[tuple[int, int, str], dict[str, float]] = {}
        for _, row in monthly_funds.iterrows():
            year = int(safe_float(row.get("year", 0)))
            month = int(safe_float(row.get("month_index", 0)))
            fund_id = str(row.get("fund_id", ""))
            if year <= 0 or not 1 <= month <= 12:
                continue
            periods.add((year, month))
            fund_lookup[(year, month, fund_id)] = {
                "allocation_percent": safe_float(row.get("allocation_percent", 0.0)),
                "spent_amount_irt": safe_float(row.get("spent_amount_irt", 0.0)),
            }

        sorted_periods = sorted(periods)
        latest_period = sorted_periods[-1] if sorted_periods else self.get_current_expense_fund_period()
        total_income_all_periods = sum(declared_income_lookup.values())
        total_spent_all_periods = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}
        latest_percent = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}
        latest_spent_input = {str(row["fund_id"]): 0.0 for _, row in funds.iterrows()}
        latest_fund_period = {str(row["fund_id"]): (0, 0) for _, row in funds.iterrows()}

        for year, month in sorted_periods:
            for _, fund in funds.iterrows():
                fund_id = str(fund["fund_id"])
                fund_data = fund_lookup.get((year, month, fund_id), {})
                allocation_percent = safe_float(fund_data.get("allocation_percent", 0.0))
                spent_amount = safe_float(fund_data.get("spent_amount_irt", 0.0))
                total_spent_all_periods[fund_id] += spent_amount
                if fund_data and (year, month) >= latest_fund_period.get(fund_id, (0, 0)):
                    latest_fund_period[fund_id] = (year, month)
                    latest_percent[fund_id] = allocation_percent
                    latest_spent_input[fund_id] = spent_amount

        return [
            {
                "fund_id": str(fund["fund_id"]),
                "fund_name": str(fund["fund_name"]),
                "allocation_percent": latest_percent.get(str(fund["fund_id"]), 0.0),
                "allocation_amount": total_income_all_periods * (latest_percent.get(str(fund["fund_id"]), 0.0) / 100.0),
                "spent_amount": latest_spent_input.get(str(fund["fund_id"]), 0.0),
                "current_balance": (total_income_all_periods * (latest_percent.get(str(fund["fund_id"]), 0.0) / 100.0)) - total_spent_all_periods.get(str(fund["fund_id"]), 0.0),
            }
            for _, fund in funds.iterrows()
        ]

    def save_monthly_expense_fund_percent(self, month_index: int, fund_id: str, widget: QLineEdit) -> None:
        self.format_numeric_line_edit(widget)
        percent = max(0.0, safe_float(widget.text()))
        year, active_month = self.get_current_expense_fund_period()
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_spent = 0.0
        if not monthly_funds.empty:
            year_values = pd.to_numeric(monthly_funds["year"], errors="coerce").fillna(0).astype(int)
            month_values = pd.to_numeric(monthly_funds["month_index"], errors="coerce").fillna(0).astype(int)
            match = monthly_funds[
                (year_values == int(year))
                & (month_values == int(active_month))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty:
                current_spent = safe_float(match.iloc[0]["spent_amount_irt"])
        self.storage.set_monthly_expense_fund(
            year,
            active_month,
            fund_id,
            percent,
            current_spent,
        )
        self.refresh_expense_funds_page()

    def confirm_monthly_expense_fund_spent(
        self,
        month_index: int,
        fund_id: str,
        widget: QLineEdit,
        percent_widget: QLineEdit | None = None,
    ) -> None:
        self.format_integer_line_edit(widget)
        spent_amount = max(0.0, safe_float(widget.text()))
        year, active_month = self.get_current_expense_fund_period()
        monthly_funds = self.storage.load_monthly_expense_funds()
        current_percent = max(0.0, safe_float(percent_widget.text())) if percent_widget else 0.0
        if not monthly_funds.empty:
            year_values = pd.to_numeric(monthly_funds["year"], errors="coerce").fillna(0).astype(int)
            month_values = pd.to_numeric(monthly_funds["month_index"], errors="coerce").fillna(0).astype(int)
            match = monthly_funds[
                (year_values == int(year))
                & (month_values == int(active_month))
                & (monthly_funds["fund_id"].astype(str) == str(fund_id))
            ]
            if not match.empty and percent_widget is None:
                current_percent = safe_float(match.iloc[0]["allocation_percent"])
        self.storage.set_monthly_expense_fund(
            year,
            active_month,
            fund_id,
            current_percent,
            spent_amount,
        )
        self.refresh_expense_funds_page()

    def refresh_expense_funds_page(self) -> None:
        self.expense_funds = self.storage.load_expense_funds().sort_values(
            "created_at", ascending=True, kind="mergesort"
        ).reset_index(drop=True)

        table = getattr(self, "expense_funds_table", None)
        if not isinstance(table, QTableWidget):
            return

        fund_rows = self.build_expense_fund_summary_rows()
        table.setRowCount(len(fund_rows))
        table.clearSelection()

        latest_period = self.get_current_expense_fund_period()
        if hasattr(self, "expense_fund_scope_label"):
            self.expense_fund_scope_label.setText(
                f"مبنای محاسبه: تمام ماه‌های ثبت‌شده در همه سال‌ها - آخرین دوره ویرایش: {PERSIAN_MONTHS[latest_period[1] - 1]} {latest_period[0]}"
            )

        for fund_row_index, fund_row in enumerate(fund_rows):
            fund_name_item = QTableWidgetItem(str(fund_row["fund_name"]))
            fund_id_item = QTableWidgetItem(str(fund_row["fund_id"]))
            allocation_item = QTableWidgetItem(format_irt(float(fund_row["allocation_amount"])))
            balance_item = QTableWidgetItem(format_irt(float(fund_row["current_balance"])))
            for item in [fund_name_item, fund_id_item, allocation_item, balance_item]:
                item.setTextAlignment(Qt.AlignCenter)

            percent_input = QLineEdit()
            percent_input.setPlaceholderText("درصد")
            percent_input.setText(format_number_text(fund_row["allocation_percent"]))
            percent_input.textEdited.connect(
                lambda _text, widget=percent_input: self.format_numeric_line_edit(widget)
            )
            percent_input.returnPressed.connect(
                lambda fid=str(fund_row["fund_id"]), widget=percent_input: self.save_monthly_expense_fund_percent(latest_period[1], fid, widget)
            )
            percent_input.editingFinished.connect(
                lambda fid=str(fund_row["fund_id"]), widget=percent_input: self.save_monthly_expense_fund_percent(latest_period[1], fid, widget)
            )

            spent_input = QLineEdit()
            spent_input.setPlaceholderText("هزینه مصرف‌شده")
            spent_input.setText(format_integer_number_text(fund_row["spent_amount"]))
            spent_input.textEdited.connect(
                lambda _text, widget=spent_input: self.format_integer_line_edit(widget)
            )

            confirm_btn = QPushButton("تایید")
            confirm_btn.setObjectName("ConfirmButton")
            confirm_btn.clicked.connect(
                lambda _checked=False, fid=str(fund_row["fund_id"]), spent_widget=spent_input, percent_widget=percent_input: self.confirm_monthly_expense_fund_spent(latest_period[1], fid, spent_widget, percent_widget)
            )

            table.setItem(fund_row_index, 0, fund_name_item)
            table.setItem(fund_row_index, 1, fund_id_item)
            table.setCellWidget(fund_row_index, 2, percent_input)
            table.setItem(fund_row_index, 3, allocation_item)
            table.setItem(fund_row_index, 4, balance_item)
            table.setCellWidget(fund_row_index, 5, spent_input)
            table.setCellWidget(fund_row_index, 6, confirm_btn)

        has_funds = not self.expense_funds.empty
        self.edit_fund_btn.setEnabled(has_funds)
        self.delete_fund_btn.setEnabled(has_funds)

    def _build_investment_basket_page(self) -> QWidget:
        page, layout = self._page_wrapper()

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 18, 22, 18)
        panel_layout.setSpacing(14)

        title = QLabel("سبدسرمایه")
        title.setObjectName("SectionTitle")
        panel_layout.addWidget(title)

        helper = QLabel(
            "در این بخش کل سبد دارایی شما از روی باکس‌های سرمایه محاسبه می‌شود. جمع درصدهای مجاز باید به 100 درصد برسد و اختلاف هر باکس با درصد هدف، با رنگ وضعیت مشخص می‌شود."
        )
        helper.setObjectName("TitleMuted")
        helper.setWordWrap(True)
        panel_layout.addWidget(helper)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.basket_total_asset_label = QLabel("کل دارایی: 0 تومان")
        self.basket_total_asset_label.setObjectName("SectionTitle")
        self.basket_unallocated_label = QLabel("میزان درصد تخصیص نیافته: 100.00%")
        self.basket_unallocated_label.setObjectName("TitleMuted")
        tolerance_label = QLabel("درصد حد تلورانس")
        tolerance_label.setObjectName("TitleMuted")
        self.basket_tolerance_input = QLineEdit()
        self.basket_tolerance_input.setFixedWidth(90)
        self.basket_tolerance_input.setText(
            format_number_text(self.investment_basket_settings.get("tolerance_percent", "5"))
        )
        self.basket_tolerance_input.textEdited.connect(
            lambda _text: self.format_numeric_line_edit(self.basket_tolerance_input)
        )
        self.basket_tolerance_input.editingFinished.connect(self.save_investment_basket_tolerance)

        self.add_basket_btn = QPushButton("افزودن باکس")
        self.add_basket_btn.setObjectName("PrimaryButton")
        self.add_basket_btn.clicked.connect(self.add_investment_basket)
        self.edit_basket_btn = QPushButton("ویرایش نام")
        self.edit_basket_btn.setObjectName("GhostButton")
        self.edit_basket_btn.clicked.connect(self.edit_investment_basket)
        self.delete_basket_btn = QPushButton("حذف باکس")
        self.delete_basket_btn.setObjectName("GhostButton")
        self.delete_basket_btn.clicked.connect(self.delete_investment_basket)

        top_row.addWidget(self.basket_total_asset_label)
        top_row.addWidget(self.basket_unallocated_label)
        top_row.addStretch(1)
        top_row.addWidget(tolerance_label)
        top_row.addWidget(self.basket_tolerance_input)
        top_row.addWidget(self.delete_basket_btn)
        top_row.addWidget(self.edit_basket_btn)
        top_row.addWidget(self.add_basket_btn)
        panel_layout.addLayout(top_row)

        self.investment_basket_table = QTableWidget()
        self.investment_basket_table.setColumnCount(7)
        self.investment_basket_table.setHorizontalHeaderLabels(
            ["باکس", "ارزش دارایی", "درصد مجاز", "درصد فعلی", "وضعیت", "منبع", "آی‌دی"]
        )
        self.investment_basket_table.verticalHeader().setVisible(False)
        self.investment_basket_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.investment_basket_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.investment_basket_table.setSelectionMode(QTableWidget.SingleSelection)
        self.investment_basket_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.investment_basket_table.setColumnHidden(6, True)
        self.investment_basket_table.setMinimumHeight(420)
        self.investment_basket_pie = PieChartWidget()
        self.investment_basket_pie.setMinimumHeight(280)
        panel_layout.addWidget(self.investment_basket_pie)
        panel_layout.addWidget(self.investment_basket_table)

        layout.addWidget(panel)
        return page

    def get_selected_investment_basket_id(self) -> str | None:
        table = getattr(self, "investment_basket_table", None)
        if not isinstance(table, QTableWidget):
            return None
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 6)
        return item.text() if item else None

    def get_latest_bank_balance_total(self) -> float:
        balances = self.storage.load_monthly_balances()
        if balances.empty:
            return 0.0
        normalized = balances.copy()
        normalized["year"] = normalized["year"].apply(lambda value: int(safe_float(value, 0)))
        normalized["month_index"] = normalized["month_index"].apply(lambda value: int(safe_float(value, 0)))
        normalized["amount_irt"] = normalized["amount_irt"].apply(lambda value: safe_float(value, 0.0))
        normalized = normalized[
            (normalized["year"] > 0)
            & (normalized["month_index"] >= 1)
            & (normalized["month_index"] <= 12)
        ]
        if normalized.empty:
            return 0.0
        period_totals = normalized.groupby(["year", "month_index"], as_index=False)["amount_irt"].sum()
        entered_periods = period_totals[period_totals["amount_irt"].abs() > 0]
        source = entered_periods if not entered_periods.empty else period_totals
        latest_period = source.sort_values(["year", "month_index"], ascending=[False, False]).iloc[0]
        latest_rows = normalized[
            (normalized["year"] == int(latest_period["year"]))
            & (normalized["month_index"] == int(latest_period["month_index"]))
        ]
        return float(latest_rows["amount_irt"].sum())

    def get_current_crypto_asset_total(self) -> float:
        trades = self.storage.load_trades()
        if trades.empty:
            return 0.0
        _rows, _trade_value_total, current_value_total = self.build_dashboard_data(trades)
        return current_value_total

    def build_investment_basket_rows(self) -> list[dict[str, object]]:
        baskets = self.storage.load_investment_baskets().sort_values(
            ["sort_order", "created_at"], ascending=[True, True], kind="mergesort"
        ).reset_index(drop=True)
        values = self.storage.load_investment_basket_values()
        value_lookup = {
            str(row["bucket_id"]): row.to_dict()
            for _, row in values.iterrows()
        }

        auto_values = {
            "رمز ارز": self.get_current_crypto_asset_total(),
            "ریال": self.get_latest_bank_balance_total(),
        }

        rows: list[dict[str, object]] = []
        for _, basket in baskets.iterrows():
            bucket_id = str(basket["bucket_id"])
            bucket_name = str(basket["bucket_name"])
            value_row = value_lookup.get(bucket_id, {})
            is_manual = str(value_row.get("is_manual", "")).lower() in {"true", "1"}
            saved_value = safe_float(value_row.get("asset_value_irt", 0.0))
            target_percent = safe_float(value_row.get("target_percent", 0.0))

            use_auto_value = bucket_name in auto_values and (
                not is_manual or saved_value <= 0
            )

            if use_auto_value:
                asset_value = auto_values[bucket_name]
                source = "خودکار"
            else:
                asset_value = saved_value
                source = "دستی" if is_manual else ("خودکار" if bucket_name in auto_values else "دستی")

            rows.append(
                {
                    "bucket_id": bucket_id,
                    "bucket_name": bucket_name,
                    "asset_value": asset_value,
                    "target_percent": target_percent,
                    "is_default": bool(basket["is_default"]),
                    "source": source,
                }
            )

        total_asset = sum(float(row["asset_value"]) for row in rows) or 0.0
        tolerance_percent = safe_float(self.investment_basket_settings.get("tolerance_percent", "5"), 5.0)

        for row in rows:
            actual_percent = (float(row["asset_value"]) / total_asset * 100.0) if total_asset > 0 else 0.0
            diff = actual_percent - float(row["target_percent"])
            if diff > tolerance_percent:
                status_text = "بیشتر از حد"
                status_color = "#FFC81E"
            elif diff < -tolerance_percent:
                status_text = "کمتر از حد"
                status_color = "#E87F24"
            else:
                status_text = "در محدوده"
                status_color = "#22c55e"
            row["actual_percent"] = actual_percent
            row["status_text"] = status_text
            row["status_color"] = status_color

        return rows

    def save_investment_basket_tolerance(self) -> None:
        self.format_numeric_line_edit(self.basket_tolerance_input)
        tolerance_percent = max(0.0, safe_float(self.basket_tolerance_input.text(), 5.0))
        self.investment_basket_settings = {"tolerance_percent": format_number_text(tolerance_percent)}
        self.storage.save_investment_basket_settings(self.investment_basket_settings)
        self.refresh_investment_basket_page()

    def add_investment_basket(self) -> None:
        name, accepted = QInputDialog.getText(self, "افزودن باکس", "نام باکس جدید:")
        if not accepted or not name.strip():
            return
        self.storage.add_investment_basket(name.strip())
        self.refresh_investment_basket_page()
        self.show_info("باکس جدید به سبدسرمایه اضافه شد.")

    def edit_investment_basket(self) -> None:
        bucket_id = self.get_selected_investment_basket_id()
        if not bucket_id:
            self.show_error("ابتدا یک باکس را از جدول سبدسرمایه انتخاب کنید.")
            return
        baskets = self.storage.load_investment_baskets()
        match = baskets[baskets["bucket_id"].astype(str) == str(bucket_id)]
        if match.empty:
            self.show_error("باکس انتخاب‌شده پیدا نشد.")
            return
        current_name = str(match.iloc[0]["bucket_name"])
        name, accepted = QInputDialog.getText(
            self, "ویرایش باکس", "نام جدید باکس:", text=current_name
        )
        if not accepted or not name.strip():
            return
        self.storage.update_investment_basket(bucket_id, name.strip())
        self.refresh_investment_basket_page()
        self.show_info("نام باکس ویرایش شد.")

    def delete_investment_basket(self) -> None:
        bucket_id = self.get_selected_investment_basket_id()
        if not bucket_id:
            self.show_error("ابتدا یک باکس را از جدول سبدسرمایه انتخاب کنید.")
            return
        baskets = self.storage.load_investment_baskets()
        match = baskets[baskets["bucket_id"].astype(str) == str(bucket_id)]
        if match.empty:
            self.show_error("باکس انتخاب‌شده پیدا نشد.")
            return
        if bool(match.iloc[0]["is_default"]):
            self.show_error("باکس‌های پیش‌فرض قابل حذف نیستند.")
            return
        result = QMessageBox.question(
            self,
            "حذف باکس",
            "این باکس از سبدسرمایه حذف شود؟",
            QMessageBox.Yes | QMessageBox.No,
        )
        if result != QMessageBox.Yes:
            return
        self.storage.delete_investment_basket(bucket_id)
        self.refresh_investment_basket_page()
        self.show_info("باکس حذف شد.")

    def save_investment_basket_asset_value(self, bucket_id: str, widget: QLineEdit) -> None:
        self.format_integer_line_edit(widget)
        value = max(0.0, safe_float(widget.text()))
        values = self.storage.load_investment_basket_values()
        match = values[values["bucket_id"].astype(str) == str(bucket_id)]
        target_percent = safe_float(match.iloc[0]["target_percent"]) if not match.empty else 0.0
        self.storage.set_investment_basket_value(bucket_id, value, target_percent, True)
        self.refresh_investment_basket_page()

    def save_investment_basket_target_percent(self, bucket_id: str, widget: QLineEdit) -> None:
        self.format_numeric_line_edit(widget)
        target_percent = max(0.0, safe_float(widget.text()))
        values = self.storage.load_investment_basket_values()
        match = values[values["bucket_id"].astype(str) == str(bucket_id)]
        asset_value = safe_float(match.iloc[0]["asset_value_irt"]) if not match.empty else 0.0
        is_manual = str(match.iloc[0]["is_manual"]).lower() in {"true", "1"} if not match.empty else False
        self.storage.set_investment_basket_value(bucket_id, asset_value, target_percent, is_manual)
        self.refresh_investment_basket_page()

    def refresh_investment_basket_page(self) -> None:
        self.investment_baskets = self.storage.load_investment_baskets().sort_values(
            ["sort_order", "created_at"], ascending=[True, True], kind="mergesort"
        ).reset_index(drop=True)
        self.investment_basket_settings = self.storage.load_investment_basket_settings()

        if hasattr(self, "basket_tolerance_input"):
            self.basket_tolerance_input.blockSignals(True)
            self.basket_tolerance_input.setText(
                format_number_text(self.investment_basket_settings.get("tolerance_percent", "5"))
            )
            self.basket_tolerance_input.blockSignals(False)

        table = getattr(self, "investment_basket_table", None)
        if not isinstance(table, QTableWidget):
            return

        rows = self.build_investment_basket_rows()
        total_asset = sum(float(row["asset_value"]) for row in rows)
        total_target = sum(float(row["target_percent"]) for row in rows)
        unallocated_percent = 100.0 - total_target

        self.basket_total_asset_label.setText(f"کل دارایی: {format_irt(total_asset)}")
        self.basket_unallocated_label.setText(
            f"میزان درصد تخصیص نیافته: {unallocated_percent:+.2f}%"
        )
        if unallocated_percent > 0:
            self.basket_unallocated_label.setStyleSheet(
                "color:#FFC81E; font-size:13px; font-weight:800; background:transparent;"
            )
        elif unallocated_percent < 0:
            self.basket_unallocated_label.setStyleSheet(
                "color:#ef4444; font-size:13px; font-weight:800; background:transparent;"
            )
        else:
            self.basket_unallocated_label.setStyleSheet(
                "color:#22c55e; font-size:13px; font-weight:800; background:transparent;"
            )

        pie_rows = [row for row in rows if float(row["asset_value"]) > 0][:7]
        pie_labels = [str(row["bucket_name"]) for row in pie_rows]
        pie_values = [float(row["asset_value"]) for row in pie_rows]
        if hasattr(self, "investment_basket_pie"):
            self.investment_basket_pie.set_data(pie_labels, pie_values)

        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            name_item = QTableWidgetItem(str(row["bucket_name"]))
            actual_percent_item = QTableWidgetItem(f'{float(row["actual_percent"]):.2f}%')
            status_item = QTableWidgetItem(str(row["status_text"]))
            source_item = QTableWidgetItem(str(row["source"]))
            id_item = QTableWidgetItem(str(row["bucket_id"]))
            for item in [name_item, actual_percent_item, status_item, source_item, id_item]:
                item.setTextAlignment(Qt.AlignCenter)

            status_item.setForeground(QColor(str(row["status_color"])))
            actual_percent_item.setForeground(QColor(str(row["status_color"])))

            value_input = QLineEdit()
            value_input.setText(format_integer_number_text(row["asset_value"]))
            value_input.setPlaceholderText("ارزش دارایی")
            value_input.textEdited.connect(
                lambda _text, widget=value_input: self.format_integer_line_edit(widget)
            )
            value_input.editingFinished.connect(
                lambda bid=str(row["bucket_id"]), widget=value_input: self.save_investment_basket_asset_value(bid, widget)
            )

            percent_input = QLineEdit()
            percent_input.setText(format_number_text(row["target_percent"]))
            percent_input.setPlaceholderText("درصد مجاز")
            percent_input.textEdited.connect(
                lambda _text, widget=percent_input: self.format_numeric_line_edit(widget)
            )
            percent_input.editingFinished.connect(
                lambda bid=str(row["bucket_id"]), widget=percent_input: self.save_investment_basket_target_percent(bid, widget)
            )

            table.setItem(row_index, 0, name_item)
            table.setCellWidget(row_index, 1, value_input)
            table.setCellWidget(row_index, 2, percent_input)
            table.setItem(row_index, 3, actual_percent_item)
            table.setItem(row_index, 4, status_item)
            table.setItem(row_index, 5, source_item)
            table.setItem(row_index, 6, id_item)

        has_selection = not self.investment_baskets.empty
        self.edit_basket_btn.setEnabled(has_selection)
        self.delete_basket_btn.setEnabled(has_selection)

    def save_settings(self, show_message: bool = True) -> None:
        default_usdt = self.top_usdt_input.text().strip() or self.default_usdt_input.text().strip() or "85000"
        self.settings = {
            "coinmarketcap_api_key": self.api_key_input.text().strip(),
            "default_usdt_irt": format_number_text(default_usdt),
        }
        self.set_numeric_line_edit_value(self.default_usdt_input, self.settings["default_usdt_irt"])
        self.set_numeric_line_edit_value(self.top_usdt_input, self.settings["default_usdt_irt"])
        self.storage.save_settings(self.settings)
        self.set_numeric_line_edit_value(self.usdt_irt_input, self.settings["default_usdt_irt"])
        if show_message:
            self.show_info("تنظیمات ذخیره شد.")

    def update_api_status_labels(
        self,
        info: dict[str, object] | None = None,
        *,
        status_text: str | None = None,
    ) -> None:
        details = info or {}
        active = bool(details.get("is_active", False))
        if status_text is not None:
            resolved_status = status_text
        elif details:
            resolved_status = "فعال" if active else "غیرفعال"
        else:
            resolved_status = "بدون داده"

        self.api_status_value.setText(resolved_status)

        monthly_left = int(details.get("monthly_requests_left", 0) or 0)
        monthly_limit = int(details.get("monthly_request_limit", 0) or 0)
        monthly_used = int(details.get("monthly_requests_used", 0) or 0)
        minute_left = int(details.get("minute_requests_left", 0) or 0)
        minute_limit = int(details.get("minute_request_limit", 0) or 0)
        reset_text = str(details.get("reset_text", "") or "")

        self.api_monthly_left_value.setText(
            f"{format_number_text(monthly_left)} از {format_number_text(monthly_limit)}"
            if monthly_limit
            else "نامشخص"
        )
        self.api_monthly_used_value.setText(
            f"{format_number_text(monthly_used)}"
            if monthly_limit or monthly_used
            else "نامشخص"
        )
        self.api_minute_left_value.setText(
            f"{format_number_text(minute_left)} از {format_number_text(minute_limit)}"
            if minute_limit
            else "نامشخص"
        )
        self.api_reset_value.setText(reset_text or "نامشخص")

    def refresh_prices(self, show_message: bool = True, include_usage_info: bool = True) -> None:
        self.save_settings(show_message=False)
        client = CoinMarketCapClient(
            self.settings.get("coinmarketcap_api_key", ""))
        try:
            if include_usage_info:
                self.api_usage_info = client.get_key_info()
            self.latest_prices = client.get_latest_prices()
            self.connection_status.setText(
                "اتصال فعال" if self.latest_prices else "بدون API")
            self.update_api_status_labels(
                self.api_usage_info,
                status_text="فعال" if self.latest_prices else "بدون API",
            )
            self.handle_coin_changed()
            self.refresh_dashboard()
            if show_message:
                if self.latest_prices:
                    self.show_info("قیمت‌ها با موفقیت دریافت شدند.")
                else:
                    self.show_error(
                        "کلید API تنظیم نشده است یا داده‌ای دریافت نشد.")
        except Exception as exc:  # noqa: BLE001
            self.api_usage_info = {}
            self.connection_status.setText("خطا در اتصال")
            self.update_api_status_labels(status_text="خطا در اتصال")
            if show_message:
                self.show_error(f"دریافت قیمت‌ها ناموفق بود: {exc}")

    def refresh_all_views(self) -> None:
        self.refresh_dashboard()
        self.refresh_trades_table()
        self.refresh_income_expense_page()
        self.refresh_expense_funds_page()
        self.refresh_investment_basket_page()
        self.handle_coin_changed()

    def refresh_dashboard(self) -> None:
        trades = self.storage.load_trades()
        rows, trade_value_total, current_value_total = self.build_dashboard_data(
            trades)
        basket_rows = self.build_investment_basket_rows()
        basket_total = sum(float(row["asset_value"]) for row in basket_rows)
        basket_unallocated = 100.0 - sum(float(row["target_percent"]) for row in basket_rows)

        self.dashboard_basket_total_label.setText(format_irt(basket_total))
        self.dashboard_basket_unallocated_label.setText(
            f"میزان درصد تخصیص نیافته: {basket_unallocated:+.2f}%"
        )
        if basket_unallocated > 0:
            self.dashboard_basket_unallocated_label.setStyleSheet(
                "color:#FFC81E; font-size:13px; font-weight:800; background:transparent;"
            )
        elif basket_unallocated < 0:
            self.dashboard_basket_unallocated_label.setStyleSheet(
                "color:#ef4444; font-size:13px; font-weight:800; background:transparent;"
            )
        else:
            self.dashboard_basket_unallocated_label.setStyleSheet(
                "color:#22c55e; font-size:13px; font-weight:800; background:transparent;"
            )

        basket_pie_rows = [row for row in basket_rows if float(row["asset_value"]) > 0][:7]
        self.dashboard_basket_pie.set_data(
            [str(row["bucket_name"]) for row in basket_pie_rows],
            [float(row["asset_value"]) for row in basket_pie_rows],
        )

        pnl = current_value_total - trade_value_total
        pnl_percent = (pnl / trade_value_total *
                       100) if trade_value_total else 0.0
        self.total_value_label.setText(format_irt(current_value_total))
        self.total_change_label.setText(
            f"سود/زیان: {format_irt(pnl)} | {pnl_percent:+.2f}%")
        self.total_value_label.setStyleSheet(
            "color:#ffffff; font-size:30px; font-weight:900; background:transparent;"
        )
        if pnl > 0:
            self.total_asset_delta_label.setText(f"+{pnl_percent:.2f}%")
            self.total_asset_delta_label.setStyleSheet(
                "color:#22c55e; font-size:15px; font-weight:800; background:transparent;"
            )
            self.total_change_label.setStyleSheet(
                "color:#22c55e; font-size:15px; font-weight:800; background:transparent;"
            )
        elif pnl < 0:
            self.total_asset_delta_label.setText(f"{pnl_percent:.2f}%")
            self.total_asset_delta_label.setStyleSheet(
                "color:#ef4444; font-size:15px; font-weight:800; background:transparent;"
            )
            self.total_change_label.setStyleSheet(
                "color:#ef4444; font-size:15px; font-weight:800; background:transparent;"
            )
        else:
            self.total_asset_delta_label.setText("+0.00%")
            self.total_asset_delta_label.setStyleSheet(
                "color:#99a3b4; font-size:15px; font-weight:800; background:transparent;"
            )
            self.total_change_label.setStyleSheet(
                "color:#99a3b4; font-size:15px; font-weight:800; background:transparent;"
            )
        chart_points = []
        for idx, row in enumerate(rows[:8] or [{"current_value": 0.0}]):
            chart_points.append(
                (float(row["current_value"]) / 1000000) + idx * 3 + 10)
        while len(chart_points) < 8:
            chart_points.append(chart_points[-1] if chart_points else 10.0)
        self.chart.set_points(chart_points)

        total_market = sum(float(row["current_value"]) for row in rows) or 1.0
        for index, widget in enumerate(self.allocation_rows):
            if index < len(rows[:5]):
                row = rows[index]
                percent = float(row["current_value"]) / total_market * 100
                widget.update_row(str(row["coin"]), format_irt(
                    float(row["current_value"])), percent)
            else:
                widget.update_row("بدون داده", "$0", 0.0)
        self.refresh_dashboard_income_summary()
        self.refresh_dashboard_expense_funds_summary()

    def refresh_trades_table(self) -> None:
        trades = self.storage.load_trades().copy()
        live_usdt_irt = safe_float(self.top_usdt_input.text(), safe_float(
            self.settings.get("default_usdt_irt", "85000")))
        today = QDate.currentDate()
        if trades.empty:
            self.current_trades = trades.reset_index(drop=True)
            self.trade_checkboxes = []
            self.trades_table.setRowCount(0)
            self.sync_trade_selection_ui()
            return

        trades["sort_coin"] = trades["coin_name"].astype(str) + " (" + trades["coin_symbol"].astype(str) + ")"
        trades["sort_quantity"] = trades["quantity"].astype(float)
        trades["sort_buy_price"] = trades["buy_price_usd"].astype(float)
        trades["sort_usdt_rate"] = trades["buy_usdt_irt"].astype(float)
        trades["sort_trade_value"] = (
            trades["quantity"].astype(float)
            * trades["buy_price_usd"].astype(float)
            * trades["buy_usdt_irt"].astype(float)
        )
        trades["sort_current_value"] = trades.apply(
            lambda row: float(row["quantity"])
            * self.latest_prices.get(str(row["coin_symbol"]), safe_float(row["buy_price_usd"]))
            * live_usdt_irt,
            axis=1,
        )
        trades["sort_pnl"] = trades["sort_current_value"] - trades["sort_trade_value"]
        trades["sort_days_passed"] = trades["trade_date"].astype(str).apply(
            lambda value: max(
                0,
                QDate.fromString(value, "yyyy-MM-dd").daysTo(today),
            ) if QDate.fromString(value, "yyyy-MM-dd").isValid() else 0
        )

        sort_map = {
            1: "trade_date",
            2: "sort_coin",
            3: "sort_quantity",
            4: "sort_buy_price",
            5: "sort_usdt_rate",
            6: "sort_trade_value",
            7: "sort_current_value",
            8: "sort_days_passed",
            9: "sort_pnl",
        }
        if self.trade_sort_column in sort_map:
            trades = trades.sort_values(
                sort_map[self.trade_sort_column],
                ascending=self.trade_sort_ascending,
                kind="mergesort",
            )
        else:
            trades = trades.sort_values("trade_date", ascending=False, kind="mergesort")

        trades = trades.reset_index(drop=True)
        self.current_trades = trades.copy()
        self.trade_checkboxes = []
        available_trade_ids = {str(row["trade_id"]) for _, row in trades.iterrows()}
        self.selected_trade_ids &= available_trade_ids
        if self.selected_trade_id not in self.selected_trade_ids:
            self.selected_trade_id = next(iter(self.selected_trade_ids), None)
        self.trades_table.setRowCount(len(trades))

        for row_index, (_, row) in enumerate(trades.iterrows()):
            checkbox_wrap = QWidget()
            checkbox_layout = QHBoxLayout(checkbox_wrap)
            checkbox_layout.setContentsMargins(0, 6, 0, 6)
            checkbox_layout.setAlignment(Qt.AlignCenter)
            checkbox = QFrame()
            checkbox.setObjectName("TradeSelectButton")
            checkbox.setCursor(Qt.PointingHandCursor)
            checkbox.setFixedSize(34, 52)
            checkbox.mousePressEvent = lambda event, idx=row_index: self.handle_trade_selector_click(idx)  # type: ignore[method-assign]
            checkbox_layout.addWidget(checkbox)
            self.trades_table.setCellWidget(row_index, 0, checkbox_wrap)
            trade_id = str(row["trade_id"])
            self.set_trade_button_selected(checkbox, trade_id in self.selected_trade_ids)
            self.trade_checkboxes.append(checkbox)

            symbol = str(row["coin_symbol"])
            quantity = safe_float(row["sort_quantity"])
            trade_usdt_irt = safe_float(row["sort_usdt_rate"])
            buy_price = safe_float(row["sort_buy_price"])
            trade_value = safe_float(row["sort_trade_value"])
            current_value = safe_float(row["sort_current_value"])
            pnl = safe_float(row["sort_pnl"])
            trade_date = QDate.fromString(str(row["trade_date"]), "yyyy-MM-dd")
            days_passed = int(row["sort_days_passed"])
            values = [
                format_jalali_date(row["trade_date"]),
                f'{row["coin_name"]} ({symbol})',
                f'{quantity:,.6f}',
                format_usd(buy_price),
                format_irt(trade_usdt_irt),
                format_irt(trade_value),
                format_irt(current_value),
                f"{days_passed} روز",
                format_irt(pnl),
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter)
                item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
                if col_index == 8:
                    if pnl > 0:
                        item.setForeground(QColor("#22c55e"))
                    elif pnl < 0:
                        item.setForeground(QColor("#ef4444"))
                    else:
                        item.setForeground(QColor("#f4f7fb"))
                self.trades_table.setItem(row_index, col_index + 1, item)
        self.sync_trade_selection_ui()

    def refresh_dashboard_income_summary(self) -> None:
        year = self.get_selected_dashboard_year()
        rows = self.build_income_expense_year_data(year)
        chart_points = [float(row["profit"]) / 1000000 for row in rows] or [0.0, 0.0]
        chart_labels = [str(row["month_name"]) for row in rows]
        chart_tooltips = [
            f'{row["month_name"]}\nسود/هزینه: {format_irt(float(row["profit"]))}'
            for row in rows
        ]
        self.annual_income_chart.set_points(chart_points, chart_labels, chart_tooltips)

        header_titles = ["ماه", "سود/هزینه نهایی", "هزینه ماهیانه"]
        income_headers = ["درآمد ۱", "درآمد ۲", "درآمد ۳", "درآمد ۴"]
        for idx in range(4):
            labels = [str(row["income_labels"][idx]) for row in rows if idx < len(row["income_labels"])]
            non_empty = [label for label in labels if label.strip()]
            income_headers[idx] = non_empty[0] if non_empty else f"درآمد {idx + 1}"
        self.annual_table.setHorizontalHeaderLabels(header_titles + income_headers)
        sort_key_map = {
            0: lambda item: int(item["month_index"]),
            1: lambda item: float(item["profit"]),
            2: lambda item: float(item["monthly_cost"]),
            3: lambda item: float(item["income_values"][0]),
            4: lambda item: float(item["income_values"][1]),
            5: lambda item: float(item["income_values"][2]),
            6: lambda item: float(item["income_values"][3]),
        }
        if self.annual_sort_column in sort_key_map:
            rows = sorted(
                rows,
                key=sort_key_map[self.annual_sort_column],
                reverse=not self.annual_sort_ascending,
            )

        self.annual_table.setRowCount(len(rows))

        for row_index, row in enumerate(rows):
            values = [
                str(row["month_name"]),
                format_irt(float(row["profit"])),
                format_irt(float(row["monthly_cost"])),
                *(format_irt(float(value)) for value in row["income_values"]),
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter)
                if col_index == 1:
                    if float(row["profit"]) > 0:
                        item.setForeground(QColor("#22c55e"))
                    elif float(row["profit"]) < 0:
                        item.setForeground(QColor("#ef4444"))
                if col_index == 2:
                    item.setForeground(QColor("#700a02"))
                self.annual_table.setItem(row_index, col_index, item)

    def refresh_dashboard_expense_funds_summary(self) -> None:
        fund_rows = self.build_expense_fund_summary_rows()
        total_balance = sum(float(row["current_balance"]) for row in fund_rows)

        self.dashboard_funds_summary_label.setText(
            f"موجودی کل صندوق‌ها: {format_irt(total_balance)}"
        )
        if total_balance > 0:
            self.dashboard_funds_summary_label.setStyleSheet(
                "color:#22c55e; font-size:13px; font-weight:800; background:transparent;"
            )
        elif total_balance < 0:
            self.dashboard_funds_summary_label.setStyleSheet(
                "color:#ef4444; font-size:13px; font-weight:800; background:transparent;"
            )
        else:
            self.dashboard_funds_summary_label.setStyleSheet(
                "color:#99a3b4; font-size:13px; font-weight:800; background:transparent;"
            )

        chart_points = [float(row["current_balance"]) / 1000000 for row in fund_rows] or [0.0, 0.0]
        chart_labels = [str(row["fund_name"]) for row in fund_rows] or ["-", "-"]
        chart_tooltips = [
            "\n".join(
                [
                    str(row["fund_name"]),
                    f'درصد فعال: {float(row["allocation_percent"]):.2f}%',
                    f'جمع تخصیص: {format_irt(float(row["allocation_amount"]))}',
                    f'موجودی جاری: {format_irt(float(row["current_balance"]))}',
                    f'هزینه مصرف‌شده جدید: {format_irt(float(row["spent_amount"]))}',
                ]
            )
            for row in fund_rows
        ] or ["بدون داده", "بدون داده"]
        self.dashboard_funds_chart.set_points(chart_points, chart_labels, chart_tooltips)

        self.dashboard_funds_table.setRowCount(len(fund_rows))
        for row_index, row in enumerate(fund_rows):
            values = [
                str(row["fund_name"]),
                f'{float(row["allocation_percent"]):.2f}%',
                format_irt(float(row["allocation_amount"])),
                format_irt(float(row["current_balance"])),
                format_irt(float(row["spent_amount"])),
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter)
                if col_index == 3:
                    current_balance = float(row["current_balance"])
                    if current_balance > 0:
                        item.setForeground(QColor("#22c55e"))
                    elif current_balance < 0:
                        item.setForeground(QColor("#ef4444"))
                self.dashboard_funds_table.setItem(row_index, col_index, item)

    def build_dashboard_data(self, trades: pd.DataFrame) -> tuple[list[dict[str, object]], float, float]:
        if trades.empty:
            return [], 0.0, 0.0

        rows: list[dict[str, object]] = []
        total_trade_value = 0.0
        total_current_value = 0.0
        live_usdt_irt = safe_float(self.top_usdt_input.text(), safe_float(
            self.settings.get("default_usdt_irt", "85000")))

        for symbol, group in trades.groupby("coin_symbol"):
            quantity = group["quantity"].astype(float).sum()
            trade_value = (
                group["quantity"].astype(float)
                * group["buy_price_usd"].astype(float)
                * group["buy_usdt_irt"].astype(float)
            ).sum()
            avg_buy = (
                (group["quantity"].astype(float) *
                 group["buy_price_usd"].astype(float)).sum() / quantity
                if quantity
                else 0.0
            )
            current_price = self.latest_prices.get(symbol, avg_buy)
            current_value = quantity * current_price * live_usdt_irt
            pnl = current_value - trade_value
            rows.append(
                {
                    "coin": f'{group.iloc[0]["coin_name"]} ({symbol})',
                    "trade_value": trade_value,
                    "current_value": current_value,
                    "pnl": pnl,
                }
            )
            total_trade_value += trade_value
            total_current_value += current_value

        rows.sort(key=lambda item: float(item["current_value"]), reverse=True)
        return rows, total_trade_value, total_current_value

    def calculate_net_cashflow(self, cashflow: pd.DataFrame) -> float:
        total = 0.0
        for _, row in cashflow.iterrows():
            amount = safe_float(row["amount_irt"])
            total += amount if str(row["entry_type"]) == "ورودی" else -amount
        return total

    def show_info(self, message: str) -> None:
        QMessageBox.information(self, "اطلاع", message)

    def show_error(self, message: str) -> None:
        QMessageBox.warning(self, "هشدار", message)


def run() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Siahtiri")
    icon_path = resource_path("assets/app_icon.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    app.setStyleSheet(STYLESHEET)
    app.setLayoutDirection(Qt.RightToLeft)
    QLocale.setDefault(QLocale(QLocale.Persian, QLocale.Iran))
    app_font = QFont("Vazirmatn", 10)
    app_font.setStyleStrategy(QFont.PreferAntialias | QFont.PreferQuality)
    app_font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    app.setFont(app_font)
    window = MainWindow()
    if icon_path.exists():
        window.setWindowIcon(QIcon(str(icon_path)))
    window.show()
    sys.exit(app.exec())
