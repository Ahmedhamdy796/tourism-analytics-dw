import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import hashlib

def generate_dim_date(start_date_str, end_date_str):
    """Generate rows for dim_date."""
    start = datetime.strptime(start_date_str, '%Y-%m-%d')
    end = datetime.strptime(end_date_str, '%Y-%m-%d')
    
    date_list = [start + timedelta(days=x) for x in range((end-start).days + 1)]
    
    data = []
    for d in date_list:
        data.append({
            'date_key': int(d.strftime('%Y%m%d')),
            'full_date': d,
            'day_of_week': d.weekday() + 1,
            'day_name': d.strftime('%A'),
            'day_of_month': d.day,
            'month_number': d.month,
            'month_name': d.strftime('%B'),
            'quarter': (d.month - 1) // 3 + 1,
            'year': d.year,
            'is_weekend': d.weekday() >= 5,
            'season_name': 'Unknown' # Can be updated based on month
        })
    
    df = pd.DataFrame(data)
    
    # Simple seasonal logic
    df.loc[df['month_number'].isin([12, 1, 2]), 'season_name'] = 'Winter'
    df.loc[df['month_number'].isin([3, 4, 5]), 'season_name'] = 'Spring'
    df.loc[df['month_number'].isin([6, 7, 8]), 'season_name'] = 'Summer'
    df.loc[df['month_number'].isin([9, 10, 11]), 'season_name'] = 'Autumn'
    
    return df

def transform_sites(stg_sites_df):
    """Clean and prepare dim_site data."""
    # Handle boolean vs string 'True'
    if stg_sites_df['is_valid'].dtype == object:
        df = stg_sites_df[stg_sites_df['is_valid'].astype(str).str.lower() == 'true'].copy()
    else:
        df = stg_sites_df[stg_sites_df['is_valid'] == True].copy()
    
    # Cast types
    df['opening_year'] = pd.to_numeric(df['opening_year'], errors='coerce').fillna(0).astype(int)
    df['daily_capacity'] = pd.to_numeric(df['daily_capacity'], errors='coerce').fillna(0).astype(int)
    df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
    df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')
    
    cols = ['site_id', 'site_name', 'region', 'site_type', 'opening_year', 'daily_capacity', 'latitude', 'longitude']
    return df[cols]

def transform_tourists(stg_tourists_df):
    """Clean and prepare dim_tourist data."""
    if stg_tourists_df['is_valid'].dtype == object:
        df = stg_tourists_df[stg_tourists_df['is_valid'].astype(str).str.lower() == 'true'].copy()
    else:
        df = stg_tourists_df[stg_tourists_df['is_valid'] == True].copy()
    
    # Generate Row Hash for SCD detection
    def get_hash(row):
        cols = ['first_name', 'last_name', 'gender', 'date_of_birth', 'email', 'phone_number', 'country_of_origin']
        val_str = "".join(str(row[c]) for c in cols)
        return hashlib.sha256(val_str.encode()).hexdigest()
        
    df['row_hash'] = df.apply(get_hash, axis=1)
    
    # Rename for DW
    df = df.rename(columns={'country_of_origin': 'country_name'})
    
    # Cast date of birth
    df['date_of_birth'] = pd.to_datetime(df['date_of_birth'], errors='coerce')
    
    cols = ['tourist_id', 'first_name', 'last_name', 'gender', 'date_of_birth', 'email', 'phone_number', 'country_name', 'row_hash']
    return df[cols]

def transform_fact_visits(stg_visits_df, dim_site_map, dim_tourist_map, dim_channel_map):
    """Prepare fact_visits with key lookups."""
    if stg_visits_df['is_valid'].dtype == object:
        df = stg_visits_df[stg_visits_df['is_valid'].astype(str).str.lower() == 'true'].copy()
    else:
        df = stg_visits_df[stg_visits_df['is_valid'] == True].copy()
    
    # Key Mapping
    df['date_key'] = pd.to_datetime(df['visit_date']).dt.strftime('%Y%m%d').astype(int)
    df['site_key'] = df['site_id'].map(dim_site_map)
    df['tourist_key'] = df['tourist_id'].map(dim_tourist_map)
    df['channel_key'] = df['booking_channel'].map(dim_channel_map)
    
    # Cleanup
    df['duration_minutes'] = pd.to_numeric(df['duration_minutes'], errors='coerce').fillna(0).astype(int)
    
    cols = ['date_key', 'site_key', 'tourist_key', 'channel_key', 'visit_id', 'entry_time', 'duration_minutes']
    return df[cols].dropna(subset=['site_key', 'tourist_key']) # Drop rows where lookup failed

def transform_fact_revenue(stg_revenue_df, stg_visits_df, dim_site_map, dim_channel_map):
    """Prepare fact_revenue with lookups."""
    # Join revenue with visits to get site and channel info
    df = stg_revenue_df.merge(stg_visits_df[['visit_id', 'visit_date', 'site_id', 'booking_channel']], on='visit_id', how='left')
    
    df['date_key'] = pd.to_datetime(df['visit_date']).dt.strftime('%Y%m%d').astype(int)
    df['site_key'] = df['site_id'].map(dim_site_map)
    df['channel_key'] = df['booking_channel'].map(dim_channel_map)
    
    # Numeric casts
    for col in ['ticket_revenue', 'souvenir_revenue', 'food_revenue', 'total_revenue']:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
        
    cols = ['date_key', 'site_key', 'channel_key', 'visit_id', 'ticket_revenue', 'souvenir_revenue', 'food_revenue', 'total_revenue', 'payment_method']
    return df[cols].dropna(subset=['site_key'])

def transform_fact_satisfaction(stg_sat_df, stg_visits_df, dim_site_map, dim_tourist_map):
    """Prepare fact_satisfaction."""
    df = stg_sat_df.merge(stg_visits_df[['visit_id', 'visit_date', 'site_id', 'tourist_id']], on='visit_id', how='left')
    
    df['date_key'] = pd.to_datetime(df['visit_date']).dt.strftime('%Y%m%d').astype(int)
    df['site_key'] = df['site_id'].map(dim_site_map)
    df['tourist_key'] = df['tourist_id'].map(dim_tourist_map)
    
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(3).astype(int)
    df['is_recommend'] = df['is_recommend'].map({'True': True, 'False': False, '1': True, '0': False})
    
    cols = ['date_key', 'site_key', 'tourist_key', 'visit_id', 'rating', 'comment', 'is_recommend']
    return df[cols].dropna(subset=['site_key', 'tourist_key'])
