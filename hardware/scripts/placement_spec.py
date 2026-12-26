"""Single source of truth for board outline and mechanical placement (front view, mm,
origin = top-left corner of the board, x right, y down). Used by build_board.py and
placement_drawing.py. Values agreed with hf-research / ixd-implementation (coordination/BOARD.md)."""

BOARD_W = 76.0
BOARD_H = 120.0
# notch under the ESP32 PCB antenna (left edge, top band), Espressif "antenna outside base board".
# Module is rotated so the antenna points out of the left edge (pcb-electrical suggestion): antenna edge
# to OLED module ~14 mm, to key caps ~21 mm.
NOTCH_W = 6.5
NOTCH_H = 21.5

# key grid: 12x12 tact, 16 mm pitch, A-D column +18 mm from column 3
KEY_COL_X = [13.0, 29.0, 45.0, 63.0]
KEY_ROW_Y = [46.0, 62.0, 78.0, 94.0]
KEY_CAP = 12.0
KEY_LABELS = [["1", "2", "3", "A"], ["4", "5", "6", "B"], ["7", "8", "9", "C"], ["*", "0", "#", "D"]]

# 1.3" 128x64 OLED module (SH1106) on 4-pin header. ASSUMPTION: common module size 35.4 x 33.5 mm,
# glass 34.5 x 23.0 mm, active 29.42 x 14.7 mm; header pins centred on the top edge. Confirm with the
# part pcb-electrical picks.
OLED_MODULE = (35.4, 33.5)
OLED_CENTER = (38.0, 19.75)          # module centre
OLED_ACTIVE = (29.42, 14.7)
OLED_ACTIVE_CENTER = (38.0, 20.0)    # ASSUMPTION: active area centred in module (varies by vendor)

# ESP32-WROOM-32E module on the back side, rotated, antenna end at the left edge over the notch
ESP32_BODY = (0.0, 2.5, 25.6, 20.5)  # x0, y0, x1, y1
ANTENNA = (0.0, 2.5, 6.2, 20.5)
ANTENNA_KEEPOUT_MM = 15.0

MOUNT_HOLES = [(3.9, 39.0), (72.1, 3.9), (3.9, 70.0), (72.1, 70.0), (22.0, 116.1), (72.1, 116.1)]
MOUNT_DRILL = 3.2
MOUNT_PAD = 6.0

# edge-access parts (front-view position of the opening centre, edge, side of PCB)
EDGE_PARTS = {
    "J_AUDIO": dict(edge="top", x=63.0, side="back", what="3.5 mm TRS jack"),
    "J_USB": dict(edge="bottom", x=38.0, side="back", what="USB-C receptacle (charge + data)"),
    "SW_POWER": dict(edge="right", y=107.0, side="back", what="SPDT slide power switch, recessed"),
    "J_SD": dict(edge="left", y=109.0, side="back", what="microSD push-push slot"),
}
LED_CHARGE = (38.0, 113.5)           # front side, under a light pipe / window

# zones on the back side (x0, y0, x1, y1)
ZONES = {
    "digital (ESP32, CH340, SD)": (0.0, 0.0, 30.0, 36.0),
    "audio (DAC + jack)": (44.0, 6.0, 76.0, 36.0),
    "power (USB-C, charger, regulator, battery)": (20.0, 101.0, 76.0, 120.0),
    "storage (SD)": (0.0, 101.0, 18.0, 120.0),
}

# front silkscreen area reserved for aesthetics-market (product block, function labels)
SILK_RESERVED = (3.0, 101.0, 73.0, 112.0)
