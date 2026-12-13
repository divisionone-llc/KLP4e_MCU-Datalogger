# 5 V LDO for battery input — design

## Intent
Run the logger unattended for long periods from a 9 V battery or 2× 18650 Li-ion in series
(8.4 V full → 6.0 V empty). Today BT1 feeds Vcc directly, so only a ~5 V source works.

## Goals
- Regulated 5 V Vcc from 6–9.5 V input (16 MHz ATmega needs ≥ 4.5 V).
- Quiescent draw in the µA range, so the regulator doesn't dominate a sleeping logger.
- Survive a reversed battery connection.
- FTDI (J3) / ICSP (J4) 5 V must not backfeed into the battery.

## Non-goals
- Charging or protecting the 18650s (use protected cells or an external BMS).
- Changing the 16 MHz clock, the other connectors or any IC.
- Fixing the other schematic issues found (U4 pin 6, U3 A1/WP, ICSP pinout, duplicate Vcc PWR_FLAG).

## Approaches
1. **MCP1703A-5002 + series Schottky (chosen).** Iq ≈ 2 µA, Vin up to 16 V, 250 mA, SOT-23,
   1 µF ceramics. The diode costs ~0.3 V of headroom, which 2× Li-ion (≥ 6.0 V) can spare.
2. AMS1117-5.0 / LM7805: ~5 mA quiescent, so a 9 V battery (~500 mAh) is gone in days. Rejected.
3. P-MOSFET reverse protection instead of the diode: no drop, but more parts; the drop isn't
   needed back here. Rejected for now.

## Design (decided)
```
BT1+ ──SS14 (A→K)── VIN ──┬── MCP1703 VIN    VOUT ──┬── Vcc (existing net)
                          C_in 1 µF                  C_out 1 µF  (+ existing C5/C1)
BT1− ── GND
```
- U5 `Regulator_Linear:MCP1703Ax-500xxTT`, footprint SOT-23.
- D3 `Diode:SS14`, footprint D_SMA, in series from BT1+ to the regulator input.
- C6 1 µF (input), C7 1 µF (output), 0805 ceramic, X7R, ≥ 16 V.
- BT1+ leaves the Vcc net and gets its own net, `VBAT`; the regulator input side is `VIN`.
- Vcc is now driven by the regulator's power-output pin, so both Vcc PWR_FLAGs must go (a flag
  next to a power output is an ERC error). One moves to `VIN`: its only power pin is the
  regulator's input, and BT1/D3 are passive. `VBAT` has no power pins and needs no flag.
- R7 (D2 power-LED resistor) 330 Ω → 10 kΩ, ~0.3 mA.

## Left to the builder
- Exact placement on the schematic sheet; PCB placement and routing (out of scope for this change).
