# Wiring — ESP32-C3 SuperMini + JGA25-370

> ESP32-C3 GPIOs are **3.3 V only** and its ADC saturates at ~3.3 V.
> Never feed 5 V sensor outputs into a GPIO.

> 🔁 This reflects the **current JGA25-370 build**. The original design used an
> ACS712 + resistor divider on the motor supply; that was retired in favour of
> the INA228 (see [`phase1_bringup.md`](phase1_bringup.md), archived).
> **Do not build the ACS712 version.**

## 1. MPU6050 — I2C (vibration)

| MPU6050 | ESP32-C3 | Note |
|---|---|---|
| VCC | 3V3 | **not 5 V** |
| GND | GND | |
| SDA | GPIO0 | onboard pull-ups OK; add 4.7k if bare chip |
| SCL | GPIO1 | same |

## 2. INA228 — current (and bus voltage, measured-but-unused)

| INA228 | ESP32-C3 / supply |
|---|---|
| VIN (logic) | 3V3 |
| GND | GND |
| SDA / SCL | GPIO0 / GPIO1 (shared I2C) |
| VIN+ | supply + (12–14 V) |
| VIN− | L298N +12V |
| VBUS | VIN+ (jumper closed) — voltage is measured but **not** a model input |

High-side measurement through the on-board 15 mΩ shunt. I2C address 0x40.

## 3. JGA25-370 built-in magnetic encoder — speed

| Signal | ESP32-C3 |
|---|---|
| Encoder VCC | 3V3 (check motor datasheet) |
| Encoder GND | GND |
| Encoder OUT (channel A) | GPIO10 (interrupt, FALLING) |

The magnetic encoder sits on the **motor** shaft (before the gearbox) and emits
11 pulses per motor revolution on channel A. The firmware counts rising edges and
computes output-shaft RPM as `pulses * 60000 / (ENCODER_CPR * dt_window)`, so
`ENCODER_CPR` must count **output-shaft** revolutions:

| Quantity | Value | Note |
|---|---|---|
| Encoder PPR (motor shaft) | 11 | channel A only, no ×4 quadrature |
| Gearbox ratio | ~282:1 | 12 V / 27 rpm variant of the JGA25-370 |
| **CPR (output shaft)** | **3102** | = 11 × 282 |

> ⚠️ Earlier revisions used `330` (= 11 × 30, where **30 was the motor's rated
> rpm, not the gear ratio**) and therefore reported speed **9.4x too high**
> (~300 rpm instead of ~30). See
> [`phase15_rpm_units_fix.md`](phase15_rpm_units_fix.md). If you swap the motor for a
> different reduction, re-derive this constant — RPM will be wrong by exactly that
> ratio.

## 4. L298N motor driver

| L298N | ESP32-C3 / supply |
|---|---|
| VCC (logic) | 3V3 |
| GND | **common with ESP32 GND** |
| IN1 / IN2 | GPIO4 / GPIO5 |
| ENA | jumper ON (full speed) |
| +12V | motor supply + (12–14 V, via INA228) |
| GND (power) | supply − / common GND |

## 5. Safety inputs

| Signal | ESP32-C3 | Behaviour |
|---|---|---|
| E-Stop button | GPIO9 (INPUT_PULLUP, to GND) | Latching stop; also tripped by I²t overcurrent |
| Mode switch | GPIO8 (INPUT_PULLUP, to GND) | Manual lockout vs software (MQTT) control |

## 6. INA228 sanity check

1. Wire everything, motor off.
2. Flash firmware, open Serial Monitor @ 115200.
3. `current_mA` ≈ 0 with no load; `voltage_v` should read your 12–14 V rail.

## 7. Motor safety

- Don't stall the motor. For "friction", press **lightly** — the motor must still turn.
- L298N gets hot; ventilate or heatsink.
- 30–60 s per capture, then rest.
- Separate motor supply preferred; **common GND is mandatory**.
