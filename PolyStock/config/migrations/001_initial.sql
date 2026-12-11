CREATE TABLE users (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email text NOT NULL UNIQUE CHECK (email = lower(email)),
    name text NOT NULL,
    password_hash text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE categories (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE
);

CREATE TABLE products (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku text NOT NULL UNIQUE,
    name text NOT NULL,
    description text NOT NULL DEFAULT '',
    category_id bigint NOT NULL REFERENCES categories,
    cost_cents integer NOT NULL CHECK (cost_cents >= 0),
    price_cents integer NOT NULL CHECK (price_cents >= 0),
    stock integer NOT NULL DEFAULT 0 CHECK (stock >= 0),
    threshold integer NOT NULL CHECK (threshold >= 0),
    active boolean NOT NULL DEFAULT true
);

CREATE TABLE suppliers (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    email text NOT NULL,
    phone text NOT NULL DEFAULT '',
    active boolean NOT NULL DEFAULT true
);

CREATE TABLE product_suppliers (
    product_id bigint NOT NULL REFERENCES products,
    supplier_id bigint NOT NULL REFERENCES suppliers,
    PRIMARY KEY (product_id, supplier_id)
);
CREATE INDEX product_suppliers_supplier_idx ON product_suppliers (supplier_id);

CREATE TABLE sales (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    external_ref text UNIQUE,
    sold_on date NOT NULL DEFAULT current_date,
    source text NOT NULL CHECK (source IN ('manual', 'import', 'demo')),
    user_id bigint REFERENCES users
);
CREATE INDEX sales_sold_on_idx ON sales (sold_on, id);

CREATE TABLE sale_items (
    sale_id bigint NOT NULL REFERENCES sales,
    product_id bigint NOT NULL REFERENCES products,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_cents integer NOT NULL CHECK (unit_cents >= 0),
    PRIMARY KEY (sale_id, product_id)
);
CREATE INDEX sale_items_product_idx ON sale_items (product_id, sale_id);

CREATE TABLE stock_movements (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id bigint NOT NULL REFERENCES products,
    delta integer NOT NULL CHECK (delta <> 0),
    note text NOT NULL,
    occurred_at timestamptz NOT NULL DEFAULT now(),
    sale_id bigint REFERENCES sales,
    user_id bigint REFERENCES users
);
CREATE INDEX movements_product_date_idx ON stock_movements (product_id, occurred_at DESC);
CREATE INDEX movements_date_idx ON stock_movements (occurred_at DESC);
CREATE INDEX products_category_idx ON products (category_id);

CREATE TABLE forecasts (
    product_id bigint NOT NULL REFERENCES products,
    as_of date NOT NULL,
    predicted_28d integer,
    suggested_units integer,
    trend_pct numeric(12,2),
    anomaly_days integer NOT NULL,
    observed_days integer NOT NULL,
    PRIMARY KEY (product_id, as_of)
);

CREATE TABLE import_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users,
    kind text NOT NULL CHECK (kind IN ('products', 'sales')),
    imported_at timestamptz NOT NULL DEFAULT now(),
    records integer NOT NULL CHECK (records > 0)
);

CREATE TABLE render_tickets (
    digest text PRIMARY KEY,
    page text NOT NULL,
    payload jsonb NOT NULL,
    expires_at timestamptz NOT NULL
);
CREATE INDEX render_tickets_expiry_idx ON render_tickets (expires_at);

CREATE TABLE auth_attempts (
    bucket text PRIMARY KEY,
    window_start timestamptz NOT NULL,
    attempts integer NOT NULL
);

INSERT INTO categories(name) VALUES
    ('Beverages'), ('Household'), ('Pantry'), ('Personal care'), ('Snacks');
