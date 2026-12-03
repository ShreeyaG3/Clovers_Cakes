create table if not exists public.square_transaction_rows (
    import_id uuid not null,
    row_number integer not null check (row_number > 0),
    filename text not null,
    uploaded_at timestamptz not null,
    transaction_id text not null,
    sale_date date not null,
    sale_time text not null,
    product text not null,
    category text not null,
    quantity numeric not null,
    unit_price numeric not null,
    gross_sales numeric not null,
    discount numeric not null,
    net_sales numeric not null,
    tax numeric not null,
    total numeric not null,
    payment_method text not null,
    status text not null,
    primary key (import_id, row_number)
);

alter table public.square_transaction_rows enable row level security;
