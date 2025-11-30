-- Enable UUID extension
create extension if not exists "uuid-ossp";

-- Create jobs table
create table public.jobs (
  id uuid primary key default uuid_generate_v4(),
  title text not null,
  description text not null,
  access_code text unique not null,
  created_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- Create interviews table
create table public.interviews (
  id uuid primary key default uuid_generate_v4(),
  job_id uuid references public.jobs(id) not null,
  candidate_name text not null,
  candidate_email text not null,
  role text not null,
  job_description text not null,
  start_time timestamp with time zone default timezone('utc'::text, now()) not null,
  history jsonb default '[]'::jsonb,
  current_difficulty text default 'medium',
  status text default 'active'
);

-- Enable Row Level Security (RLS) - Optional but recommended
alter table public.jobs enable row level security;
alter table public.interviews enable row level security;

-- Create policies (Open for now as per development, restrict in actual prod)
create policy "Enable read access for all users" on public.jobs for select using (true);
create policy "Enable insert access for all users" on public.jobs for insert with check (true);

create policy "Enable read access for all users" on public.interviews for select using (true);
create policy "Enable insert access for all users" on public.interviews for insert with check (true);
create policy "Enable update access for all users" on public.interviews for update using (true);
