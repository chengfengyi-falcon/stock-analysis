CREATE DATABASE IF NOT EXISTS stock_analysis
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE stock_analysis;

DROP TABLE IF EXISTS indicators;
DROP TABLE IF EXISTS stock_prices;
DROP TABLE IF EXISTS stocks;

CREATE TABLE stocks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    symbol VARCHAR(10) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    sector VARCHAR(50) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE stock_prices (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    trade_date DATE NOT NULL,
    open DECIMAL(10,2) NOT NULL,
    high DECIMAL(10,2) NOT NULL,
    low DECIMAL(10,2) NOT NULL,
    close DECIMAL(10,2) NOT NULL,
    volume BIGINT NOT NULL,
    UNIQUE KEY uq_stock_date (stock_id, trade_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(id)
) ENGINE=InnoDB;

CREATE TABLE indicators (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    stock_id INT NOT NULL,
    trade_date DATE NOT NULL,
    ma_5 DECIMAL(10,2),
    ma_10 DECIMAL(10,2),
    ma_20 DECIMAL(10,2),
    ma_60 DECIMAL(10,2),
    macd DECIMAL(10,4),
    `signal` DECIMAL(10,4),
    histogram DECIMAL(10,4),
    rsi DECIMAL(10,4),
    bb_upper DECIMAL(10,2),
    bb_middle DECIMAL(10,2),
    bb_lower DECIMAL(10,2),
    UNIQUE KEY uq_indicator_date (stock_id, trade_date),
    FOREIGN KEY (stock_id) REFERENCES stocks(id)
) ENGINE=InnoDB;
