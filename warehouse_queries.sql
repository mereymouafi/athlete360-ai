-- Sports: wellness availability and reported fatigue (not all roster slots are active).
SELECT * FROM sports.team_daily_summary ORDER BY date, team LIMIT 20;
SELECT team, COUNT(DISTINCT athlete_id) AS athlete_ids FROM sports.dim_athlete GROUP BY team;
SELECT COUNT(*) AS slots, COUNT(fatigue) AS reports FROM sports.fact_wellness;
-- CDC: unweighted sample descriptive counts, not national prevalence.
SELECT * FROM health.adult_health_summary ORDER BY sex_code;
-- WHO: inspect dimension codes first; never average sexes/ages together.
SELECT DISTINCT indicator_code, dimension_1_type, dimension_1, dimension_2_type, dimension_2
FROM public_health.fact_prevalence ORDER BY 1,2,3,4,5;
SELECT year, indicator_code, dimension_1, dimension_2, prevalence, lower_bound, upper_bound
FROM public_health.fact_prevalence WHERE country_code='MAR' ORDER BY year, indicator_code, dimension_1, dimension_2;
