# Module 5: SQL Warehouse and Customer Analytics

## Database tool

The project uses **MySQL Workbench** with a MySQL 8.4-compatible database.

`mysql` was not available on the Windows `PATH` in the current terminal, but this
does not prevent database work through MySQL Workbench. Module 5 also provides
a Python/SQLAlchemy loader for transferring cleaned data.

## Warehouse schema

The schema script is [sql/01_schema.sql](../sql/01_schema.sql).

It creates the `customer_retention` database and two tables:

| Table | Purpose |
|---|---|
| `customers` | One row per identified customer |
| `transactions` | One row per positive sales transaction line |

The `transactions.customer_id` column references `customers.customer_id`.

## Analytics

The query file [sql/02_customer_analytics.sql](../sql/02_customer_analytics.sql)
contains queries for:

- Customer lifetime revenue
- Repeat and one-time customer status
- Repeat purchase rate
- Top 20 customers
- Average order value
- Monthly revenue
- Revenue by country

## Loading data

The script [src/load_mysql.py](../src/load_mysql.py) loads cleaned sales into
MySQL using SQLAlchemy and PyMySQL.

Set credentials through environment variables or enter them when prompted:

```powershell
$env:MYSQL_HOST = "127.0.0.1"
$env:MYSQL_PORT = "3306"
$env:MYSQL_DATABASE = "customer_retention"
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "your-password"
.\venv\Scripts\python.exe src\load_mysql.py
```

Do not commit database passwords or environment files.
