"""Theme definitions for all 5 styles and shared QSS stylesheets."""

from __future__ import annotations

from dataclasses import dataclass

from core.calculator import WorkStatus

THEME_ORDER: tuple[str, ...] = (
    "playful",
    "pet",
    "cyber",
    "muyu",
    "stealth",
)


@dataclass(frozen=True)
class ThemeSpec:
    """Visual specification for a card theme."""

    key: str
    display_name: str
    card_width: int
    card_height: int
    shadow_margin: int
    border_radius: int
    compact_mode: bool
    bg_top: str
    bg_bottom: str
    border_color: str
    shadow_rgb: tuple[int, int, int]
    shadow_max_alpha: int
    primary_text: str
    secondary_text: str
    currency_text: str
    accent_color: str
    progress_track: str
    hover_btn_bg: str
    hover_btn_hover_bg: str
    hover_btn_fg: str
    status_pill_bg: str
    dot_colors: dict[WorkStatus, str]
    status_labels: dict[WorkStatus, str]
    stage_style: str = "none"
    border_style: str = "rounded"  # "rounded" | "cyber" | "lacquer"
    pill_style: bool = False


THEMES: dict[str, ThemeSpec] = {
    "playful": ThemeSpec(
        key="playful",
        display_name="轻松趣味",
        card_width=330,
        card_height=126,
        shadow_margin=12,
        border_radius=18,
        compact_mode=False,
        bg_top="#FAFFF9EE",
        bg_bottom="#FAFFF1DA",
        border_color="#50E5A93B",
        shadow_rgb=(110, 75, 20),
        shadow_max_alpha=48,
        primary_text="#38291B",
        secondary_text="#8D7153",
        currency_text="#D97706",
        accent_color="#F59E0B",
        progress_track="#24D97706",
        hover_btn_bg="#18B47828",
        hover_btn_hover_bg="#2EB47828",
        hover_btn_fg="#6E4E2E",
        status_pill_bg="#24F59E0B",
        dot_colors={
            WorkStatus.WORKING: "#16A34A",
            WorkStatus.LUNCH: "#EA580C",
            WorkStatus.BEFORE_WORK: "#78716C",
            WorkStatus.AFTER_WORK: "#D97706",
            WorkStatus.REST_DAY: "#8B5CF6",
            WorkStatus.DEMO: "#0284C7",
        },
        status_labels={
            WorkStatus.WORKING: "快乐摸鱼中",
            WorkStatus.LUNCH: "干饭午休中",
            WorkStatus.BEFORE_WORK: "准备开工啦",
            WorkStatus.AFTER_WORK: "光荣下班啦",
            WorkStatus.REST_DAY: "躺平休假中",
            WorkStatus.DEMO: "金币演示中",
        },
        stage_style="bag_playful",
        border_style="rounded",
        pill_style=True,
    ),
    "pet": ThemeSpec(
        key="pet",
        display_name="招财萌宠",
        card_width=334,
        card_height=128,
        shadow_margin=12,
        border_radius=18,
        compact_mode=False,
        bg_top="#FAFFF7F2",
        bg_bottom="#FAFFEBE0",
        border_color="#58FB923C",
        shadow_rgb=(120, 60, 25),
        shadow_max_alpha=46,
        primary_text="#3F2316",
        secondary_text="#8A5E4B",
        currency_text="#EA580C",
        accent_color="#F97316",
        progress_track="#24F97316",
        hover_btn_bg="#18EA580C",
        hover_btn_hover_bg="#2EEA580C",
        hover_btn_fg="#6B341E",
        status_pill_bg="#22FB7185",
        dot_colors={
            WorkStatus.WORKING: "#16A34A",
            WorkStatus.LUNCH: "#F59E0B",
            WorkStatus.BEFORE_WORK: "#78716C",
            WorkStatus.AFTER_WORK: "#EA580C",
            WorkStatus.REST_DAY: "#8B5CF6",
            WorkStatus.DEMO: "#EC4899",
        },
        status_labels={
            WorkStatus.WORKING: "招财猫招手中",
            WorkStatus.LUNCH: "猫猫打盹中",
            WorkStatus.BEFORE_WORK: "猫猫待命中",
            WorkStatus.AFTER_WORK: "猫猫下班啦",
            WorkStatus.REST_DAY: "戴墨镜休假",
            WorkStatus.DEMO: "猫猫撒币中",
        },
        stage_style="pet",
        border_style="rounded",
        pill_style=True,
    ),
    "cyber": ThemeSpec(
        key="cyber",
        display_name="红盘行情",
        card_width=336,
        card_height=124,
        shadow_margin=12,
        border_radius=12,
        compact_mode=False,
        bg_top="#F5180B0F",
        bg_bottom="#F60D0608",
        border_color="#58EF4444",
        shadow_rgb=(28, 4, 8),
        shadow_max_alpha=82,
        primary_text="#FFF5F5",
        secondary_text="#FCA5A5",
        currency_text="#FF4D4F",
        accent_color="#EF4444",
        progress_track="#2AEF4444",
        hover_btn_bg="#1EEF4444",
        hover_btn_hover_bg="#38EF4444",
        hover_btn_fg="#FECACA",
        status_pill_bg="#00000000",
        dot_colors={
            WorkStatus.WORKING: "#FF4D4F",
            WorkStatus.LUNCH: "#FBBF24",
            WorkStatus.BEFORE_WORK: "#94A3B8",
            WorkStatus.AFTER_WORK: "#F59E0B",
            WorkStatus.REST_DAY: "#A78BFA",
            WorkStatus.DEMO: "#FF4D4F",
        },
        status_labels={
            WorkStatus.WORKING: "MKT · LIVE",
            WorkStatus.LUNCH: "MKT · PAUSE",
            WorkStatus.BEFORE_WORK: "MKT · PRE",
            WorkStatus.AFTER_WORK: "MKT · CLOSED",
            WorkStatus.REST_DAY: "MKT · OFF",
            WorkStatus.DEMO: "MKT · SIM",
        },
        stage_style="cyber",
        border_style="cyber",
        pill_style=False,
    ),
    "muyu": ThemeSpec(
        key="muyu",
        display_name="电子木鱼",
        card_width=334,
        card_height=128,
        shadow_margin=12,
        border_radius=16,
        compact_mode=False,
        bg_top="#F64D0E12",
        bg_bottom="#F631070A",
        border_color="#90F59E0B",
        shadow_rgb=(35, 5, 5),
        shadow_max_alpha=78,
        primary_text="#FFFBEB",
        secondary_text="#FCD34D",
        currency_text="#FDE047",
        accent_color="#F59E0B",
        progress_track="#2AFDE047",
        hover_btn_bg="#22F59E0B",
        hover_btn_hover_bg="#40F59E0B",
        hover_btn_fg="#FEF3C7",
        status_pill_bg="#2DF59E0B",
        dot_colors={
            WorkStatus.WORKING: "#FDE047",
            WorkStatus.LUNCH: "#FB923C",
            WorkStatus.BEFORE_WORK: "#FCA5A5",
            WorkStatus.AFTER_WORK: "#4ADE80",
            WorkStatus.REST_DAY: "#C4B5FD",
            WorkStatus.DEMO: "#FDE047",
        },
        status_labels={
            WorkStatus.WORKING: "电子木鱼敲击中",
            WorkStatus.LUNCH: "午休闭目养神",
            WorkStatus.BEFORE_WORK: "静待开敲",
            WorkStatus.AFTER_WORK: "今日功德圆满",
            WorkStatus.REST_DAY: "闭关休假中",
            WorkStatus.DEMO: "木鱼演示中",
        },
        stage_style="muyu",
        border_style="lacquer",
        pill_style=True,
    ),
    "stealth": ThemeSpec(
        key="stealth",
        display_name="低调隐身",
        card_width=224,
        card_height=42,
        shadow_margin=8,
        border_radius=9,
        compact_mode=True,
        bg_top="#E21E2024",
        bg_bottom="#E21A1C20",
        border_color="#16FFFFFF",
        shadow_rgb=(0, 0, 0),
        shadow_max_alpha=46,
        primary_text="#AEB5C2",
        secondary_text="#727985",
        currency_text="#7E8694",
        accent_color="#6E7684",
        progress_track="#10FFFFFF",
        hover_btn_bg="#14FFFFFF",
        hover_btn_hover_bg="#28FFFFFF",
        hover_btn_fg="#BCC3CF",
        status_pill_bg="#00000000",
        dot_colors={
            WorkStatus.WORKING: "#5E8B6E",
            WorkStatus.LUNCH: "#8F7D52",
            WorkStatus.BEFORE_WORK: "#646B75",
            WorkStatus.AFTER_WORK: "#7A745C",
            WorkStatus.REST_DAY: "#6E6782",
            WorkStatus.DEMO: "#5C7894",
        },
        status_labels={
            WorkStatus.WORKING: "SYS",
            WorkStatus.LUNCH: "IDLE",
            WorkStatus.BEFORE_WORK: "WAIT",
            WorkStatus.AFTER_WORK: "DONE",
            WorkStatus.REST_DAY: "OFF",
            WorkStatus.DEMO: "SIM",
        },
        stage_style="none",
        border_style="rounded",
        pill_style=False,
    ),
}


def get_theme(key: str) -> ThemeSpec:
    """Return ThemeSpec for the given key, defaulting to 'playful'."""
    return THEMES.get(key, THEMES["playful"])


def next_theme_key(current: str) -> str:
    """Return the next theme key in THEME_ORDER."""
    if current not in THEME_ORDER:
        return THEME_ORDER[0]
    idx = THEME_ORDER.index(current)
    return THEME_ORDER[(idx + 1) % len(THEME_ORDER)]


MENU_QSS = """
QMenu {
    background-color: #1B1E28;
    color: #ECEFF4;
    border: 1px solid #303646;
    border-radius: 8px;
    padding: 5px;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 12px;
}
QMenu::item {
    padding: 6px 22px 6px 14px;
    border-radius: 5px;
}
QMenu::item:selected {
    background-color: #2D3446;
    color: #F8FAFC;
}
QMenu::separator {
    height: 1px;
    background: #2C3242;
    margin: 4px 8px;
}
QMenu::indicator {
    width: 13px;
    height: 13px;
    margin-left: 6px;
}
"""

SETTINGS_DIALOG_QSS = """
QDialog {
    background-color: #141720;
    color: #EDEFF5;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
}
QGroupBox {
    background-color: #1B1F2B;
    border: 1px solid #2A3042;
    border-radius: 10px;
    margin-top: 14px;
    padding: 14px 14px 12px 14px;
    font-weight: 600;
    color: #E8C067;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}
QLabel {
    color: #D2D7E3;
    background: transparent;
}
QDoubleSpinBox, QTimeEdit, QComboBox, QLineEdit {
    background-color: #12151D;
    color: #F5F7FA;
    border: 1px solid #30374B;
    border-radius: 6px;
    padding: 5px 8px;
    min-height: 20px;
}
QDoubleSpinBox:focus, QTimeEdit:focus, QComboBox:focus, QLineEdit:focus {
    border: 1px solid #E8C067;
}
QComboBox QAbstractItemView {
    background-color: #1B1F2B;
    color: #F5F7FA;
    selection-background-color: #2E364A;
    border: 1px solid #30374B;
}
QCheckBox, QRadioButton {
    color: #DCE1EC;
    spacing: 7px;
    background: transparent;
}
QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 8px;
    border: 1.5px solid #525B73;
    background-color: #12151D;
}
QRadioButton::indicator:checked {
    border: 4px solid #E8C067;
    background-color: #12151D;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border-radius: 4px;
    border: 1.5px solid #525B73;
    background-color: #12151D;
}
QCheckBox::indicator:checked {
    border: 1.5px solid #E8C067;
    background-color: #E8C067;
}
QSlider::groove:horizontal {
    height: 5px;
    background: #2A3042;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #E8C067;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #F5F7FA;
    border: 2px solid #E8C067;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 8px;
}
QPushButton {
    background-color: #252B3B;
    color: #EDEFF5;
    border: 1px solid #363F56;
    border-radius: 7px;
    padding: 6px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #30384D;
}
QPushButton#primaryButton {
    background-color: #E8C067;
    color: #141720;
    border: none;
    font-weight: 700;
}
QPushButton#primaryButton:hover {
    background-color: #F0CC7B;
}
"""
