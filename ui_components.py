from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtCore import QStringListModel
from PyQt5.QtGui import QColor, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLineEdit,
    QLabel,
    QComboBox,
    QSizePolicy,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from theme import BRAND_COLORS, LOGIN_WINDOW_SIZE, asset_path


def apply_shadow(widget, blur=28, offset_y=10, alpha=35):
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, offset_y)
    shadow.setColor(QColor(15, 23, 42, alpha))
    widget.setGraphicsEffect(shadow)


def set_button_variant(button, variant):
    button.setProperty("variant", variant)
    button.style().unpolish(button)
    button.style().polish(button)


def _combo_items(combo):
    items = []
    data_items = []
    if not isinstance(combo, QComboBox):
        return items, data_items
    for idx in range(combo.count()):
        items.append(combo.itemText(idx))
        data_items.append(combo.itemData(idx))
    return items, data_items


def _build_search_model(widget, items):
    model = QStringListModel([str(item) for item in (items or [])], widget)
    widget.setProperty("_search_model", model)
    return model


def _search_entries(items, data_items=None):
    entries = []
    for idx, item in enumerate(items or []):
        display = str(item)
        data = ""
        if data_items and idx < len(data_items) and data_items[idx] is not None:
            data = str(data_items[idx])
        search_text = f"{display} {data}".strip()
        entries.append(
            {
                "display": display,
                "data": data,
                "search": search_text,
            }
        )
    return entries


def _filtered_search_entries(query, entries):
    query_text = str(query or "").strip().lower()
    if not query_text:
        return list(entries or [])
    matches = [entry for entry in (entries or []) if query_text in entry["search"].lower()]
    matches.sort(
        key=lambda entry: (
            0 if entry["search"].lower().startswith(query_text) else 1,
            entry["search"].lower().find(query_text),
            len(entry["display"]),
        )
    )
    return matches


def _ensure_search_popup(widget):
    popup = getattr(widget, "_search_popup", None)
    if popup is None:
        popup = QListWidget()
        popup.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        popup.setAttribute(Qt.WA_ShowWithoutActivating, True)
        popup.setFocusPolicy(Qt.NoFocus)
        popup.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        popup.setSelectionMode(QAbstractItemView.SingleSelection)
        popup.setStyleSheet("""
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #c0c8d4;
                border-radius: 6px;
                padding: 4px;
                outline: none;
                font-size: 14px;
            }
            QListWidget::item {
                padding: 6px 12px;
                color: #1f2937;
            }
            QListWidget::item:selected {
                background-color: #f8e7e7;
                color: #9f1d22;
            }
            QListWidget::item:hover {
                background-color: #f4f6fb;
            }
        """)
        popup.itemClicked.connect(lambda item, owner=widget: _accept_search_popup(owner, item))
        popup.itemActivated.connect(lambda item, owner=widget: _accept_search_popup(owner, item))
        widget._search_popup = popup
    return popup


def _hide_search_popup(widget):
    popup = getattr(widget, "_search_popup", None)
    if popup is not None:
        popup.hide()



def _accept_search_popup(widget, item):
    if widget is None or item is None:
        return
    handler = getattr(widget, "_search_apply_choice", None)
    payload = item.data(Qt.UserRole)
    if callable(handler):
        handler(payload or {})
    _hide_search_popup(widget)


def _show_search_popup(widget, query, anchor=None):
    entries = getattr(widget, "_search_entries", [])
    popup = _ensure_search_popup(widget)
    popup.clear()
    matches = _filtered_search_entries(query, entries)
    if not matches:
        popup.hide()
        return

    for entry in matches[:12]:
        item = QListWidgetItem(entry["display"])
        item.setData(Qt.UserRole, entry)
        item.setToolTip(entry["search"])
        popup.addItem(item)

    anchor_widget = anchor or widget
    min_width = anchor_widget.width() if anchor_widget is not None else 220
    popup.setMinimumWidth(max(min_width, 220))
    row_height = popup.sizeHintForRow(0) if popup.count() else 28
    row_height = row_height if row_height > 0 else 28
    popup.setFixedHeight(min(len(matches), 12) * row_height + 8)
    popup.move(anchor_widget.mapToGlobal(QPoint(0, anchor_widget.height())))
    popup.show()
    popup.raise_()
    popup.setCurrentRow(0)


def _apply_combo_choice(combo, choice):
    if not isinstance(combo, QComboBox) or not isinstance(choice, dict):
        return
    display = choice.get("display", "")
    data = choice.get("data", "")
    for idx in range(combo.count()):
        if combo.itemText(idx) == display or str(combo.itemData(idx)) == data:
            combo.setCurrentIndex(idx)
            if combo.lineEdit() is not None:
                combo.lineEdit().setText(display)
            _hide_search_popup(combo)
            return
    if combo.lineEdit() is not None:
        combo.lineEdit().setText(display)
    _hide_search_popup(combo)


def load_brand_pixmap(filename, width, height):
    pixmap = QPixmap(asset_path(filename))
    return pixmap.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def load_app_icon():
    for filename in ("app_icon.ico", "app_icon.png"):
        icon = QIcon(asset_path(filename))
        if not icon.isNull():
            return icon
    return QIcon()


def apply_app_icon(target):
    icon = load_app_icon()
    if not icon.isNull() and hasattr(target, "setWindowIcon"):
        target.setWindowIcon(icon)


def create_surface_card(object_name="SurfaceCard"):
    frame = QFrame()
    frame.setObjectName(object_name)
    apply_shadow(frame)
    return frame


def create_section_card(title, description="", badge_text=""):
    card = create_surface_card("SurfaceCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(24, 22, 24, 24)
    layout.setSpacing(18)

    header_layout = QHBoxLayout()
    header_layout.setSpacing(12)

    title_box = QVBoxLayout()
    title_box.setSpacing(4)

    title_label = QLabel(title)
    title_label.setObjectName("SectionTitle")
    title_box.addWidget(title_label)

    if description:
        desc_label = QLabel(description)
        desc_label.setObjectName("SectionDesc")
        desc_label.setWordWrap(True)
        title_box.addWidget(desc_label)

    header_layout.addLayout(title_box, 1)

    if badge_text:
        badge = QLabel(badge_text)
        badge.setObjectName("BadgeLabel")
        badge.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(badge, 0, Qt.AlignTop)

    layout.addLayout(header_layout)

    body = QVBoxLayout()
    body.setSpacing(16)
    layout.addLayout(body)
    return card, body


def create_stat_card(title, value="--", hint="", accent=None):
    card = create_surface_card("MetricCard")
    card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    card.setMinimumHeight(140)

    layout = QVBoxLayout(card)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(10)

    strip = QFrame()
    strip.setObjectName("AccentStrip")
    strip.setFixedHeight(6)
    strip.setStyleSheet(
        f"QFrame#AccentStrip {{ background: {accent or BRAND_COLORS['primary']}; border-radius: 3px; }}"
    )
    layout.addWidget(strip)

    title_label = QLabel(title)
    title_label.setObjectName("StatLabel")
    layout.addWidget(title_label)

    value_label = QLabel(value)
    value_label.setObjectName("StatValue")
    layout.addWidget(value_label)

    hint_label = QLabel(hint)
    hint_label.setObjectName("StatHint")
    hint_label.setWordWrap(True)
    layout.addWidget(hint_label)
    layout.addStretch()

    return card, value_label, hint_label


def create_info_banner(text, tone="info"):
    label = QLabel(text)
    label.setObjectName("InfoBanner")
    label.setProperty("tone", tone)
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    label.setMaximumHeight(64)
    return label


def create_brand_header(title, subtitle, role_text, user_text, action_widget=None):
    card = create_surface_card("HeroCard")
    layout = QHBoxLayout(card)
    layout.setContentsMargins(28, 24, 28, 24)
    layout.setSpacing(24)

    left = QVBoxLayout()
    left.setSpacing(10)

    eyebrow = QLabel(role_text)
    eyebrow.setObjectName("HeroEyebrow")
    left.addWidget(eyebrow)

    title_label = QLabel(title)
    title_label.setObjectName("HeroTitle")
    title_label.setWordWrap(True)
    left.addWidget(title_label)

    subtitle_label = QLabel(subtitle)
    subtitle_label.setObjectName("HeroSubtitle")
    subtitle_label.setWordWrap(True)
    left.addWidget(subtitle_label)

    left.addSpacing(8)

    user_badge = QLabel(user_text)
    user_badge.setObjectName("BadgeLabel")
    user_badge.setStyleSheet(
        "QLabel { background: rgba(255, 255, 255, 0.14); color: white; border: 1px solid rgba(255, 255, 255, 0.18); "
        "border-radius: 13px; padding: 6px 12px; font-size: 12px; font-weight: 700; }"
    )
    left.addWidget(user_badge, 0, Qt.AlignLeft)
    left.addStretch()

    layout.addLayout(left, 3)

    right = QVBoxLayout()
    right.setSpacing(14)
    right.setAlignment(Qt.AlignRight | Qt.AlignTop)

    logo = QLabel()
    logo.setPixmap(load_brand_pixmap("华南理工大学_白色logo.png", 220, 72))
    logo.setAlignment(Qt.AlignRight | Qt.AlignTop)
    right.addWidget(logo)

    if action_widget:
        right.addStretch()
        right.addWidget(action_widget, 0, Qt.AlignRight)

    layout.addLayout(right, 2)
    return card


def configure_table(table, row_height=46, show_vertical_header=False):
    if not isinstance(table, QTableWidget):
        return
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setShowGrid(False)
    table.setWordWrap(True)
    table.verticalHeader().setVisible(show_vertical_header)
    table.verticalHeader().setDefaultSectionSize(row_height)


def configure_searchable_combo(combo, items=None, data_items=None, placeholder=None):
    if not isinstance(combo, QComboBox):
        return combo
    combo.setEditable(True)
    combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    combo.setMinimumContentsLength(4)
    combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    line_edit = combo.lineEdit()
    if line_edit:
        line_edit.setReadOnly(False)
        line_edit.setPlaceholderText(placeholder or "")
        if hasattr(line_edit, "setClearButtonEnabled"):
            line_edit.setClearButtonEnabled(True)
        line_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    combo.setInsertPolicy(QComboBox.NoInsert)
    combo.setDuplicatesEnabled(False)
    current_items, current_data_items = _combo_items(combo)
    if items is None:
        items = current_items
    if data_items is None:
        data_items = current_data_items
    if items and combo.count() == 0:
        for idx, text in enumerate(items):
            data = data_items[idx] if data_items and idx < len(data_items) else None
            combo.addItem(text, data)
    combo.setProperty("_searchable_items", list(items or []))
    combo.setProperty("_searchable_data_items", list(data_items or []))
    combo._search_entries = _search_entries(items or [], data_items or [])
    combo._search_apply_choice = lambda choice, owner=combo: _apply_combo_choice(owner, choice)
    if combo.lineEdit() is not None:
        if not getattr(combo, "_search_bound", False):
            combo.lineEdit().textEdited.connect(lambda text, owner=combo: _show_search_popup(owner, text, owner.lineEdit()))
            combo.lineEdit().editingFinished.connect(lambda owner=combo: _hide_search_popup(owner))
            combo._search_bound = True
    return combo


def refresh_searchable_combo(combo, items=None, data_items=None, placeholder=None):
    if not isinstance(combo, QComboBox):
        return combo
    if items is None:
        items = combo.property("_searchable_items")
        if not items:
            items, _ = _combo_items(combo)
    if data_items is None:
        data_items = combo.property("_searchable_data_items")
        if not data_items:
            _, data_items = _combo_items(combo)
    combo.blockSignals(True)
    combo.clear()
    for idx, text in enumerate(items or []):
        data = data_items[idx] if data_items and idx < len(data_items) else None
        combo.addItem(text, data)
    combo.blockSignals(False)
    combo._search_entries = _search_entries(items or [], data_items or [])
    combo.setProperty("_searchable_items", list(items or []))
    combo.setProperty("_searchable_data_items", list(data_items or []))
    if placeholder and combo.lineEdit() is not None:
        combo.lineEdit().setPlaceholderText(placeholder)
    return combo


def configure_searchable_line_edit(line_edit, items=None, placeholder=None):
    if not isinstance(line_edit, QLineEdit):
        return line_edit
    if placeholder:
        line_edit.setPlaceholderText(placeholder)
    line_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    if items is None:
        items = line_edit.property("_searchable_items") or []
    _build_search_model(line_edit, items or [])
    line_edit._search_entries = _search_entries(items or [])
    line_edit.setProperty("_searchable_items", list(items or []))
    line_edit._search_apply_choice = lambda choice, owner=line_edit: owner.setText(
        choice.get("display", "") if isinstance(choice, dict) else str(choice)
    )
    if not getattr(line_edit, "_search_bound", False):
        line_edit.textEdited.connect(lambda text, owner=line_edit: _show_search_popup(owner, text, owner))
        line_edit.editingFinished.connect(lambda owner=line_edit: _hide_search_popup(owner))
        line_edit._search_bound = True
    return line_edit


def refresh_searchable_line_edit(line_edit, items=None, placeholder=None):
    if not isinstance(line_edit, QLineEdit):
        return line_edit
    if items is None:
        items = line_edit.property("_searchable_items") or []
    line_edit._search_entries = _search_entries(items or [])
    line_edit.setProperty("_searchable_items", list(items or []))
    if placeholder:
        line_edit.setPlaceholderText(placeholder)
    return line_edit


def configure_resolving_line_edit(line_edit, display_to_value, placeholder=None):
    if not isinstance(line_edit, QLineEdit):
        return line_edit
    mapping = {str(k): str(v) for k, v in (display_to_value or {}).items()}
    configure_searchable_line_edit(line_edit, list(mapping.keys()), placeholder)
    def apply_value(choice):
        text = choice.get("display") if isinstance(choice, dict) else str(choice)
        value = mapping.get(str(text))
        if value is not None:
            line_edit.setText(value)

    line_edit._search_apply_choice = apply_value
    return line_edit


def rebind_searchable_line_edit(line_edit, items=None, placeholder=None):
    if not isinstance(line_edit, QLineEdit):
        return line_edit
    return refresh_searchable_line_edit(line_edit, items, placeholder)


def rebind_searchable_combo(combo, items=None, data_items=None, placeholder=None):
    if not isinstance(combo, QComboBox):
        return combo
    return refresh_searchable_combo(combo, items, data_items, placeholder)


def refresh_resolving_line_edit(line_edit, display_to_value, placeholder=None):
    if not isinstance(line_edit, QLineEdit):
        return line_edit
    mapping = {str(k): str(v) for k, v in (display_to_value or {}).items()}
    refresh_searchable_line_edit(line_edit, list(mapping.keys()), placeholder)
    def apply_value(choice):
        text = choice.get("display") if isinstance(choice, dict) else str(choice)
        value = mapping.get(str(text))
        if value is not None:
            line_edit.setText(value)
    line_edit._search_apply_choice = apply_value
    return line_edit


def return_to_login(main_win):
    if hasattr(main_win, "stacked_widget"):
        main_win.stacked_widget.setCurrentIndex(0)
        main_win.resize(*LOGIN_WINDOW_SIZE)
        if hasattr(main_win, "login_pwd"):
            main_win.login_pwd.clear()
        if hasattr(main_win, "login_user"):
            main_win.login_user.clear()
        if hasattr(main_win, "login_role") and main_win.login_role.count():
            main_win.login_role.setCurrentIndex(0)
