"""Warehouse contract derived from Phase 3 output schemas."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Table:
    key: tuple
    required: tuple
    event: bool = False

WELLNESS = ('fatigue','mood','readiness','sleep_duration','sleep_quality','soreness','stress')
TRAINING = ('acwr','atl','ctl28','ctl42','daily_load','monotony','strain','weekly_load')
WHO_KEY = ('indicator_code','country_code','year','dimension_1','dimension_2')
WHO_REQUIRED = (*WHO_KEY,'record_id','dimension_1_type','dimension_2_type','prevalence','lower_bound','upper_bound','source_updated_at')
EVENT = ('player_name','timestamp','athlete_id','possible_exact_duplicate','athlete_id_matches_daily')
CDC_REQUIRED = ('SEQN','age_years','sex_code','bmi','total_cholesterol_mg_dl','systolic_mean_available','diastolic_mean_available','WTINT2YR','WTMEC2YR','SDMVSTRA','SDMVPSU','coronary_heart_disease_history','heart_attack_history')
SCHEMAS = {'soccermon':'sports','cdc':'health','who':'public_health'}
TABLES = {
 'soccermon': {
  'athlete_daily':Table(('date','athlete_id'),('date','athlete_id','team',*WELLNESS,*TRAINING)),
  'game_performance':Table(('source_row_id',),(*EVENT,'team_performance','offensive_performance','defensive_performance'),True),
  'illness':Table(('source_row_id',),(*EVENT,'problems'),True),
  'injury':Table(('source_row_id',),(*EVENT,'type'),True),
  'session_payloads':Table(('athlete_id',),('athlete_id','session_payload_json'))},
 'cdc':{'participants':Table(('SEQN',),CDC_REQUIRED)},
 'who':{n:Table(WHO_KEY,WHO_REQUIRED) for n in ('physical_inactivity','adult_obesity')}
}
# Insertion order defines dependency order for creation; reversed for dropping.
VIEWS = {
 'soccermon':{
  'dim_team': 'SELECT DISTINCT team FROM sports.athlete_daily',
  'dim_athlete': 'SELECT DISTINCT athlete_id, team FROM sports.athlete_daily',
  'dim_date': 'SELECT DISTINCT date FROM sports.athlete_daily',
  'fact_wellness': 'SELECT date, athlete_id, '+', '.join(WELLNESS)+' FROM sports.athlete_daily',
  'fact_training': 'SELECT date, athlete_id, '+', '.join(TRAINING)+' FROM sports.athlete_daily',
  'team_daily_summary': '''SELECT date, team, COUNT(*) AS athlete_day_slots,
    COUNT(fatigue) AS fatigue_reports, AVG(fatigue) AS mean_reported_fatigue,
    COUNT(sleep_duration) AS sleep_reports, AVG(sleep_duration) AS mean_reported_sleep_hours,
    COUNT(daily_load) AS recorded_load_slots, AVG(daily_load) AS mean_recorded_load
    FROM sports.athlete_daily GROUP BY date, team'''
 },
 'cdc':{
  'adult_health': 'SELECT * FROM health.participants WHERE age_years >= 20',
  'adult_health_summary': '''SELECT sex_code, COUNT(*) AS adult_sample_n,
    COUNT(bmi) AS bmi_observed_n, AVG(bmi) AS unweighted_mean_bmi,
    COUNT(coronary_heart_disease_history) AS chd_known_n,
    SUM(CASE WHEN coronary_heart_disease_history = 1 THEN 1 ELSE 0 END) AS chd_reported_yes_n
    FROM health.adult_health GROUP BY sex_code'''
 },
 'who':{
  'fact_prevalence': 'SELECT '+', '.join(WHO_REQUIRED)+' FROM public_health.physical_inactivity UNION ALL SELECT '+', '.join(WHO_REQUIRED)+' FROM public_health.adult_obesity',
  'dim_country': 'SELECT DISTINCT country_code FROM public_health.fact_prevalence',
  'dim_year': 'SELECT DISTINCT year FROM public_health.fact_prevalence',
  'dim_indicator': 'SELECT DISTINCT indicator_code FROM public_health.fact_prevalence'
 }
}
