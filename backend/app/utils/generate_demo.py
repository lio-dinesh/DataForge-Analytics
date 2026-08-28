import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

def generate_demo_dataset(output_path: Path, num_records: int = 1200):
    np.random.seed(42)
    random.seed(42)

    categories = ["Electronics", "Fashion", "Home & Kitchen", "Books", "Sports", "Beauty"]
    category_variations = {
        "Electronics": ["Electronics", "electronics", "ELECTRONICS", "Electronics "],
        "Fashion": ["Fashion", "fashion", "FASHION", " Fashion"],
        "Home & Kitchen": ["Home & Kitchen", "home & kitchen", "Home &amp; Kitchen", "HOME & KITCHEN"],
        "Books": ["Books", "books", "BOOKS"],
        "Sports": ["Sports", "sports", "SPORTS"],
        "Beauty": ["Beauty", "beauty", "BEAUTY"]
    }

    products_by_category = {
        "Electronics": [("Wireless Headphones", 120.0), ("Smart Watch", 250.0), ("4K Ultra Monitor", 450.0), ("USB-C Docking Hub", 75.0), ("Mechanical Keyboard", 110.0), ("Smartphone Pro", 999.0)],
        "Fashion": [("Cotton Crewneck T-Shirt", 28.0), ("Slim Fit Denim Jeans", 65.0), ("Waterproof Winter Jacket", 140.0), ("Classic Leather Belt", 35.0), ("Running Sneakers", 89.0)],
        "Home & Kitchen": [("Espresso Coffee Maker", 199.0), ("Non-stick Cookware Set", 129.0), ("Air Purifier HEPA", 179.0), ("Stainless Steel Blender", 85.0), ("Ceramic Dinner Set", 60.0)],
        "Books": [("Python for Data Science", 45.0), ("Designing Data Systems", 58.0), ("Machine Learning in Action", 50.0), ("Atomic Habits", 22.0), ("The Pragmatic Programmer", 48.0)],
        "Sports": [("Yoga Mat Extra Thick", 32.0), ("Adjustable Dumbbells Set", 180.0), ("Hydration Water Bottle", 24.0), ("Resistance Bands Set", 19.0), ("Trail Running Shoes", 115.0)],
        "Beauty": [("Hydrating Face Serum", 42.0), ("Daily Mineral Sunscreen", 28.0), ("Organic Argan Hair Oil", 34.0), ("Moisturizing Cream", 38.0)]
    }

    regions = ["North America", "Europe", "Asia-Pacific", "Latin America", "Middle East"]
    genders = ["Male", "male", "M", "MALE", "Female", "female", "F", "Other", "Non-Binary"]
    payment_methods = ["Credit Card", "Debit Card", "PayPal", "Bank Transfer", "UPI", "Cash on Delivery"]
    channels = ["Direct Web", "Mobile App", "Social Ad", "Organic Search", "Email Campaign"]

    start_date = datetime(2025, 1, 1)
    
    records = []
    
    for i in range(1, num_records + 1):
        order_id = f"ORD-2025-{10000 + i}"
        cust_num = random.randint(100, 450)
        customer_id = f"CUST-{cust_num:04d}"
        
        # Pick standard category and variant
        cat_key = random.choice(categories)
        cat_val = random.choice(category_variations[cat_key])
        
        prod_tuple = random.choice(products_by_category[cat_key])
        product_name = prod_tuple[0]
        base_unit_price = prod_tuple[1]
        
        # Quantity
        qty = np.random.choice([1, 2, 3, 4, 5, 8], p=[0.55, 0.25, 0.10, 0.05, 0.03, 0.02])
        
        # Unit price string variations (some with $, some commas)
        if random.random() < 0.15:
            unit_price_str = f"${base_unit_price:,.2f}"
        elif random.random() < 0.10:
            unit_price_str = f"{base_unit_price:,.2f}"
        else:
            unit_price_str = str(base_unit_price)
            
        discount_rate = random.choice([0.0, 0.05, 0.10, 0.15, 0.20, 0.25])
        
        # Discount string variations (e.g. "15%", "0.15")
        if random.random() < 0.25 and discount_rate > 0:
            discount_val = f"{int(discount_rate * 100)}%"
        else:
            discount_val = str(discount_rate)
            
        calc_revenue = round(qty * base_unit_price * (1.0 - discount_rate), 2)
        # Margin 20% - 45%
        profit_margin = random.uniform(0.18, 0.42)
        calc_profit = round(calc_revenue * profit_margin, 2)
        
        # Dates
        days_offset = random.randint(0, 400)
        curr_date = start_date + timedelta(days=days_offset)
        if random.random() < 0.20:
            date_str = curr_date.strftime("%Y/%m/%d")
        elif random.random() < 0.15:
            date_str = curr_date.strftime("%d-%m-%Y")
        else:
            date_str = curr_date.strftime("%Y-%m-%d")
            
        age = random.randint(19, 72)
        gender = random.choice(genders)
        region = random.choice(regions)
        pm = random.choice(payment_methods)
        channel = random.choice(channels)
        rating = random.choice([1, 2, 3, 4, 5, 5, 4, 5])
        
        # Intentional anomalies insertion
        # 1. Missing Customer Age (3.5%)
        if random.random() < 0.035:
            age = np.nan
        # 2. Missing Discount (2%)
        if random.random() < 0.02:
            discount_val = np.nan
        # 3. Missing Payment Method (1.8%)
        if random.random() < 0.018:
            pm = np.nan
        # 4. Missing Rating (4%)
        if random.random() < 0.04:
            rating = np.nan
            
        # 5. Invalid values
        if random.random() < 0.012:
            qty = -1 * abs(qty)  # Negative quantity
        if random.random() < 0.008:
            calc_revenue = -1 * abs(calc_revenue) # Negative revenue
        if random.random() < 0.01 and not pd.isna(age):
            age = random.choice([-8, 260, 0]) # Impossible age
        if random.random() < 0.006:
            date_str = "2025-02-31" # Invalid calendar date
            
        # 6. Outliers (0.8%)
        if random.random() < 0.008:
            qty = random.randint(80, 150) # extreme bulk purchase
            calc_revenue = round(qty * base_unit_price, 2)
            calc_profit = round(calc_revenue * 0.35, 2)

        records.append({
            "order_id": order_id,
            "order_date": date_str,
            "customer_id": customer_id,
            "customer_age": age,
            "gender": gender,
            "category": cat_val,
            "product_name": product_name,
            "quantity": qty,
            "unit_price": unit_price_str,
            "discount": discount_val,
            "revenue": calc_revenue,
            "profit": calc_profit,
            "payment_method": pm,
            "region": region,
            "acquisition_channel": channel,
            "customer_rating": rating
        })

    df = pd.DataFrame(records)
    
    # 7. Add Duplicate Rows (approx 35 duplicate rows)
    dup_indices = random.sample(range(len(df)), 35)
    duplicates = df.iloc[dup_indices].copy()
    df = pd.concat([df, duplicates], ignore_index=True)
    
    # Shuffle slightly
    df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Generated demo dataset with {len(df)} rows at {output_path}")

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "demo_sales.csv"
    generate_demo_dataset(out)
