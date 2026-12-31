USE retail_warehouse;

CREATE TABLE IF NOT EXISTS fact_sales (
    sales_key BIGINT AUTO_INCREMENT PRIMARY KEY,

    transaction_id VARCHAR(100) NOT NULL,
    line_number INT NOT NULL,

    -- Dimension foreign keys
    customer_key BIGINT NOT NULL,
    product_key BIGINT NOT NULL,
    date_key INT NOT NULL,
    store_key BIGINT NOT NULL,

    -- Sales measures
    quantity INT NOT NULL,
    unit_price DECIMAL(12,2) NOT NULL,
    discount_amount DECIMAL(12,2) DEFAULT 0.00,
    total_amount DECIMAL(14,2) NOT NULL,

    transaction_timestamp DATETIME NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_sales_line (transaction_id, line_number),

    FOREIGN KEY (customer_key)
        REFERENCES dim_customer(customer_key),

    FOREIGN KEY (product_key)
        REFERENCES dim_product(product_key),

    FOREIGN KEY (date_key)
        REFERENCES dim_date(date_key),

    FOREIGN KEY (store_key)
        REFERENCES dim_store(store_key),

    INDEX idx_sales_transaction (transaction_id),
    INDEX idx_sales_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_inventory (
    inventory_key BIGINT AUTO_INCREMENT PRIMARY KEY,

    product_key BIGINT NOT NULL,
    store_key BIGINT NOT NULL,
    date_key INT NOT NULL,

    -- Inventory measures
    opening_stock INT NOT NULL DEFAULT 0,
    received_quantity INT NOT NULL DEFAULT 0,
    sold_quantity INT NOT NULL DEFAULT 0,
    closing_stock INT NOT NULL DEFAULT 0,
    reorder_level INT NOT NULL DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_inventory_snapshot (
        product_key,
        store_key,
        date_key
    ),

    FOREIGN KEY (product_key)
        REFERENCES dim_product(product_key),

    FOREIGN KEY (store_key)
        REFERENCES dim_store(store_key),

    FOREIGN KEY (date_key)
        REFERENCES dim_date(date_key),

    INDEX idx_inventory_date (date_key)
);

CREATE TABLE IF NOT EXISTS fact_attendance (
    attendance_key BIGINT AUTO_INCREMENT PRIMARY KEY,

    employee_key BIGINT NOT NULL,
    store_key BIGINT NOT NULL,
    date_key INT NOT NULL,

    -- Attendance details
    attendance_status VARCHAR(30) NOT NULL,
    check_in_time DATETIME,
    check_out_time DATETIME,

    -- Workforce measures
    working_hours DECIMAL(5,2) DEFAULT 0.00,
    overtime_hours DECIMAL(5,2) DEFAULT 0.00,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_employee_attendance (
        employee_key,
        date_key
    ),

    FOREIGN KEY (employee_key)
        REFERENCES dim_employee(employee_key),

    FOREIGN KEY (store_key)
        REFERENCES dim_store(store_key),

    FOREIGN KEY (date_key)
        REFERENCES dim_date(date_key),

    INDEX idx_attendance_date (date_key)
);
