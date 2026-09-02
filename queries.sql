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
-- pandas: groupby('Driver')['LapTimeSec'].transform('median') — aggregate
-- within the group, then broadcast back onto every row.
--
-- There is no direct window-function twin here. PostgreSQL does not allow
-- ordered-set aggregates (percentile_cont, percentile_disc, mode) to take an
-- OVER clause: "ERROR: OVER is not supported for ordered-set aggregate
-- percentile_cont" (SQLSTATE 0A000). Oracle and SQL Server do allow it; this
-- is a PostgreSQL limitation, open as a feature request since 9.4.
--
-- So the broadcast is done by hand: aggregate in a CTE, join back on the
-- partition key. For a plain aggregate the OVER form would work directly,
-- e.g. avg(lap_time_sec) OVER (PARTITION BY driver) — see Q7.
--
-- Reproduces the delta_to_median column already stored by pandas, so the two
-- can be compared column to column.
-- ---------------------------------------------------------------------------
WITH med AS (
    SELECT driver,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec) AS driver_median
    FROM laps
    GROUP BY driver
)
SELECT l.driver,
       l.lap_number,
       l.compound,
       l.lap_time_sec,
       round(m.driver_median::numeric, 3) AS driver_median,
       round((l.lap_time_sec - m.driver_median)::numeric, 3) AS delta,
       round(l.delta_to_median::numeric, 3) AS delta_from_pandas
FROM laps l
JOIN med m USING (driver)
ORDER BY l.driver, l.lap_number;


-- ---------------------------------------------------------------------------
-- Q4. Pace per compound, one row per driver.
--
-- PostgreSQL has no PIVOT; the aggregate FILTER clause does the same job and
-- reads better than CASE WHEN. FILTER goes after WITHIN GROUP. Median, not
-- mean, to match pivot_table(aggfunc='median') in analysis.py. NULL means the
-- driver never ran that compound.
--
-- The signs are inconsistent across drivers (SOFT is 2.0 s faster than HARD
-- for GAS, 1.9 s slower than MEDIUM for ALO) because this compares compounds
-- run at different fuel loads and different points in the race.
-- ---------------------------------------------------------------------------
SELECT driver,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec) FILTER (WHERE compound = 'SOFT')::numeric, 3) AS soft,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec) FILTER (WHERE compound = 'MEDIUM')::numeric, 3) AS medium,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY lap_time_sec) FILTER (WHERE compound = 'HARD')::numeric, 3) AS hard,
       count(*) AS laps
FROM laps
GROUP BY driver
ORDER BY driver;


-- ---------------------------------------------------------------------------
-- Q5. Degradation without a regression: mean pace deviation by compound and
-- tyre age bucket. delta_to_median centres each driver on his own pace, so a
-- slow car does not lift a bucket by itself.
--
-- The HARD curve is not monotone. It climbs from -0.73 s at 2-4 laps of tyre
-- life to -0.15 s at 15-19, falls back to -0.64 s at 25-29, then jumps to
-- +1.74 s at 40-44. The early climb is wear on top of a negative baseline left
-- by fuel burn. The dip rests on 34 laps and is not worth reading as a trend.
-- The late jump is the two one-stop stints and is the only large effect here.
--
-- This is the shape a single slope per stint cannot represent: roughly flat
-- for thirty laps, then steep. Averaging the two regimes into one line is what
-- makes the linear fit understate late-stint loss.
-- ---------------------------------------------------------------------------
SELECT compound,
       width_bucket(tyre_life, 0, 50, 10)      AS age_bucket,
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


-- ---------------------------------------------------------------------------
-- Q7. Window functions proper: the case where OVER does work.
--
-- avg() is a plain aggregate, so it takes an OVER clause directly — this is
-- the exact transform() analogue that percentile_cont could not provide in Q3.
--
-- roll3 is a 3-lap trailing mean within a stint: the frame clause is what
-- makes it trailing rather than whole-partition. Without ROWS BETWEEN, an
-- ORDER BY inside OVER defaults to RANGE UNBOUNDED PRECEDING AND CURRENT ROW,
-- i.e. a running mean, not a rolling one.
--
-- diff_prev is lap-to-lap change; it is NULL on the first lap of each stint,
-- which is correct — there is no previous lap to compare against.
-- ---------------------------------------------------------------------------
SELECT driver,
       stint,
       lap_number,
       compound,
       lap_time_sec,
       row_number() OVER (PARTITION BY driver ORDER BY lap_time_sec) AS rn_by_pace,
       round(avg(lap_time_sec) OVER (PARTITION BY driver)::numeric, 3) AS driver_mean,
       round(avg(lap_time_sec) OVER (PARTITION BY driver, stint
                                     ORDER BY lap_number
                                     ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)::numeric, 3)
           AS roll3,
       round((lap_time_sec - lag(lap_time_sec) OVER (PARTITION BY driver, stint
                                                     ORDER BY lap_number))::numeric, 3)
           AS diff_prev
FROM laps
ORDER BY driver, stint, lap_number;