#!/usr/bin/env python3
"""Generate the FR4 Deck v2 KiCad 7 schematic (hardware/kicad/fr4-deck.kicad_sch).

Single source of truth for the circuit: the PARTS table below (ref, library symbol, value,
footprint, MPN, LCSC, pin -> net). Every symbol pin is connected by a local net label placed
on the pin end, so the drawing is a "labelled block" schematic: readable per block, and the
connectivity is exact. Unused pins get no-connect flags. PWR_FLAGs mark nets fed from
connectors or charge pumps so ERC can check power pins.

Run:  python3 hardware/scripts/gen_schematic.py
Then: kicad-cli sch erc / export netlist / export pdf (see make_outputs.sh).
Owner of this file: pcb-electrical. Ref designators are stable: add new parts at the end.
"""
import copy, os, re, sys, uuid
from kiutils.symbol import SymbolLib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "kicad", "fr4-deck.kicad_sch")
SYMDIR = "/usr/share/kicad/symbols"
NS = uuid.uuid5(uuid.NAMESPACE_DNS, "fr4-deck.v2")
def uid(s): return str(uuid.uuid5(NS, s))
ROOT_UUID = uid("root")

# ----------------------------------------------------------------------------------------
# Footprints and common parts
FP_R = "Resistor_SMD:R_0603_1608Metric"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"
def R(ref, val, a, b, lcsc="", note=""):
    return dict(ref=ref, sym="Device:R", val=val, fp=FP_R, mpn=f"0603 1% {val}", lcsc=lcsc,
                pins={"1": a, "2": b}, note=note)
def C(ref, val, a, b, lcsc="", fp=FP_C, note="", mpn=None):
    return dict(ref=ref, sym="Device:C", val=val, fp=fp,
                mpn=mpn or f"{'0805' if fp == FP_C0805 else '0603'} X7R/X5R {val}", lcsc=lcsc,
                pins={"1": a, "2": b}, note=note)

# JLC basic passives (numbers from the JLC basic list; marked unverified in the BOM)
L_10K, L_100N, L_1U, L_10U, L_4K7, L_5K1 = "C25804", "C14663", "C15849", "C19702", "C23162", "C23186"
L_100K, L_1K, L_33R, L_2U2, L_4U7, L_22U = "C25803", "C21190", "C23140", "C23630", "C19666", "C45783"

PARTS = []
def add(**k): PARTS.append(k)

# ---------------- Block 1: USB-C input, ESD, charger with power path, battery ----------------
add(ref="J1", sym="Connector:USB_C_Receptacle_USB2.0_16P", val="USB-C (HRO TYPE-C-31-M-12)",
    fp="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", mpn="TYPE-C-31-M-12", lcsc="C165948",
    pins={"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "VBUS_C", "A9": "VBUS_C",
          "B4": "VBUS_C", "B9": "VBUS_C", "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
          "A7": "USB_DM", "B7": "USB_DM", "A8": "NC", "B8": "NC", "S1": "GND"}, block=1)
PARTS += [R("R1", "5.1k", "CC1", "GND", L_5K1, "USB-C sink Rd on CC1"),
          R("R2", "5.1k", "CC2", "GND", L_5K1, "USB-C sink Rd on CC2")]
for p in PARTS[-2:]: p["block"] = 1
add(ref="F1", sym="Device:Polyfuse_Small", val="PTC 1.1A hold 6V", fp="Fuse:Fuse_1206_3216Metric",
    mpn="BSMD1206-110-6V (or equiv. 1206 1.1 A hold)", lcsc="", pins={"1": "VBUS_C", "2": "VBUS"}, block=1)
add(ref="U9", sym="Power_Protection:USBLC6-2SC6", val="USBLC6-2SC6", fp="Package_TO_SOT_SMD:SOT-23-6",
    mpn="USBLC6-2SC6", lcsc="C7519",
    pins={"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "2": "GND", "5": "VBUS"}, block=1)
add(ref="U2", sym="Battery_Management:BQ24074RGT", val="BQ24074RGTR",
    fp="Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm_ThermalVias", mpn="BQ24074RGTR", lcsc="C54313",
    pins={"13": "VBUS", "10": "VSYS", "11": "VSYS", "2": "VBAT", "3": "VBAT", "1": "TS", "4": "GND",
          "5": "VSYS", "6": "GND", "7": "PGOOD_N", "8": "GND", "17": "GND", "9": "CHG_N",
          "12": "ILIM", "14": "TMR", "15": "ITERM", "16": "ISET"}, block=1)
PARTS += [C("C1", "4.7uF 25V", "VBUS", "GND", "", mpn="0603 X5R 4.7uF 25V", note="U2 IN (pin 13)"),
          R("R3", "1.78k", "ISET", "GND", "", "ICHG = 890/R = 0.50 A"),
          R("R4", "1.54k", "ILIM", "GND", "", "IIN max = 1550/R = 1.0 A"),
          R("R5", "49.9k", "TMR", "GND", "", "safety timer: precharge 48 s/k x 49.9k = 40 min, fast 10x"),
          R("R6", "15k", "ITERM", "GND", "", "termination current (verify K_ITERM, see design doc)"),
          C("C2", "10uF", "VSYS", "GND", L_10U, note="U2 OUT (pins 10,11)"),
          C("C3", "4.7uF", "VBAT", "GND", L_4U7, note="U2 BAT (pins 2,3)")]
for p in PARTS[-7:]: p["block"] = 1
add(ref="TH1", sym="Device:Thermistor_NTC", val="10k B3380 NTC", fp="Resistor_SMD:R_0603_1608Metric",
    mpn="NCP18XH103F03RB", lcsc="C77131", pins={"1": "TS", "2": "GND"}, block=1,
    note="place next to battery pocket; senses cell-area temperature for U2 TS")
add(ref="Q1", sym="Transistor_FET:AO3401A", val="AO3401A", fp="Package_TO_SOT_SMD:SOT-23",
    mpn="AO3401A (HUASHUO)", lcsc="C700954", pins={"1": "Q1_G", "2": "VBAT", "3": "VBAT_CONN"}, block=1,
    note="reverse-battery protection, bidirectional when on")
PARTS.append(R("R7", "10k", "Q1_G", "GND", L_10K, "Q1 gate")); PARTS[-1]["block"] = 1
add(ref="J4", sym="Connector_Generic:Conn_01x02", val="Battery JST-PH 2p",
    fp="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", mpn="S2B-PH-SM4-TB(LF)(SN)",
    lcsc="C295747", pins={"1": "VBAT_CONN", "2": "GND"}, block=1)
add(ref="D18", sym="Device:LED", val="LED red 0603 (charge)", fp="LED_SMD:LED_0603_1608Metric",
    mpn="KT-0603R", lcsc="C2286", pins={"2": "LED_CHG_A", "1": "CHG_N"}, block=1, note="top side")
PARTS += [R("R8", "1.5k", "VSYS", "LED_CHG_A", "", "charge LED ~1.6 mA")]
PARTS[-1]["block"] = 1
add(ref="D17", sym="Device:D_Schottky", val="BAT54WS", fp="Diode_SMD:D_SOD-323", mpn="BAT54WS",
    lcsc="C2991936", pins={"2": "CHG_SENSE", "1": "CHG_N"}, block=1,
    note="isolates GPIO33 pull-up from the LED (no glow when 3V3 is off)")
PARTS += [R("R9", "10k", "CHG_SENSE", "+3V3", L_10K), R("R10", "10k", "PGOOD_N", "+3V3", L_10K),
          R("R11", "470k", "VBAT", "VBAT_SENSE", ""), R("R12", "470k", "VBAT_SENSE", "GND", ""),
          C("C4", "100nF", "VBAT_SENSE", "GND", L_100N, note="U1 pin 4 ADC")]
for p in PARTS[-5:]: p["block"] = 1

# ---------------- Block 2: power switch and regulators ----------------
add(ref="SW17", sym="Switch:SW_SPDT", val="Power slide", fp="Button_Switch_SMD:SW_SPDT_PCM12",
    mpn="PCM12SMTR", lcsc="C221841", pins={"1": "VSYS", "2": "PWR_EN", "3": "GND"}, block=2,
    note="switches LDO enables only; charger keeps working when off")
PARTS.append(R("R13", "100k", "PWR_EN", "GND", L_100K)); PARTS[-1]["block"] = 2
add(ref="U3", sym="Regulator_Linear:AP2112K-3.3", val="AP2112K-3.3", fp="Package_TO_SOT_SMD:SOT-23-5",
    mpn="AP2112K-3.3TRG1", lcsc="C51118", pins={"1": "VSYS", "2": "GND", "3": "PWR_EN", "4": "NC", "5": "+3V3"},
    block=2)
PARTS += [C("C5", "10uF", "VSYS", "GND", L_10U, note="U3 VIN"), C("C6", "10uF", "+3V3", "GND", L_10U, note="U3 VOUT")]
for p in PARTS[-2:]: p["block"] = 2
add(ref="U4", sym="Regulator_Linear:LP5907MFX-3.3", val="LP5907MFX-3.3 (DAC)", fp="Package_TO_SOT_SMD:SOT-23-5",
    mpn="LP5907MFX-3.3/NOPB", lcsc="C80670", pins={"1": "VSYS", "2": "GND", "3": "PWR_EN", "4": "NC", "5": "+3V3_DAC"},
    block=2)
add(ref="U5", sym="Regulator_Linear:LP5907MFX-3.3", val="LP5907MFX-3.3 (HP amp)", fp="Package_TO_SOT_SMD:SOT-23-5",
    mpn="LP5907MFX-3.3/NOPB", lcsc="C80670", pins={"1": "VSYS", "2": "GND", "3": "PWR_EN", "4": "NC", "5": "+3V3_HP"},
    block=2)
PARTS += [C("C7", "1uF", "VSYS", "GND", L_1U, note="U4 IN"), C("C8", "1uF", "+3V3_DAC", "GND", L_1U, note="U4 OUT"),
          C("C9", "1uF", "VSYS", "GND", L_1U, note="U5 IN"), C("C10", "1uF", "+3V3_HP", "GND", L_1U, note="U5 OUT")]
for p in PARTS[-4:]: p["block"] = 2

# ---------------- Block 3: ESP32 module, reset/boot ----------------
add(ref="U1", sym="RF_Module:ESP32-WROOM-32E", val="ESP32-WROOM-32E-N4", fp="RF_Module:ESP32-WROOM-32D",
    mpn="ESP32-WROOM-32E-N4", lcsc="C701341",
    pins={"1": "GND", "15": "GND", "38": "GND", "39": "GND", "2": "+3V3", "3": "ESP_EN",
          "4": "VBAT_SENSE", "5": "KEY_ROW2", "6": "KEY_ROW0", "7": "KEY_ROW1", "8": "KEY_COL3",
          "9": "CHG_SENSE", "10": "I2S_LRCK_MCU", "11": "I2S_BCK_MCU", "12": "KEY_COL2", "13": "KEY_COL1",
          "14": "AUDIO_EN", "16": "KEY_COL0", "23": "KEY_ROW3", "24": "BUZZ_DRV", "25": "ESP_IO0",
          "26": "JACK_DET", "27": "PGOOD_N", "28": "I2C_SDA", "29": "SD_CS", "30": "SD_SCK_MCU",
          "31": "SD_MISO", "33": "I2C_SCL", "34": "UART_RX", "35": "UART_TX", "36": "I2S_DIN_MCU",
          "37": "SD_MOSI", "17": "NC", "18": "NC", "19": "NC", "20": "NC", "21": "NC", "22": "NC", "32": "NC"},
    block=3)
PARTS += [C("C11", "22uF", "+3V3", "GND", L_22U, fp=FP_C0805, note="U1 pin 2 bulk"),
          C("C12", "100nF", "+3V3", "GND", L_100N, note="U1 pin 2"),
          R("R14", "10k", "ESP_EN", "+3V3", L_10K, "EN pull-up (Espressif RC)"),
          C("C13", "1uF", "ESP_EN", "GND", L_1U, note="EN delay (Espressif RC)"),
          R("R15", "10k", "ESP_IO0", "+3V3", L_10K, "GPIO0 strap high = normal boot"),
          R("R16", "10k", "AUDIO_EN", "GND", L_10K, "GPIO12 strap low (3.3 V flash) + muted at boot"),
          R("R17", "10k", "BUZZ_DRV", "GND", L_10K, "GPIO2 strap low/float")]
for p in PARTS[-7:]: p["block"] = 3
add(ref="SW18", sym="Switch:SW_Push", val="BOOT", fp="Button_Switch_SMD:SW_SPST_TL3342", mpn="TS-1187A-B-A-B",
    lcsc="C318884", pins={"1": "ESP_IO0", "2": "GND"}, block=3)
add(ref="SW19", sym="Switch:SW_Push", val="RESET", fp="Button_Switch_SMD:SW_SPST_TL3342", mpn="TS-1187A-B-A-B",
    lcsc="C318884", pins={"1": "ESP_EN", "2": "GND"}, block=3)

# ---------------- Block 4: USB-UART + auto-program ----------------
add(ref="U8", sym="Interface_USB:CH340C", val="CH340C", fp="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
    mpn="CH340C", lcsc="C84681",
    pins={"1": "GND", "2": "UART_RX", "3": "UART_TX", "4": "CH_V3", "5": "USB_DP", "6": "USB_DM", "7": "NC",
          "8": "NC", "9": "NC", "10": "NC", "11": "NC", "12": "NC", "13": "CH_DTR", "14": "CH_RTS",
          "15": "GND", "16": "+3V3"}, block=4)
PARTS += [C("C14", "100nF", "+3V3", "GND", L_100N, note="U8 VCC pin 16"),
          C("C15", "100nF", "CH_V3", "GND", L_100N, note="U8 V3 pin 4"),
          R("R18", "0R", "CH_V3", "+3V3", "C21189", "CH340C at 3.3 V: V3 tied to VCC (datasheet)"),
          R("R19", "10k", "CH_DTR", "Q2_B", L_10K), R("R20", "10k", "CH_RTS", "Q3_B", L_10K)]
for p in PARTS[-5:]: p["block"] = 4
add(ref="Q2", sym="Transistor_BJT:MMBT3904", val="MMBT3904", fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3904",
    lcsc="C20526", pins={"1": "Q2_B", "2": "CH_RTS", "3": "ESP_EN"}, block=4)
add(ref="Q3", sym="Transistor_BJT:MMBT3904", val="MMBT3904", fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3904",
    lcsc="C20526", pins={"1": "Q3_B", "2": "CH_DTR", "3": "ESP_IO0"}, block=4)

# ---------------- Block 5: OLED, microSD, buzzer ----------------
add(ref="J3", sym="Connector_Generic:Conn_01x04", val="OLED 1.3in SH1106 I2C", fp="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    mpn="1x4 2.54 mm header (module)", lcsc="C2337", pins={"1": "GND", "2": "+3V3", "3": "I2C_SCL", "4": "I2C_SDA"},
    block=5, note="pin order must match bought module (GND VCC SCL SDA)")
PARTS += [R("R21", "4.7k", "I2C_SDA", "+3V3", L_4K7), R("R22", "4.7k", "I2C_SCL", "+3V3", L_4K7),
          C("C16", "10uF", "+3V3", "GND", L_10U, note="J3 pin 2"), C("C17", "100nF", "+3V3", "GND", L_100N, note="J3 pin 2")]
for p in PARTS[-4:]: p["block"] = 5
add(ref="J5", sym="Connector:Micro_SD_Card_Det_Hirose_DM3AT", val="microSD (Hirose DM3AT)",
    fp="Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5", mpn="DM3AT-SF-PEJM5", lcsc="C114218",
    pins={"1": "SD_DAT2", "2": "SD_CS", "3": "SD_MOSI", "4": "+3V3", "5": "SD_SCK", "6": "GND", "7": "SD_MISO",
          "8": "SD_DAT1", "9": "NC", "10": "NC", "11": "GND"}, block=5)
PARTS += [R("R23", "10k", "SD_CS", "+3V3", L_10K), R("R24", "10k", "SD_MOSI", "+3V3", L_10K),
          R("R25", "10k", "SD_MISO", "+3V3", L_10K), R("R26", "10k", "SD_DAT1", "+3V3", L_10K),
          R("R27", "10k", "SD_DAT2", "+3V3", L_10K), R("R28", "33R", "SD_SCK_MCU", "SD_SCK", L_33R, "SD clock series R at U1"),
          C("C18", "10uF", "+3V3", "GND", L_10U, note="J5 pin 4"), C("C19", "100nF", "+3V3", "GND", L_100N, note="J5 pin 4")]
for p in PARTS[-8:]: p["block"] = 5
add(ref="BZ1", sym="Device:Buzzer", val="CMT-8504-100-SMT", fp="Buzzer_Beeper:MagneticBuzzer_CUI_CMT-8504-100-SMT",
    mpn="CMT-8504-100-SMT-TR", lcsc="C22359707", pins={"1": "BZ_P", "2": "BZ_N"}, block=5)
PARTS += [R("R36", "10R", "+3V3", "BZ_P", "", "limits buzzer peak current / loudness (tune)"),
          R("R37", "1k", "BUZZ_DRV", "Q4_B", L_1K)]
for p in PARTS[-2:]: p["block"] = 5
add(ref="D19", sym="Device:D_Schottky", val="BAT54WS", fp="Diode_SMD:D_SOD-323", mpn="BAT54WS", lcsc="C2991936",
    pins={"1": "BZ_P", "2": "BZ_N"}, block=5, note="buzzer coil flyback")
add(ref="Q4", sym="Transistor_BJT:MMBT3904", val="MMBT3904", fp="Package_TO_SOT_SMD:SOT-23", mpn="MMBT3904",
    lcsc="C20526", pins={"1": "Q4_B", "2": "GND", "3": "BZ_N"}, block=5)

# ---------------- Block 6: audio DAC, headphone amp, jack ----------------
PARTS += [R("R29", "33R", "I2S_BCK_MCU", "I2S_BCK", L_33R, "at U1 pin 11"),
          R("R30", "33R", "I2S_LRCK_MCU", "I2S_LRCK", L_33R, "at U1 pin 10"),
          R("R31", "33R", "I2S_DIN_MCU", "I2S_DIN", L_33R, "at U1 pin 36")]
for p in PARTS[-3:]: p["block"] = 6
add(ref="U6", sym="Audio:PCM5102A", val="PCM5102APWR", fp="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
    mpn="PCM5102APWR", lcsc="C107671",
    pins={"1": "+3V3_DAC", "2": "DAC_CAPP", "3": "GND", "4": "DAC_CAPM", "5": "DAC_VNEG", "6": "DAC_L", "7": "DAC_R",
          "8": "+3V3_DAC", "9": "GND", "10": "GND", "11": "GND", "12": "GND", "13": "I2S_BCK", "14": "I2S_DIN",
          "15": "I2S_LRCK", "16": "GND", "17": "AUDIO_EN", "18": "DAC_LDOO", "19": "GND", "20": "+3V3_DACD"}, block=6)
add(ref="FB1", sym="Device:FerriteBead_Small", val="600R@100MHz", fp="Inductor_SMD:L_0603_1608Metric",
    mpn="GZ1608D601TF", lcsc="C1015", pins={"1": "+3V3", "2": "+3V3_DACD"}, block=6, note="DAC DVDD from digital 3V3")
PARTS += [C("C20", "100nF", "+3V3_DACD", "GND", L_100N, note="U6 DVDD pin 20"),
          C("C21", "2.2uF", "+3V3_DACD", "GND", L_2U2, note="U6 DVDD pin 20"),
          C("C22", "100nF", "+3V3_DAC", "GND", L_100N, note="U6 AVDD pin 8"),
          C("C23", "2.2uF", "+3V3_DAC", "GND", L_2U2, note="U6 AVDD pin 8"),
          C("C24", "100nF", "+3V3_DAC", "GND", L_100N, note="U6 CPVDD pin 1"),
          C("C25", "2.2uF", "+3V3_DAC", "GND", L_2U2, note="U6 CPVDD pin 1"),
          C("C26", "2.2uF", "DAC_CAPP", "DAC_CAPM", L_2U2, note="U6 flying cap pins 2-4"),
          C("C27", "2.2uF", "DAC_VNEG", "GND", L_2U2, note="U6 VNEG pin 5"),
          C("C28", "1uF", "DAC_LDOO", "GND", L_1U, note="U6 LDOO pin 18"),
          R("R32", "1k", "DAC_L", "AMP_INL", L_1K, "attenuator 1k/1k = -6 dB + RC filter"),
          R("R33", "1k", "AMP_INL", "GND", L_1K),
          C("C29", "2.2nF", "AMP_INL", "GND", "C1604", note="RC with R32||R33: fc ~145 kHz"),
          R("R34", "1k", "DAC_R", "AMP_INR", L_1K), R("R35", "1k", "AMP_INR", "GND", L_1K),
          C("C30", "2.2nF", "AMP_INR", "GND", "C1604"),
          C("C31", "2.2uF", "AMP_INL", "TPA_INLP", L_2U2, note="DC block U7 INL+"),
          C("C32", "2.2uF", "GND", "TPA_INLN", L_2U2, note="U7 INL- ground ref"),
          C("C33", "2.2uF", "AMP_INR", "TPA_INRP", L_2U2, note="DC block U7 INR+"),
          C("C34", "2.2uF", "GND", "TPA_INRN", L_2U2, note="U7 INR- ground ref")]
for p in PARTS[-19:]: p["block"] = 6
add(ref="U7", sym="Amplifier_Audio:TPA6132A2RTE", val="TPA6132A2RTER",
    fp="Package_DFN_QFN:WQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm_ThermalVias", mpn="TPA6132A2RTER", lcsc="C69901",
    pins={"1": "TPA_INLN", "2": "TPA_INLP", "3": "TPA_INRP", "4": "TPA_INRN", "5": "HP_R", "6": "GND", "7": "GND",
          "8": "TPA_HPVSS", "9": "TPA_CPN", "10": "GND", "11": "TPA_CPP", "12": "TPA_HPVDD", "13": "AUDIO_EN",
          "14": "+3V3_HP", "15": "GND", "16": "HP_L", "17": "GND"}, block=6)
PARTS += [C("C35", "1uF", "+3V3_HP", "GND", L_1U, note="U7 VDD pin 14"),
          C("C36", "2.2uF", "+3V3_HP", "GND", L_2U2, note="U7 VDD pin 14"),
          C("C37", "1uF", "TPA_CPP", "TPA_CPN", L_1U, note="U7 flying cap pins 11-9"),
          C("C38", "2.2uF", "TPA_HPVDD", "GND", L_2U2, note="U7 HPVDD pin 12"),
          C("C39", "2.2uF", "TPA_HPVSS", "GND", L_2U2, note="U7 HPVSS pin 8"),
          R("R38", "100k", "JACK_DET", "+3V3", L_100K, "jack detect pull-up")]
for p in PARTS[-6:]: p["block"] = 6
add(ref="J2", sym="Connector_Audio:AudioJack3_SwitchT", val="3.5mm TRS jack w/ detect",
    fp="Connector_Audio:Jack_3.5mm_CUI_SJ-3524-SMT_Horizontal", mpn="SJ-3524-SMT-TR", lcsc="",
    pins={"T": "HP_L", "R": "HP_R", "S": "GND", "TN": "JACK_DET"}, block=6)
add(ref="D20", sym="Device:D_TVS", val="ESD 5V bidir", fp="Diode_SMD:D_SOD-523", mpn="ESD5Z5.0T1G (or equiv. bidirectional)",
    lcsc="", pins={"1": "HP_L", "2": "GND"}, block=6)
add(ref="D21", sym="Device:D_TVS", val="ESD 5V bidir", fp="Diode_SMD:D_SOD-523", mpn="ESD5Z5.0T1G (or equiv. bidirectional)",
    lcsc="", pins={"1": "HP_R", "2": "GND"}, block=6)

# ---------------- Block 7: keypad matrix ----------------
KEYS = ["1", "2", "3", "A", "4", "5", "6", "B", "7", "8", "9", "C", "*", "0", "#", "D"]
for r in range(4):
    for c in range(4):
        n = r * 4 + c + 1
        add(ref=f"SW{n}", sym="Switch:SW_Push", val=f"KEY {KEYS[n-1]}", fp="Button_Switch_THT:SW_PUSH-12mm",
            mpn="XUNPU TS-1010DGD-BR04326 (12x12x4.3 mm, 260 gf); alt C318938 12x12x7.3 mm", lcsc="C720424",
            pins={"1": f"KEY_{n}", "2": f"KEY_COL{c}"},
            block=7, note=f"row {r} col {c}; pin pitch 12.5 x 5.0 mm assumed (standard 12x12 THT), datasheet not reachable")
        add(ref=f"D{n}", sym="Device:D_Schottky", val="BAT54WS", fp="Diode_SMD:D_SOD-323", mpn="BAT54WS",
            lcsc="C2991936", pins={"2": f"KEY_ROW{r}", "1": f"KEY_{n}"}, block=7)
PARTS += [R("R39", "10k", "KEY_ROW0", "+3V3", L_10K), R("R40", "10k", "KEY_ROW1", "+3V3", L_10K),
          R("R41", "10k", "KEY_ROW2", "+3V3", L_10K), R("R42", "10k", "KEY_ROW3", "+3V3", L_10K)]
for p in PARTS[-4:]: p["block"] = 7

# Power flags: nets fed from connectors / charge pumps / through passives
PWR_FLAGS = ["GND", "VBUS", "TPA_HPVDD", "TPA_HPVSS", "+3V3_DACD", "VBAT_CONN"]

BLOCK_TITLES = {1: "1  USB-C input, ESD, charger with power path (BQ24074), battery",
                2: "2  Power switch and regulators (no 5 V rail)",
                3: "3  ESP32-WROOM-32E, reset and boot straps",
                4: "4  USB-UART (CH340C) and auto-program",
                5: "5  OLED header, microSD, buzzer",
                6: "6  Audio: PCM5102A DAC, TPA6132A2 headphone amp, jack",
                7: "7  4x4 key matrix (Schottky per key; cols driven low, rows read with pull-ups)"}

# ----------------------------------------------------------------------------------------
_libs = {}
def libsym(libid):
    lib, name = libid.split(":")
    if lib not in _libs:
        _libs[lib] = {s.entryName: s for s in SymbolLib.from_file(f"{SYMDIR}/{lib}.kicad_sym").symbols}
    syms = _libs[lib]
    s = syms[name]
    if s.extends:
        parent = libsym(f"{lib}:{s.extends}")
        flat = copy.deepcopy(parent)
        flat.entryName = name
        for u in flat.units: u.entryName = name
        flat.extends = None
        props = {p.key: p for p in flat.properties}
        for p in s.properties:
            props[p.key] = copy.deepcopy(p)
        flat.properties = list(props.values())
        s = flat
    s = copy.deepcopy(s)
    s.libraryNickname = lib
    return s

def pins_of(sym):
    out = []
    for u in sym.units:
        for p in u.pins:
            out.append(p)
    return out

def is_vertical2(sym):
    ps = pins_of(sym)
    return len(ps) == 2 and all(int(p.position.angle or 0) % 180 == 90 for p in ps)

def xform(px, py, rot):
    """lib pin coords -> schematic offset (y down). rot = symbol angle (CCW, degrees)."""
    if rot == 0: return px, -py
    if rot == 90: return -py, -px
    raise ValueError(rot)

def bbox(sym, rot=0):
    """bbox in lib-style coords (y up) after rotation, for layout."""
    xs, ys = [0], [0]
    for p in pins_of(sym):
        ox, oy = xform(p.position.X, p.position.Y, rot)
        xs.append(ox); ys.append(-oy)
    return min(xs), max(xs), min(ys), max(ys)

def esc(s): return s.replace("\\", "\\\\").replace('"', '\\"')
def g(v): return round(round(v / 1.27) * 1.27, 4)

def main():
    used = {}
    for p in PARTS:
        used.setdefault(p["sym"], libsym(p["sym"]))
    used["power:PWR_FLAG"] = libsym("power:PWR_FLAG")

    refs = [p["ref"] for p in PARTS]
    dup = {r for r in refs if refs.count(r) > 1}
    if dup: sys.exit(f"duplicate refs {dup}")

    items, nets_seen = [], {}
    # sheet: A1 landscape 841 x 594 mm
    X0, Y0, XMAX = 25.4, 30.48, 800.0
    y = Y0
    ys = {}
    for blk in sorted(BLOCK_TITLES):
        ys[blk] = y
        items.append(f'  (text "{esc(BLOCK_TITLES[blk])}" (at {X0} {g(y)} 0)\n'
                     f'    (effects (font (size 2.54 2.54) (thickness 0.508) bold) (justify left bottom))\n'
                     f'    (uuid {uid("t"+str(blk))})\n  )')
        y += 10.16
        x, rowh = X0, 0
        for p in [q for q in PARTS if q["block"] == blk]:
            s = used[p["sym"]]
            rot = 90 if is_vertical2(s) else 0
            x0, x1, y0, y1 = bbox(s, rot)
            labw = g(max(len(n) for n in p["pins"].values()) * 1.1 + 3.81)
            w = (x1 - x0) + 2 * labw + 5.08
            h = (y1 - y0) + (12.7 if rot else 17.78)
            if x + w > XMAX:
                x = X0; y += rowh; rowh = 0
            sx, sy = g(x + labw - x0), g(y + y1 + 5.08)
            place(p, s, sx, sy, items, nets_seen, rot)
            x += w; rowh = max(rowh, h)
        y += rowh + 7.62
    # power flags + notes in the free area right of blocks 3-4
    X0, y = 457.2, ys[3]
    items.append(f'  (text "PWR_FLAG markers (nets fed by connector, charge pump or ferrite)" (at {X0} {g(y)} 0)\n'
                 f'    (effects (font (size 2.54 2.54) (thickness 0.508) bold) (justify left bottom))\n    (uuid {uid("tpf")})\n  )')
    y += 10.16
    for i, net in enumerate(PWR_FLAGS):
        fx, fy = g(X0 + 10 + i * 30.48), g(y + 5.08)
        items.append(symbol_inst("power:PWR_FLAG", f"#FLG{i+1:02d}", "PWR_FLAG", "", fx, fy, used["power:PWR_FLAG"],
                                 extra={}, hide_ref=True))
        items.append(label(net, fx, fy, 270))
    # notes
    y += 20
    for i, line in enumerate(NOTES):
        items.append(f'  (text "{esc(line)}" (at {X0} {g(y + i * 5.08)} 0)\n'
                     f'    (effects (font (size 1.8 1.8)) (justify left bottom))\n    (uuid {uid("note"+str(i))})\n  )')
    # single-pin net check
    lonely = [n for n, c in nets_seen.items() if c < 2 and n not in PWR_FLAGS]
    if lonely: print("WARNING single-connection nets:", lonely)

    libtxt = "\n".join(indent(s.to_sexpr(), 4) for s in used.values())
    sch = f'''(kicad_sch (version 20230121) (generator eeschema)

  (uuid {ROOT_UUID})

  (paper "A1")

  (title_block
    (title "FR4 Deck v2 - main board")
    (date "2026-12-26")
    (rev "A")
    (company "FR4 Deck (owner: Geo Subash)")
    (comment 1 "Generated by hardware/scripts/gen_schematic.py - edit the script, not this file")
    (comment 2 "pcb-electrical. Datasheet references in docs/10-pcb/electrical-design.md")
  )

  (lib_symbols
{libtxt}
  )

{chr(10).join(items)}

  (sheet_instances
    (path "/" (page "1"))
  )
)
'''
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write(sch)
    print("wrote", OUT, len(PARTS), "parts,", len(nets_seen), "nets")

def indent(t, n):
    return "\n".join((" " * n + l) if l.strip() else l for l in t.splitlines())

def label(net, x, y, ang):
    just = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
    return (f'  (label "{esc(net)}" (at {x} {y} {ang}) (fields_autoplaced)\n'
            f'    (effects (font (size 1.27 1.27)) (justify {just} bottom))\n'
            f'    (uuid {uid("lbl"+net+str(x)+str(y))})\n  )')

def symbol_inst(libid, ref, val, fp, x, y, s, extra, hide_ref=False, rot=0):
    props = [("Reference", ref, 0, -2.54 if not hide_ref else 0, hide_ref), ("Value", val, 0, 2.54, hide_ref),
             ("Footprint", fp, 0, 0, True), ("Datasheet", "", 0, 0, True)]
    for k, v in extra.items():
        props.append((k, v, 0, 0, True))
    x0, x1, y0, y1 = bbox(s, rot)
    out = [f'  (symbol (lib_id "{libid}") (at {x} {y} {rot}) (unit 1)',
           f'    (in_bom {"no" if ref.startswith("#") else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp no)',
           f'    (uuid {uid("sym"+ref)})']
    for i, (k, v, dx, dy, hid) in enumerate(props):
        if rot:
            px, py = (x - 2.54, y - 2.54) if k == "Reference" else (x - 2.54, y + 3.81) if k == "Value" else (x, y)
        elif k == "Reference": px, py = x + x0, y - y1 - 1.27
        elif k == "Value": px, py = x + x0, y - y0 + 2.54
        else: px, py = x, y
        out.append(f'    (property "{esc(k)}" "{esc(v)}" (at {round(px,3)} {round(py,3)} {rot})\n'
                   f'      (effects (font (size 1.27 1.27)) (justify left){" hide" if hid else ""})\n    )')
    for p in pins_of(s):
        out.append(f'    (pin "{esc(p.number)}" (uuid {uid("pin"+ref+p.number)}))')
    out.append(f'    (instances\n      (project "fr4-deck"\n        (path "/{ROOT_UUID}"\n'
               f'          (reference "{esc(ref)}") (unit 1)\n        )\n      )\n    )\n  )')
    return "\n".join(out)

def place(p, s, sx, sy, items, nets_seen, rot=0):
    extra = {"MPN": p.get("mpn", ""), "LCSC": p.get("lcsc", "")}
    if p.get("note"): extra["Note"] = p["note"]
    items.append(symbol_inst(p["sym"], p["ref"], p["val"], p["fp"], sx, sy, s, extra, rot=rot))
    pins = pins_of(s)
    bypos = {}
    for pin in pins:
        key = (round(pin.position.X, 3), round(pin.position.Y, 3))
        bypos.setdefault(key, []).append(pin)
    mapped = p["pins"]
    for key, plist in bypos.items():
        nets = {mapped.get(pp.number) for pp in plist} - {None}
        visible = [pp for pp in plist if not pp.hide]
        if not nets:
            if all(pp.electricalType == "no_connect" and pp.hide for pp in plist):
                continue
            sys.exit(f"{p['ref']}: pins {[pp.number for pp in plist]} not mapped")
        if len(nets) > 1:
            sys.exit(f"{p['ref']}: stacked pins {[pp.number for pp in plist]} mapped to different nets {nets}")
        net = nets.pop()
        pin = (visible or plist)[0]
        ox, oy = xform(pin.position.X, pin.position.Y, rot)
        px, py = round(sx + ox, 3), round(sy + oy, 3)
        if net == "NC":
            items.append(f'  (no_connect (at {px} {py}) (uuid {uid("nc"+p["ref"]+pin.number)}))')
            continue
        ang = {0: 180, 180: 0, 90: 270, 270: 90}[(int(pin.position.angle or 0) + rot) % 360]
        items.append(label(net, px, py, ang))
        nets_seen[net] = nets_seen.get(net, 0) + 1
    for num in mapped:
        if num not in {pp.number for pp in pins}:
            sys.exit(f"{p['ref']}: pin {num} not in symbol {p['sym']}")

NOTES = [
    "Design notes (full reasoning and datasheet citations: docs/10-pcb/electrical-design.md)",
    "- No 5 V rail: every load runs from 3.3 V. VSYS = BQ24074 OUT (4.4 V regulated with USB, battery voltage without).",
    "- Three LDOs from VSYS: U3 digital 3V3 (600 mA), U4 quiet DAC rail, U5 headphone-amp rail. Enables on SW17 (charging continues when off).",
    "- One solid ground plane (L2). No split. Keep I2S/SD/USB/keypad return paths out of the DAC/amp corner.",
    "- Straps: GPIO12 pulled low (VDD_SDIO 3.3 V), GPIO2 low, GPIO0 high, GPIO5 high, GPIO15 high via key-row pull-up.",
    "- Battery: use a 1S Li-Po pack WITH its own protection PCB. Q1 blocks a reversed JST lead. Silk '+' at J4 pin 1.",
]

if __name__ == "__main__":
    main()
