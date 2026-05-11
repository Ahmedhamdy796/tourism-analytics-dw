import os
import random
import yaml
import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import logging

# Initialize Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Faker
fake = Faker()

def load_config():
    """Load configuration from yaml file."""
    with open('config/config.yaml', 'r') as f:
        return yaml.safe_load(f)

def get_seasonal_weight(date):
    """Return a weight based on seasonality."""
    month = date.month
    day = date.day
    
    # Summer Peak (July, August)
    if month in [7, 8]:
        return 1.8
    # Holiday Peak (December)
    if month == 12:
        return 1.5
    # Ramadan Dip (Approximate dates for 2019-2024)
    # 2019: May 5-Jun 3
    # 2020: Apr 23-May 23
    # 2021: Apr 12-May 12
    # 2022: Apr 2-May 1
    # 2023: Mar 22-Apr 20
    # 2024: Mar 10-Apr 8
    ramadan_periods = [
        (datetime(2019, 5, 5), datetime(2019, 6, 3)),
        (datetime(2020, 4, 23), datetime(2020, 5, 23)),
        (datetime(2021, 4, 12), datetime(2021, 5, 12)),
        (datetime(2022, 4, 2), datetime(2022, 5, 1)),
        (datetime(2023, 3, 22), datetime(2023, 4, 20)),
        (datetime(2024, 3, 10), datetime(2024, 4, 8)),
    ]
    
    for start, end in ramadan_periods:
        if start <= date <= end:
            return 0.4
            
    return 1.0

def generate_sites(config):
    """Generate heritage/tourism sites data."""
    logger.info("Generating sites data...")
    regions = config['data_generation']['regions']
    num_sites = config['data_generation']['num_sites']
    
    sites = []
    for i in range(1, num_sites + 1):
        sites.append({
            'site_id': f"SITE_{i:03d}",
            'site_name': fake.company() + " Heritage Site",
            'region': random.choice(regions),
            'site_type': random.choice(['Museum', 'Ancient Ruins', 'National Park', 'Historic Building', 'Religious Site']),
            'opening_year': random.randint(1800, 2010),
            'daily_capacity': random.randint(500, 5000),
            'latitude': float(fake.latitude()),
            'longitude': float(fake.longitude())
        })
    
    return pd.DataFrame(sites)

def generate_tourists(config):
    """Generate tourist demographics data."""
    logger.info("Generating tourists data...")
    num_tourists = config['data_generation']['num_tourists']
    
    tourists = []
    for i in range(1, num_tourists + 1):
        tourists.append({
            'tourist_id': f"T_{i:06d}",
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'gender': random.choice(['Male', 'Female', 'Other', 'Prefer not to say']),
            'date_of_birth': fake.date_of_birth(minimum_age=18, maximum_age=85),
            'country_of_origin': fake.country(),
            'email': fake.email(),
            'phone_number': fake.phone_number()
        })
    
    return pd.DataFrame(tourists)

def generate_visits_and_revenue(config, sites_df, tourists_df):
    """Generate visit records with seasonal patterns and revenue."""
    logger.info("Generating visits and revenue data (this might take a while)...")
    start_date = datetime.strptime(config['data_generation']['start_date'], '%Y-%m-%d')
    end_date = datetime.strptime(config['data_generation']['end_date'], '%Y-%m-%d')
    num_visits = config['data_generation']['num_visits']
    channels = config['data_generation']['booking_channels']
    
    visits = []
    revenue = []
    satisfaction = []
    
    # Pre-generate some random IDs to speed up
    site_ids = sites_df['site_id'].tolist()
    tourist_ids = tourists_df['tourist_id'].tolist()
    
    current_date = start_date
    delta_days = (end_date - start_date).days
    
    # We'll generate visits by iterating through days to apply seasonality
    visits_per_day_base = num_visits // delta_days
    
    total_generated = 0
    while current_date <= end_date:
        weight = get_seasonal_weight(current_date)
        daily_visits_count = int(visits_per_day_base * weight * random.uniform(0.8, 1.2))
        
        for _ in range(daily_visits_count):
            visit_id = f"V_{total_generated:08d}"
            site_id = random.choice(site_ids)
            tourist_id = random.choice(tourist_ids)
            channel = random.choice(channels)
            
            # Visit Data
            visit_record = {
                'visit_id': visit_id,
                'visit_date': current_date.strftime('%Y-%m-%d'),
                'site_id': site_id,
                'tourist_id': tourist_id,
                'entry_time': f"{random.randint(8, 17):02d}:{random.randint(0, 59):02d}",
                'duration_minutes': random.randint(30, 240),
                'booking_channel': channel
            }
            
            # Add some "dirty" data - missing values
            if random.random() < 0.01: # 1% chance of missing tourist_id
                visit_record['tourist_id'] = np.nan
            if random.random() < 0.005: # 0.5% chance of missing site_id
                visit_record['site_id'] = None
                
            visits.append(visit_record)
            
            # Revenue Data
            ticket_price = random.uniform(10, 150)
            souvenir_spend = random.uniform(0, 200) if random.random() > 0.4 else 0
            food_spend = random.uniform(0, 100) if random.random() > 0.3 else 0
            
            revenue.append({
                'revenue_id': f"R_{total_generated:08d}",
                'visit_id': visit_id,
                'ticket_revenue': ticket_price,
                'souvenir_revenue': souvenir_spend,
                'food_revenue': food_spend,
                'total_revenue': ticket_price + souvenir_spend + food_spend,
                'payment_method': random.choice(['Credit Card', 'Cash', 'Online Wallet', 'Debit Card'])
            })
            
            # Satisfaction Data (not every visitor leaves a review)
            if random.random() > 0.6:
                satisfaction.append({
                    'review_id': f"REV_{total_generated:08d}",
                    'visit_id': visit_id,
                    'rating': random.randint(1, 5),
                    'comment': fake.sentence() if random.random() > 0.5 else "",
                    'is_recommend': random.choice([True, False])
                })
            
            total_generated += 1
            if total_generated >= num_visits * 1.1: # Buffer for extra data
                break
        
        if total_generated >= num_visits * 1.1:
            break
            
        current_date += timedelta(days=1)
        if current_date.day == 1:
            logger.info(f"Progress: Generated up to {current_date.strftime('%Y-%m-%d')}")

    return pd.DataFrame(visits), pd.DataFrame(revenue), pd.DataFrame(satisfaction)

def main():
    config = load_config()
    raw_path = config['paths']['raw_data']
    
    # Create directories if they don't exist
    os.makedirs(raw_path, exist_ok=True)
    
    # Generate Dims
    sites_df = generate_sites(config)
    tourists_df = generate_tourists(config)
    
    # Generate Facts
    visits_df, revenue_df, satisfaction_df = generate_visits_and_revenue(config, sites_df, tourists_df)
    
    # Save to CSV
    logger.info(f"Saving data to {raw_path}...")
    sites_df.to_csv(os.path.join(raw_path, 'sites_raw.csv'), index=False)
    tourists_df.to_csv(os.path.join(raw_path, 'tourists_raw.csv'), index=False)
    visits_df.to_csv(os.path.join(raw_path, 'visits_raw.csv'), index=False)
    revenue_df.to_csv(os.path.join(raw_path, 'revenue_raw.csv'), index=False)
    satisfaction_df.to_csv(os.path.join(raw_path, 'satisfaction_raw.csv'), index=False)
    
    logger.info("Data generation complete!")

if __name__ == "__main__":
    main()
