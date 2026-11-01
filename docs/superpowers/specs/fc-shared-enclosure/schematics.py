#!/usr/bin/env python3
"""FC-1 + FC-2 shared-enclosure schematics (schemdraw, SVG backend).

Regenerate:
    <venv>/bin/python docs/superpowers/specs/fc-shared-enclosure/schematics.py

Outputs 1_*.svg .. 4_*.svg beside this file. Design: ../2026-11-01-fc-shared-enclosure-design.md
"""
from pathlib import Path
import traceback
import schemdraw
import schemdraw.elements as elm
from schemdraw.util import Point

schemdraw.use("svg")
OUT = Path(__file__).parent
OUT.mkdir(parents=True, exist_ok=True)


def mosfet_cell():
    with schemdraw.Drawing(file=str(OUT / "1_mosfet_cell.svg"), show=False) as d:
        d.config(fontsize=12, unit=2.0)
        # +V rail / load / flyback above the FET, GND below
        Q = elm.NFet().right().anchor("source").label("Q  N-ch logic-level\nVds ≥ Vload", loc="bottom")
        elm.Ground().at(Q.source)
        # drain up to the load
        elm.Line().at(Q.drain).up().length(1.2)
        d.push()
        load = elm.RBox().up().label("LOAD\nmister / LED / vent")
        elm.Vdd().label("+V  (12 / 24 / 48 V, fused)")
        d.pop()
        # flyback diode parallel with the load (cathode to +V)
        elm.Line().left().length(1.4)
        elm.Diode().up().label("flyback\n(inductive)").length(2.4)
        elm.Line().right().length(1.4).to(load.end)
        # gate drive: GPIO -> Rg -> gate, with Rgs pulldown to GND
        elm.Line().at(Q.gate).left().length(0.4)
        gnode = elm.Dot()
        Rg = elm.Resistor().left().label("Rg 100Ω")
        elm.Tag().left().label("GPIO").at(Rg.end)
        elm.Resistor().down().at(gnode.center).label("Rgs\n10k", loc="bottom")
        elm.Ground()


def fc1_mosfet_board():
    with schemdraw.Drawing(file=str(OUT / "2_fc1_mosfet_board.svg"), show=False) as d:
        d.config(fontsize=11, unit=1.8)
        chans = [
            ("Humidifier", "GPIO27", "Vhum 24/48V", True),
            ("Light", "GPIO18", "+12/24V LED", False),
            ("Vent", "GPIO?? (assign)", "+12V fan", True),
        ]
        x = 0
        for name, gpio, vtap, flyback in chans:
            d.here = (x, 0)
            Q = elm.NFet().right().anchor("source").label(name, loc="bottom")
            elm.Ground().at(Q.source)
            elm.Line().at(Q.drain).up().length(1.0)
            d.push()
            load = elm.RBox().up().label(vtap)
            elm.Vdd().label(vtap)
            d.pop()
            if flyback:
                elm.Line().left().length(1.0)
                elm.Diode().up().length(2.0).label("D", loc="left")
                elm.Line().right().length(1.0).to(load.end)
            elm.Line().at(Q.gate).left().length(0.3)
            elm.Resistor().left().label("100Ω")
            elm.Tag().left().label(gpio)
            x += 5.5
        d += elm.Label().label("FC-1 MOSFET board — ×3 low-side switches, shared GND bus").at((5.5, -3.2))


def fc1_permaproto():
    with schemdraw.Drawing(file=str(OUT / "3_fc1_permaproto.svg"), show=False) as d:
        d.config(fontsize=11, unit=1.6)
        pins = [
            elm.IcPin(name="SDA", side="right", slot="6/6"),
            elm.IcPin(name="SCL", side="right", slot="5/6"),
            elm.IcPin(name="GPIO12", side="right", slot="4/6"),
            elm.IcPin(name="GPIO27", side="right", slot="3/6"),
            elm.IcPin(name="GPIO18", side="right", slot="2/6"),
            elm.IcPin(name="VENT", side="right", slot="1/6"),
            elm.IcPin(name="3V3", side="left", slot="2/2"),
            elm.IcPin(name="GND", side="left", slot="1/2"),
        ]
        pi = elm.Ic(pins=pins, edgepadW=0.5, pinspacing=0.9).label("Pi 4 header", "top")
        d += pi
        # I2C bus + pull-ups + sensors
        sda = elm.Line().right().at(pi.SDA).length(5)
        scl = elm.Line().right().at(pi.SCL).length(5)
        elm.Resistor().up().at(sda.start + Point((1.5, 0))).label("4k7").length(1.2); elm.Vdd().label("3V3")
        elm.Resistor().up().at(scl.start + Point((2.2, 0))).label("4k7").length(1.2); elm.Vdd().label("3V3")
        elm.RBox().right().at(sda.end).label("SHT30\n0x44")
        elm.RBox().right().at(scl.end).label("SCD41\n0x62")
        # fan header
        elm.Line().right().at(pi.GPIO12).length(2)
        elm.RBox().right().label("4-pin fan hdr\n+12V·GND·PWM·tach")
        # gate breakout
        for p in (pi.GPIO27, pi.GPIO18, pi.VENT):
            elm.Line().right().at(p).length(1.5)
            elm.Resistor().right().label("100Ω")
        elm.RBox().right().at(pi.GPIO18 + Point((3.3, 0))).label("→ MOSFET board\ngates 27·18·vent + GND").fill("#eef2ff")
        elm.Ground().at(pi.GND)


def fc2_permaproto():
    with schemdraw.Drawing(file=str(OUT / "4_fc2_permaproto.svg"), show=False) as d:
        d.config(fontsize=11, unit=1.6)
        pins = [
            elm.IcPin(name="GPIO23", side="right", slot="3/3"),
            elm.IcPin(name="GPIO6", side="right", slot="2/3"),
            elm.IcPin(name="GPIO13", side="right", slot="1/3"),
            elm.IcPin(name="3V3", side="left", slot="2/2"),
            elm.IcPin(name="GND", side="left", slot="1/2"),
        ]
        pi = elm.Ic(pins=pins, edgepadW=0.5, pinspacing=1.4).label("Pi 3B+ header", "top")
        d += pi
        # valve via STEMMA MOSFET
        elm.Line().right().at(pi.GPIO23).length(1.2)
        g = elm.Dot()
        elm.Resistor().down().label("10k\npd", loc="bottom").length(1.4); elm.Ground()
        elm.RBox().right().at(g.center).label("STEMMA MOSFET\nAO3406 + 1N4007").fill("#f1f5f9")
        v = elm.RBox().right().label("Valve 12V NC")
        elm.Zener().down().at(v.start).label("15V", loc="bottom").length(1.4); elm.Ground()
        # button RC + zener
        elm.Line().right().at(pi.GPIO6).length(1.0)
        b = elm.Dot()
        elm.Resistor().up().at(b.center).label("10k pu").length(1.3); elm.Vdd().label("3V3")
        elm.Resistor().right().at(b.center).label("1k")
        elm.Capacitor().down().label("100nF", loc="bottom").length(1.3); elm.Ground()
        elm.RBox().right().at(b.center + Point((3.0, 0))).label("→ Bl pair\n5.1V zener\nbutton @ logs").fill("#eef2ff")
        # LED via 2N2222
        elm.Line().right().at(pi.GPIO13).length(0.8)
        elm.Resistor().right().label("1k")
        T = elm.BjtNpn().right().anchor("base").label("2N2222", loc="top")
        elm.Ground().at(T.emitter)
        elm.RBox().up().at(T.collector).label("→ Br pair\nLED @ logs (5V)").fill("#eef2ff")
        elm.Ground().at(pi.GND)


def pictorial_mosfet_cell():
    """Half-size breadboard view of one low-side MOSFET switch channel."""
    import schemdraw.pictorial as pic
    with schemdraw.Drawing(file=str(OUT / "5_pictorial_mosfet_cell.svg"), show=False) as d:
        d.config(fontsize=11)
        bb = pic.Breadboard()
        d += bb
        # transistor: TO-92 stands in for the logic-level MOSFET (real part is TO-220)
        Q = pic.TO92().at(bb.E15)
        d += Q
        # gate series resistor and pulldown
        Rg = pic.Resistor(value=100).at(bb.B8).right()
        d += Rg
        Rgs = pic.Resistor(value=10000).at(bb.A20).down()
        d += Rgs
        # flyback diode and the load (LED stands in for mister/vent/LED)
        D = pic.Diode().at(bb.A26).right()
        d += D
        load = pic.LED().at(bb.H26)
        d += load
        # jumpers (schematic Lines on top of the board)
        elm.Line().at(Q.pin1).to(Rg.end).color("#1d4ed8")          # gate <- Rg
        elm.Line().at(Rg.start).to(bb.B4).color("#1d4ed8")          # Rg <- GPIO jumper
        elm.Line().at(Q.pin1).to(Rgs.start).color("#1d4ed8")        # gate -> pulldown
        elm.Line().at(Rgs.end).to(bb.J20).color("#111")            # pulldown -> gnd rail row
        elm.Line().at(Q.pin3).to(bb.J15).color("#111")            # source -> gnd
        elm.Line().at(Q.pin2).to(D.start).color("#b45309")         # drain -> load return / flyback
        # labels
        elm.Label().at(bb.A2).label("GPIO", halign="right", color="#1d4ed8")
        elm.Label().at(bb.J2).label("GND rail", halign="right")
        elm.Label().at(Q.case_center).label("MOSFET\n(TO-220 real)", ofst=(0, -1.2), fontsize=10)
        elm.Label().at(load.xy).label("load\nmister/LED/vent", ofst=(1.4, 0), fontsize=10, halign="left")
        elm.Label().at(D.center).label("flyback", ofst=(0, 0.6), fontsize=9)


def pictorial_fc2_driver():
    """Half-size breadboard view of FC-2's LED driver + button RC filter."""
    import schemdraw.pictorial as pic
    with schemdraw.Drawing(file=str(OUT / "6_pictorial_fc2_driver.svg"), show=False) as d:
        d.config(fontsize=11)
        bb = pic.Breadboard()
        d += bb
        # LED driver: 2N2222 + base R + LED
        T = pic.TO92().at(bb.E10)
        d += T
        Rb = pic.Resistor(value=1000).at(bb.B4).right()
        d += Rb
        led = pic.LEDGreen().at(bb.A16)
        d += led
        # button RC: pull-up, series R, cap
        Rpu = pic.Resistor(value=10000).at(bb.H4).right()
        d += Rpu
        Rser = pic.Resistor(value=1000).at(bb.H12).right()
        d += Rser
        Ccer = pic.CapacitorCeramic().at(bb.J18).down()
        d += Ccer
        # jumpers
        elm.Line().at(T.pin1).to(Rb.end).color("#16a34a")      # base <- 1k
        elm.Line().at(Rb.start).to(bb.B2).color("#16a34a")      # 1k <- GPIO13
        elm.Line().at(T.pin3).to(bb.J10).color("#111")         # emitter -> GND
        elm.Line().at(T.pin2).to(led.xy).color("#b45309")       # collector -> LED
        # labels
        elm.Label().at(bb.A2).label("GPIO13", halign="right", color="#16a34a")
        elm.Label().at(T.case_center).label("2N2222", ofst=(0, -1.2), fontsize=10)
        elm.Label().at(led.xy).label("button LED\n(5V, Br pair)", ofst=(1.4, 0), halign="left", fontsize=10)
        elm.Label().at(Rpu.start).label("3V3", ofst=(-1.0, 0), halign="right", fontsize=10)
        elm.Label().at(Rser.end).label("→ Bl pair\nbutton @ logs\n(+5.1V zener)", ofst=(1.4, 0), halign="left", fontsize=10)
        elm.Label().at(bb.J20).label("100nF -> GND", ofst=(0, -0.8), fontsize=9)
        elm.Label().at(bb.J2).label("GND rail", halign="right")


def pictorial_fc1_board():
    """Fuller FC-1 breadboard: Pi header block jumpering out to the MOSFET bank + sensors."""
    import schemdraw.pictorial as pic
    with schemdraw.Drawing(file=str(OUT / "7_pictorial_fc1_board.svg"), show=False) as d:
        d.config(fontsize=10)
        bb = pic.Breadboard()
        d += bb
        # Pi header as a labelled block to the left of the board
        pi = elm.RBox(w=2.2, h=6).at(bb.A1).left().fill("#dbeafe").label("Pi 4\nheader", loc="center")
        d += pi
        # three MOSFETs (humidifier / light / vent)
        for i, (col, name, col_hex) in enumerate(
            [(8, "hum 27", "#2563eb"), (16, "light 18", "#2563eb"), (24, "vent ??", "#2563eb")]
        ):
            Q = pic.TO92().at(bb.pin(f"E{col}") if hasattr(bb, "pin") else getattr(bb, f"E{col}"))
            d += Q
            elm.Line().at(getattr(bb, f"B{col-3}")).to(Q.pin1).color(col_hex)
            elm.Line().at(Q.pin3).to(getattr(bb, f"J{col}")).color("#111")
            elm.Label().at(Q.case_center).label(name, ofst=(0, -1.1), fontsize=9)
        # two I2C sensor blocks on the lower half
        s1 = pic.DIP(npins=6).at(bb.F4)
        d += s1
        s2 = pic.DIP(npins=6).at(bb.F14)
        d += s2
        elm.Label().at(s1.center if hasattr(s1, "center") else bb.F4).label("SHT30 0x44", ofst=(0, 1.0), fontsize=9)
        elm.Label().at(bb.F14).label("SCD41 0x62", ofst=(0, 1.0), fontsize=9)
        elm.Label().at(bb.A30).label("fan: 4-pin header (not shown)", halign="left", fontsize=9)


if __name__ == "__main__":
    for fn in (mosfet_cell, fc1_mosfet_board, fc1_permaproto, fc2_permaproto,
               pictorial_mosfet_cell, pictorial_fc2_driver, pictorial_fc1_board):
        try:
            fn()
            print("ok:", fn.__name__)
        except Exception:
            print("FAIL:", fn.__name__)
            traceback.print_exc()
