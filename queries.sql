-- F1 Hungarian GP 2026 - clean laps in PostgreSQL
--
-- Table `laps` is written by analysis.py (1231 rows, one per clean lap).
-- Column names are snake_case so nothing needs double-quoting.
--
-- Run:  psql "$F1_DB_URL" -f queries.sql


-- ---------------------------------------------------------------------------
-- Q0. Sanity check: does the table match the DataFrame it came from?
-- ---------------------------------------------------------------------------
SELECT count(*)                        AS laps,
       count(DISTINCT driver)          AS drivers,
       round(min(lap_time_sec)::numeric, 3) AS fastest,
       round(max(lap_time_sec)::numeric, 3) AS slowest
FROM laps;


-- ---------------------------------------------------------------------------
-- Q1. Race pace ranking: who was quick over a stint, not over one lap.
--
-- PERCENTILE_CONT is an ordered-set aggregate: it interpolates between the
-- two middle values when the row count is even. This is the SQL twin of
-- groupby('Driver')['LapTimeSec'].agg(['min', 'median', 'count']).
--
-- The HAVING clause drops early retirements (BOT: 12 laps, PER: 19), whose
-- medians are not comparable to a driver with ~60 laps.
-- ---------------------------------------------------------------------------
SELECT driver,
       round(min(lap_time_sec)::numeric, 3) AS best_lap,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec)::numeric, 3)
                                            AS median_pace,
       count(*)                             AS laps
FROM laps
GROUP BY driver
HAVING count(*) >= 30
ORDER BY median_pace;


-- ---------------------------------------------------------------------------
-- Q2. How far each driver's best lap sits below his own median pace.
--
-- A large gap means one flying lap on clear track rather than sustained
-- speed. GAS is 6th by best lap and 11th by median, with a 3.7 s gap.
-- ---------------------------------------------------------------------------
SELECT driver,
       round(min(lap_time_sec)::numeric, 3) AS best_lap,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec)
              - min(lap_time_sec))::numeric, 3) AS gap_to_median
FROM laps
GROUP BY driver
HAVING count(*) >= 30
ORDER BY gap_to_median DESC;


-- ---------------------------------------------------------------------------
-- Q3. Deviation of every lap from its driver's own median.
--
-- This is the SQL twin of groupby(...).transform(...): aggregate within the
-- group, then broadcast the result back onto every row instead of collapsing
-- the group. PARTITION BY is the groupby; OVER is the transform.
--
-- Reproduces the DeltaToMedian column already stored in the table, so the two
-- can be compared directly.
-- ---------------------------------------------------------------------------
SELECT driver,
       lap_number,
       compound,
       lap_time_sec,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec)
              OVER (PARTITION BY driver))::numeric, 3) AS driver_median,
       round((lap_time_sec
              - percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec)
                OVER (PARTITION BY driver))::numeric, 3) AS delta,
       round(delta_to_median::numeric, 3)               AS delta_from_pandas
FROM laps
ORDER BY driver, lap_number;


-- ---------------------------------------------------------------------------
-- Q4. Pace per compound, one row per driver.
--
-- PostgreSQL has no PIVOT; the aggregate FILTER clause does the same job and
-- reads better than AVG(CASE WHEN ... END). NULL means the driver never ran
-- that compound.
--
-- The signs are inconsistent across drivers (SOFT is 2.0 s faster than HARD
-- for GAS, 1.9 s slower than MEDIUM for ALO) because this compares compounds
-- run at different fuel loads and different points in the race.
-- ---------------------------------------------------------------------------
SELECT driver,
       round(avg(lap_time_sec) FILTER (WHERE compound = 'SOFT')::numeric, 3)   AS soft,
       round(avg(lap_time_sec) FILTER (WHERE compound = 'MEDIUM')::numeric, 3) AS medium,
       round(avg(lap_time_sec) FILTER (WHERE compound = 'HARD')::numeric, 3)   AS hard,
       count(*)                                                                AS laps
FROM laps
GROUP BY driver
ORDER BY driver;


-- ---------------------------------------------------------------------------
-- Q5. Degradation without a regression: mean pace deviation by compound and
--     tyre age bucket.
--
-- If wear dominated, avg_delta would rise monotonically within each compound.
-- It does so for HARD and not for SOFT, matching the per-stint slopes
-- (+0.042 vs +0.009 s/lap) and their spreads (std 0.044 vs 0.087).
-- ---------------------------------------------------------------------------
SELECT compound,
       width_bucket(tyre_life, 0, 25, 5)      AS age_bucket,
       min(tyre_life)                         AS from_lap,
       max(tyre_life)                         AS to_lap,
       round(avg(delta_to_median)::numeric, 3) AS avg_delta,
       count(*)                               AS laps
FROM laps
GROUP BY compound, age_bucket
ORDER BY compound, age_bucket;


-- ---------------------------------------------------------------------------
-- Q6. Who populates the long-tyre-life tail.
--
-- Only 18 laps run past 35 laps of tyre life, all of them from two midfield
-- drivers on a one-stop. Their baseline pace, not their rubber, is what lifts
-- the pooled HARD degradation slope.
-- ---------------------------------------------------------------------------
SELECT driver,
       count(*)                                    AS laps,
       round(avg(lap_time_sec)::numeric, 3)        AS mean_time,
       round(avg(delta_to_median)::numeric, 3)     AS mean_delta
FROM laps
WHERE tyre_life > 35
GROUP BY driver
ORDER BY laps DESC;
