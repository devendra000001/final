# Database Integration Guide

## ✅ For Systems with Existing Database

If your boss already has the consumption data in a **database** (MySQL, PostgreSQL, etc.), use this version instead of CSV files.

---

## 🔄 Two Options Available:

### **Option 1: CSV Version** (consumption_api_complete.py)
- Use if data is in CSV/Excel files
- Loads files at startup
- Good for standalone testing

### **Option 2: Database Version** (consumption_api_database.py) ⭐
- Use if data is in MySQL/PostgreSQL database
- Queries database in real-time
- **RECOMMENDED for production**

---

## 🗄️ Database Integration Steps

### **STEP 1: Install Database Driver**

```bash
# For MySQL
pip install pymysql sqlalchemy

# For PostgreSQL
pip install psycopg2-binary sqlalchemy
```

### **STEP 2: Configure Database Connection**

Edit `consumption_api_database.py`:

```python
# DATABASE CONFIGURATION - UPDATE THESE
DB_CONFIG = {
    'host': 'his-database-server.com',   # His database host
    'port': 3306,                        # 3306 for MySQL, 5432 for PostgreSQL
    'database': 'network_consumption',   # His database name
    'user': 'api_user',                  # Database username
    'password': 'secure_password',       # Database password
    'db_type': 'mysql'                   # 'mysql' or 'postgresql'
}
```

### **STEP 3: Configure Table Names**

Tell the API where to find data in his database:

```python
# TABLE NAMES IN HIS DATABASE - UPDATE THESE
TABLE_NAMES = {
    'periods': 'tbl_sanctioned_consumed',    # His periods table
    'primary': 'tbl_primary_consumption',    # His primary table
    'secondary': 'tbl_secondary_consumption' # His secondary table
}
```

### **STEP 4: Configure Column Names**

Map his database columns to what the API expects:

```python
# COLUMN NAMES IN HIS DATABASE - UPDATE THESE
COLUMN_MAPPING = {
    'timestamp': 'recorded_at',          # His timestamp column
    'sanctioned_gb': 'limit_gb',         # His sanctioned limit column
    'consumed_gb': 'actual_consumption', # His consumed column
    'node_id': 'secondary_node_name',    # His node identifier column
    'consumption_gb': 'consumption_gb'   # Consumption in GB
}
```

---

## 📊 Database Schema Requirements

### **Table 1: Periods (Sanctioned vs Consumed)**

Your boss's table should have:
```sql
CREATE TABLE sanctioned_consumed_periods (
    id INT PRIMARY KEY,
    timestamp DATETIME,          -- Time of measurement
    sanctioned_gb DECIMAL(10,2), -- Sanctioned limit
    consumed_gb DECIMAL(10,2),   -- Actual consumption
    -- ... other columns
);
```

**Example data**:
| timestamp           | sanctioned_gb | consumed_gb |
|---------------------|---------------|-------------|
| 2026-11-12 00:00:00 | 1950.00       | 2100.00     |
| 2026-11-12 00:15:00 | 1950.00       | 2150.00     |

### **Table 2: Primary Node Consumption**

```sql
CREATE TABLE consumption_primary (
    id INT PRIMARY KEY,
    timestamp DATETIME,          -- Time of measurement
    consumption_gb DECIMAL(10,2) -- Consumption in GB
    -- ... other columns
);
```

### **Table 3: Secondary Nodes Consumption**

```sql
CREATE TABLE consumption_secondary (
    id INT PRIMARY KEY,
    timestamp DATETIME,          -- Time of measurement
    node_id VARCHAR(50),         -- Node identifier (Secondary-1, Secondary-2, etc.)
    consumption_gb DECIMAL(10,2) -- Consumption in GB
    -- ... other columns
);
```

**Example data**:
| timestamp           | node_id      | consumption_gb |
|---------------------|--------------|----------------|
| 2026-11-12 00:00:00 | Secondary-1  | 51.04          |
| 2026-11-12 00:00:00 | Secondary-2  | 76.50          |
| 2026-11-12 00:00:00 | Secondary-11 | 744.20         |

---

## 🔍 How the API Queries His Database

When an API endpoint is called, it runs SQL queries like:

```sql
-- Get periods data for date range
SELECT 
    timestamp,
    sanctioned_gb,
    consumed_gb
FROM sanctioned_consumed_periods
WHERE timestamp >= '2026-11-12 00:00:00' 
  AND timestamp <= '2026-11-22 23:59:59'
ORDER BY timestamp;

-- Get secondary node consumption
SELECT 
    timestamp,
    node_id,
    consumption_gb
FROM consumption_secondary
WHERE timestamp >= '2026-11-12 00:00:00' 
  AND timestamp <= '2026-11-22 23:59:59'
ORDER BY node_id, timestamp;
```

The API automatically converts his data format into the analysis results!

---

## ⚡ Performance Optimization

### **Add Database Indexes**

His database should have indexes on timestamp columns for fast queries:

```sql
-- Add indexes for performance
CREATE INDEX idx_periods_timestamp ON sanctioned_consumed_periods(timestamp);
CREATE INDEX idx_primary_timestamp ON consumption_primary(timestamp);
CREATE INDEX idx_secondary_timestamp ON consumption_secondary(timestamp);
CREATE INDEX idx_secondary_node ON consumption_secondary(node_id, timestamp);
```

### **Connection Pooling**

For high traffic, configure connection pooling:

```python
from sqlalchemy.pool import QueuePool

engine = create_engine(
    connection_string,
    poolclass=QueuePool,
    pool_size=10,          # Keep 10 connections open
    max_overflow=20,       # Allow 20 extra connections
    pool_pre_ping=True     # Test connections before using
)
```

---

## 🧪 Testing Database Connection

Create a test script `test_db_connection.py`:

```python
from sqlalchemy import create_engine
import pandas as pd

# His database config
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'database': 'network_consumption',
    'user': 'username',
    'password': 'password'
}

# Test connection
try:
    connection_string = f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    engine = create_engine(connection_string)
    
    # Try a simple query
    query = "SELECT COUNT(*) as count FROM sanctioned_consumed_periods"
    result = pd.read_sql(query, engine)
    
    print(f"✅ Database connection successful!")
    print(f"   Periods table has {result['count'][0]} rows")
    
except Exception as e:
    print(f"❌ Database connection failed: {e}")
```

---

## 📋 Complete Integration Checklist

**For Your Boss**:

- [ ] Identify database type (MySQL/PostgreSQL)
- [ ] Provide database credentials (host, user, password)
- [ ] Identify table names for periods, primary, and secondary data
- [ ] Map column names to API requirements
- [ ] Install database driver (`pip install pymysql sqlalchemy`)
- [ ] Update `consumption_api_database.py` with his configuration
- [ ] Test database connection
- [ ] Add database indexes for performance
- [ ] Run the API: `python consumption_api_database.py`
- [ ] Test one endpoint to verify data loads correctly

---

## 🔄 Migration: CSV → Database Version

| Feature | CSV Version | Database Version |
|---------|-------------|------------------|
| **Data Source** | CSV files | MySQL/PostgreSQL |
| **Data Loading** | At startup (3 sec) | Per request (< 100ms) |
| **Updates** | Requires restart | Real-time |
| **Scalability** | Limited by RAM | Database handles it |
| **Best For** | Testing, Demos | Production |

---

## 🎯 Advantages of Database Version

✅ **Real-time Data**: Always queries latest data  
✅ **No File Updates**: Data updates in database automatically available  
✅ **Scalability**: Can handle years of data  
✅ **Performance**: Database indexes optimize queries  
✅ **Concurrent Users**: Database handles multiple API requests  
✅ **Data Security**: Database authentication & permissions  

---

## 🚀 Starting the Database Version

```bash
# Update config in consumption_api_database.py first!
python consumption_api_database.py
```

**Server starts at**: http://localhost:5000

**All 10 endpoints work exactly the same**, just pulling data from database instead of files!

---

## ⚠️ Common Issues & Solutions

### **Issue 1**: "Access denied for user"
**Solution**: Check database username and password in `DB_CONFIG`

### **Issue 2**: "Unknown database"
**Solution**: Verify database name exists. Run `SHOW DATABASES;` in MySQL

### **Issue 3**: "Table doesn't exist"
**Solution**: Check table names in `TABLE_NAMES`. Run `SHOW TABLES;` to list tables

### **Issue 4**: "Column not found"
**Solution**: Check column names in `COLUMN_MAPPING`. Run `DESCRIBE table_name;` to see columns

### **Issue 5**: "No data returned"
**Solution**: Check if data exists for requested date range. Run test query:
```sql
SELECT MIN(timestamp), MAX(timestamp) FROM sanctioned_consumed_periods;
```

---

## 📞 Summary

**Tell your boss**:

"If your consumption data is already in a database (MySQL/PostgreSQL), I can connect the API directly to it. Just provide:
1. Database host and credentials
2. Table names where consumption data is stored
3. Column names for timestamp, consumption, node IDs

The API will query your database in real-time and return analytics via REST endpoints. No CSV files needed!"

---

**Use `consumption_api_database.py` instead of `consumption_api_complete.py` for database integration!**
