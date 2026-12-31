USE retail_warehouse;

CREATE TABLE IF NOT EXISTS dim_customer (
    customer_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    customer_name VARCHAR(150) NOT NULL,
    email VARCHAR(150),
    phone VARCHAR(20),
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100),
    customer_segment VARCHAR(50),

    -- SCD Type 2 tracking
    effective_start_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    effective_end_date DATETIME NOT NULL
        DEFAULT '9999-12-31 23:59:59',
    is_current BOOLEAN DEFAULT TRUE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_customer_id (customer_id),
    INDEX idx_customer_current (customer_id, is_current)
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(50) NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(100),
    subcategory VARCHAR(100),
    brand VARCHAR(100),
    unit_price DECIMAL(12,2),

    -- SCD Type 2 tracking
    effective_start_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    effective_end_date DATETIME NOT NULL
        DEFAULT '9999-12-31 23:59:59',
    is_current BOOLEAN DEFAULT TRUE,

    INDEX idx_product_id (product_id),
    INDEX idx_product_current (product_id, is_current)
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    day_number INT NOT NULL,
    day_name VARCHAR(20) NOT NULL,
    week_number INT NOT NULL,
    month_number INT NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter_number INT NOT NULL,
    year_number INT NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_store (
    store_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    store_id VARCHAR(50) NOT NULL,
    store_name VARCHAR(150) NOT NULL,
    store_type VARCHAR(50),
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100),
    region VARCHAR(100),
    opening_date DATE,
    is_active BOOLEAN DEFAULT TRUE,

    -- SCD Type 2 tracking
    effective_start_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    effective_end_date DATETIME NOT NULL
        DEFAULT '9999-12-31 23:59:59',
    is_current BOOLEAN DEFAULT TRUE,

    INDEX idx_store_id (store_id),
    INDEX idx_store_current (store_id, is_current)
);

CREATE TABLE IF NOT EXISTS dim_employee (
    employee_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    employee_id VARCHAR(50) NOT NULL,
    employee_name VARCHAR(150) NOT NULL,
    email VARCHAR(150),
    department VARCHAR(100),
    job_role VARCHAR(100),
    store_id VARCHAR(50),
    joining_date DATE,
    employment_status VARCHAR(30),

    -- SCD Type 2 tracking
    effective_start_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    effective_end_date DATETIME NOT NULL
        DEFAULT '9999-12-31 23:59:59',
    is_current BOOLEAN DEFAULT TRUE,

    INDEX idx_employee_id (employee_id),
    INDEX idx_employee_current (employee_id, is_current)
);
