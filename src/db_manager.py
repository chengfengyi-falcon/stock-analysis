import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
import config


class DatabaseManager:
    def __init__(self, db_config=None):
        cfg = db_config or config.DB_CONFIG
        self.database = cfg['database']
        base_url = f"mysql+pymysql://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}"
        self.base_engine = create_engine(f"{base_url}", echo=False)
        self.engine = create_engine(f"{base_url}/{self.database}", echo=False)

    def create_database(self):
        with self.base_engine.connect() as conn:
            conn.execute(text("COMMIT"))
            conn.execute(
                text(f"CREATE DATABASE IF NOT EXISTS {self.database} "
                     "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            )

    def execute_sql_file(self, filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            sql = f.read()
        statements = [s.strip() for s in sql.split(';') if s.strip()
                      and not s.strip().upper().startswith('USE ')
                      and not s.strip().upper().startswith('DROP DATABASE')
                      and not s.strip().upper().startswith('CREATE DATABASE')]
        with self.engine.connect() as conn:
            for stmt in statements:
                if stmt:
                    conn.execute(text(stmt))
            conn.commit()

    def create_tables(self):
        self.create_database()
        self.execute_sql_file('sql/01_create_tables.sql')

    def insert_stocks(self, df):
        df.to_sql('stocks', self.engine, if_exists='append', index=False)

    def insert_prices(self, df):
        df.to_sql('stock_prices', self.engine, if_exists='append', index=False,
                  chunksize=5000, method='multi')

    def insert_indicators(self, df):
        df.to_sql('indicators', self.engine, if_exists='append', index=False,
                  chunksize=5000, method='multi')

    def get_all_stocks(self):
        return pd.read_sql("SELECT * FROM stocks", self.engine)

    def get_stock_prices(self, stock_id=None):
        if stock_id:
            return pd.read_sql(
                f"SELECT * FROM stock_prices WHERE stock_id = {stock_id} "
                "ORDER BY trade_date", self.engine
            )
        return pd.read_sql(
            "SELECT sp.*, s.symbol, s.name, s.sector "
            "FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            "ORDER BY s.id, sp.trade_date", self.engine
        )

    def get_prices_with_symbols(self):
        return pd.read_sql(
            "SELECT sp.trade_date, s.symbol, sp.close "
            "FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            "ORDER BY sp.trade_date, s.symbol", self.engine
        )

    def get_sector_data(self, sector):
        return pd.read_sql(
            f"SELECT sp.*, s.symbol, s.name, s.sector "
            f"FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            f"WHERE s.sector = '{sector}' ORDER BY s.id, sp.trade_date",
            self.engine
        )

    def get_indicators(self, stock_id):
        return pd.read_sql(
            f"SELECT * FROM indicators WHERE stock_id = {stock_id} "
            "ORDER BY trade_date", self.engine
        )

    def get_stock_prices_range(self, stock_id, start_date, end_date):
        return pd.read_sql(
            "SELECT * FROM stock_prices "
            "WHERE stock_id = %(sid)s AND trade_date >= %(start)s AND trade_date <= %(end)s "
            "ORDER BY trade_date", self.engine,
            params={'sid': stock_id, 'start': start_date, 'end': end_date}
        )

    def get_prices_with_symbols_range(self, start_date, end_date):
        return pd.read_sql(
            "SELECT sp.trade_date, s.symbol, sp.open, sp.high, sp.low, sp.close, sp.volume "
            "FROM stock_prices sp JOIN stocks s ON sp.stock_id = s.id "
            "WHERE sp.trade_date >= %(start)s AND sp.trade_date <= %(end)s "
            "ORDER BY sp.trade_date, s.symbol", self.engine,
            params={'start': start_date, 'end': end_date}
        )

    def get_indicators_range(self, stock_id, start_date, end_date):
        return pd.read_sql(
            "SELECT * FROM indicators "
            "WHERE stock_id = %(sid)s AND trade_date >= %(start)s AND trade_date <= %(end)s "
            "ORDER BY trade_date", self.engine,
            params={'sid': stock_id, 'start': start_date, 'end': end_date}
        )

    def get_date_range(self):
        row = pd.read_sql(
            "SELECT MIN(trade_date) AS min_date, MAX(trade_date) AS max_date "
            "FROM stock_prices", self.engine
        )
        return str(row['min_date'][0])[:10], str(row['max_date'][0])[:10]

    def clear_all_data(self):
        with self.engine.connect() as conn:
            conn.execute(text("DELETE FROM indicators"))
            conn.execute(text("DELETE FROM stock_prices"))
            conn.execute(text("DELETE FROM stocks"))
            conn.commit()
