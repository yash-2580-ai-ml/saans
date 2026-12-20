# Saans — clean-air windows for a Delhi winter

Delhi's winter smog means a parent has to guess when it's safe to take a child outside. Saans answers that with three concrete windows in the next 12 hours, ranked by measured air quality, each with a CPCB band, a plain-English reason, and whether a mask, an inhaler or a car is needed.

## Why
Asthma in children spikes every November in north India. Advice is generic ("avoid the morning"), while AQI swings 200 points across a single day and varies street by street. Saans turns the six CPCB bands into a scheduling decision instead of a number nobody can act on.

## How it works
- Picks the nearest monitoring station to a chosen locality, weighting distance against how stale the reading is.
- Scores each candidate slot on the CPCB band and the trend, not just the raw number.
- Returns three windows with `start`, `band`, `reason`, `take_mask`, `take_inhaler`, `take_car`.
- Falls back to a graded local seed of station readings when the live upstream is unreachable, so it never returns an empty answer.

## AWS
- **Strands Agents** (open-source, runs locally) generates the one-line human reason per window.
- **Mangum** handler so the same FastAPI app runs as a **Lambda** function, ready for a SAM deploy (`infra/template.yaml`).
- **DynamoDB** cache with TTL for station readings.

## Run locally