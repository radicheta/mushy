# FC-1 + FC-2 shared enclosure — design

Date: 2026-11-01
Related: MUSHY-172 (FC-2 sprinkler hardware), MUSHY-168 (FC-2 bring-up), MUSHY-171/176 (FC-2 button/LED)
Status: design agreed in brainstorm; build NOT started.

## Intent / why

FC-1's chamber-controller Pi is today a tangle of wires hanging from the
shipping-container ceiling — a reliability and serviceability liability, and
cleaning it up is high priority. FC-2 (log-yard sprinkler) needs deploying for
this summer and already has a micro-ATX PC case + DeepCool PF450 ATX PSU bought
for it (MUSHY-172). Since the lab and the fruiting chamber share the one
container and the two Pis would sit side by side, the two jobs collapse into a
single clean enclosure that houses both.

## Decisions (made in brainstorm)

- **Two Pis, one box — not one Pi running both.** Pi count is not a constraint
  (plenty on hand), so the only upside of a single Pi vanished. Each chamber
  stays an independent host (`172.16.10.5` / `172.16.10.6`), its own SD card,
  its own `fcN/prod` branch, its own failure domain. A crash, wedged I2C bus or
  bad deploy on flaky FC-1 cannot take the summer-critical sprinkler down.
  Software is untouched — this is a physical rehousing only.
- **Split by chamber, not by layer.** Each chamber owns a whole 244×244 mm
  polycarbonate plate (two floors ~5 cm apart). Rationale: with no mains
  switched in the box (below), there is no mains/sensor-bus separation argument
  left, so serviceability wins — pull one chamber's slab without touching the
  other. FC-1 on the lower floor (coolest air for the Pi 4 + camera, shortest
  harness run); FC-2 upper.
- **All switching is low-voltage DC via logic-level MOSFETs. No mains in the
  box except the PF450's own IEC inlet.**
  - Humidifier is a 24 V (possibly 48 V — to confirm) DC mister. Previously the
    Pi switched its 220 V brick input; now switch the **DC output** with a
    MOSFET, brick stays always-on. Removes mains switching entirely.
  - Lights and vent also MOSFET-switched (12/24 V LED, 12 V vent fan). The
    HL-52S relay is NOT used — it would reintroduce mechanical-relay EMI and, if
    the loads were mains, mains in the box.
  - One switching idiom across both chambers (valve, humidifier, light, vent).
- **Shared PF450 powers both Pis and the 12 V loads.** 5 V @ 15 A, 12 V @ 35 A —
  trivially enough for two Pis. Each Pi is fed via its 5 V GPIO header (bypasses
  the onboard polyfuse), so **each Pi gets its own inline fuse**.

## Physical layout

Micro-ATX case. PF450 in its own PSU bay (not on a plate). Two 244×244 mm
polycarbonate backplates on standoffs, ~5 cm apart. Terminal strips hug the
plate edge nearest the rear gland panel so field cables drop straight out with
no crossing over boards. Rear gland panel carries: FC-1 chamber harness, the
humidifier brick leads, FC-2's Cat5e to the logs, and the IEC mains to the PSU.

### FC-1 lower plate
- Pi 4 (85×56), USB/Ethernet edge at a case cut-out (camera USB).
- Perma-Proto: SHT30 (0x44) + SCD41 (0x62) on I2C with pull-ups; the 3 MOSFET
  gate networks; 4-pin fan header.
- MOSFET board ×3 (humidifier, light, vent).
- Fuse + GND-bus block: three fused branches (see below).
- Chamber-harness terminal strip along the gland edge.

### FC-2 upper plate
- Pi 3B+ (85×56).
- Perma-Proto: STEMMA MOSFET driver + 10 k pulldown (valve), button RC
  (10 k pull-up + 1 k/100 nF + 5.1 V zener), 2N2222 LED driver, 15 V zener.
- Fuse + GND-bus block: two fused branches.
- Cat5e terminal strip (O +12 V / G return / Bl button / Br LED) → ~15 m buried
  to the logs.

## Switching — the repeating MOSFET cell

Low-side logic-level N-ch MOSFET per load: `GPIO → Rg 100 Ω → gate`; `Rgs 10 k`
gate→GND (holds off at boot/float); `source → GND bus`; `drain → load return`;
`load high side → its +V tap`; flyback diode across inductive loads (mister,
vent motor). FET `Vds ≥ Vload` (≥ 60 V if the humidifier is 48 V). If a 48 V
FET's gate threshold is too high for a clean 3V3 turn-on, level-shift the gate
from +5/+12 V via a 2N2222.

FC-1 is **×3** MOSFETs (humidifier/light/vent); the fan is 4-pin PWM (own
driver, 25 kHz per `fan_pwm_freq`), no power MOSFET — unless the fan is a 2-wire
12 V fan, then add a 4th MOSFET. FC-2 is ×1 (valve, the STEMMA board).

## Fuse plan (slow-blow / time-lag T on all)

| Floor | Branch | Rating | Notes |
|-------|--------|--------|-------|
| FC-1  | 5 V → Pi 4 | 3.15 A | Pi 4 peaks ~3 A; T rides boot inrush |
| FC-1  | 12 V → fan+light+vent | **size to load** | 2 A if total < ~1.3 A continuous; else 3.15 A, or split the LED onto its own fuse |
| FC-1  | Vhum → mister | **size to load** | ~1.5× mister label A, next standard value (≈1 A if 24 V/0.5 A; ≈3.15 A if 48 V/2 A) |
| FC-2  | 5 V → Pi 3B+ | 3.15 A | same as MUSHY-172 |
| FC-2  | 12 V → valve | 2.5 A | per MUSHY-172 |

## Cutover (disturb the live chamber last and briefly)

1. **Build FC-2 into the box first** (MUSHY-172). New, sim/bench, zero
   production risk — proves out case, PF450, grounding, fusing before FC-1 is
   touched.
2. **Prep FC-1's seat cold, in parallel.** Mount its Pi position, proto, MOSFET
   board, terminals, 5 V fuse. Bench-test with a spare Pi or SD clone in sim.
   Nothing on the ceiling moves yet.
3. **Cutover window** (farmer warned, chamber stable, cool hour): SD image +
   config backup → power down ceiling rig → Pi into the box, chamber harness
   onto the new terminals, power to the PF450 5 V feed (fused), humidifier to
   external supply via the in-box MOSFET → bring up and verify: both I2C
   sensors, humidifier pulse, fan PWM, light, vent, camera, `fc_buffer` on
   `172.16.10.5:8765`, Mission Control telemetry, alerter heartbeat; watch RH
   climb back into the 0.885–0.915 band.
4. **Keep the ceiling rig intact and reversible** until the box runs clean
   24–48 h. Hold the SD image.

## Residual coupling (the one thing the single box adds)

One mains inlet + one PF450 feed both chambers — a PSU death takes both down.
Accepted: fail-safe holds (valve is NC → shuts on power loss; humidifier MOSFET
opens → RH drifts down slowly, no slam). Mitigated by a quality PSU and
per-branch fusing.

## Open items (need the farmer/bench)

- Humidifier **Vdc (24 vs 48)** and its label current → sets the humidifier
  MOSFET Vds and the Vhum fuse.
- Light load (LED watts) and vent fan current → sets the 12 V branch fuse and
  whether the LED wants its own fuse.
- Vent has **no GPIO in `fc_config` yet** — assign a pin and add it.
- Confirm the chamber fan is 4-pin PWM (assumed from 25 kHz) vs 2-wire.
- HL-52S active-low boot behaviour is moot now (relay dropped), but note it if
  it ever comes back for a mains load.

## Non-goals / anti-goals

- Not merging FC-1 and FC-2 onto one Pi (rejected above).
- Not putting any 220 V switching in the box (rejected; MOSFETs on DC).
- Not changing any control software or network identity — physical rehousing
  only. (Adding the vent pin to `fc_config` is the one config touch.)
