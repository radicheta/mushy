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


if __name__ == "__main__":
    for fn in (mosfet_cell, fc1_mosfet_board, fc1_permaproto, fc2_permaproto):
        try:
            fn()
            print("ok:", fn.__name__)
        except Exception:
            print("FAIL:", fn.__name__)
            traceback.print_exc()
