create table if not exists public.csv_upload_rows (
    import_id uuid not null,
    row_number integer not null check (row_number > 0),
    filename text not null,
    uploaded_at timestamptz not null,
    headers jsonb not null check (jsonb_typeof(headers) = 'array'),
    cells jsonb not null check (jsonb_typeof(cells) = 'array'),
    primary key (import_id, row_number)
);

alter table public.csv_upload_rows enable row level security;
