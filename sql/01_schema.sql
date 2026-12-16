CREATE DATABASE IF NOT EXISTS customer_retention
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE customer_retention;

DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id BIGINT NOT NULL,
    country VARCHAR(100) NULL,
    first_purchase_date DATE NULL,
    last_purchase_date DATE NULL,
    lifetime_revenue DECIMAL(18, 2) NOT NULL DEFAULT 0,
    order_count INT NOT NULL DEFAULT 0,
    PRIMARY KEY (customer_id)
) ENGINE = InnoDB;

CREATE TABLE transactions (
    transaction_id BIGINT NOT NULL AUTO_INCREMENT,
    invoice VARCHAR(30) NOT NULL,
    stock_code VARCHAR(30) NULL,
    description VARCHAR(255) NULL,
    quantity INT NOT NULL,
    invoice_date DATETIME NOT NULL,
    order_date DATE NOT NULL,
    unit_price DECIMAL(12, 4) NOT NULL,
    line_revenue DECIMAL(18, 4) NOT NULL,
    customer_id BIGINT NOT NULL,
    country VARCHAR(100) NULL,
    PRIMARY KEY (transaction_id),
    INDEX idx_transactions_customer (customer_id),
    INDEX idx_transactions_invoice (invoice),
    INDEX idx_transactions_order_date (order_date),
    CONSTRAINT fk_transactions_customer
        FOREIGN KEY (customer_id)
        REFERENCES customers (customer_id)
) ENGINE = InnoDB;
