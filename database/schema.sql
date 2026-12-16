-- ============================================================
-- EarlySense — Supabase / PostgreSQL schema
-- ============================================================
-- Энэ файлыг Supabase → SQL Editor дээр бүхэлд нь ажиллуулна.
-- Бүх хүснэгт UUID primary key, гадаад түлхүүр, index, constraint,
-- updated_at trigger болон Row Level Security (RLS)-тэй.
--
-- АНХААР:
-- 1. Энэ schema нь production/ Supabase горимд зориулагдсан.
-- 2. Локал демо үед backend/services/db.py өөрөө SQLite хувилбар үүсгэнэ.
-- 3. Supabase Auth-аас үүссэн хэрэглэгчийн профайлыг trigger автоматаар нээнэ.
-- ============================================================

create extension if not exists "pgcrypto";

-- ------------------------------------------------------------
-- 1. profiles — багш/админ хэрэглэгчийн профайл
-- auth.users-тай 1:1 холбогдоно. role нь эрхийн хяналтын үндэс.
-- Нууц үгийг Supabase Auth (auth.users) удирддаг тул profiles-д хадгалахгүй.
-- ------------------------------------------------------------
create table if not exists public.profiles (
    id          uuid primary key references auth.users(id) on delete cascade,
    full_name   text not null check (char_length(full_name) between 2 and 120),
    email       text not null unique,
    role        text not null default 'teacher' check (role in ('teacher', 'admin')),
    language    text not null default 'mn' check (language in ('mn', 'en')),
    notify_risk boolean not null default true,
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now()
);

-- ------------------------------------------------------------
-- 2. courses — хичээл/модуль. Нэг багш олон хичээлтэй байж болно.
-- ------------------------------------------------------------
create table if not exists public.courses (
    id           uuid primary key default gen_random_uuid(),
    course_name  text not null,
    course_code  text not null unique,
    teacher_id   uuid not null references public.profiles(id) on delete restrict,
    created_at   timestamptz not null default now(),
    updated_at   timestamptz not null default now()
);

create index if not exists idx_courses_teacher on public.courses(teacher_id);

-- ------------------------------------------------------------
-- 3. students — сурагчийн үндсэн мэдээлэл
-- student_code нь privacy-safe identifier (жишээ: OULAD-11391).
-- Бодит нэр/регистрийг зөвхөн зөвшөөрөлтэй орчинд хадгална.
-- ------------------------------------------------------------
create table if not exists public.students (
    id              uuid primary key default gen_random_uuid(),
    student_code    text not null unique,
    full_name       text not null,
    course_id       uuid not null references public.courses(id) on delete cascade,
    enrollment_date date,
    data_source     text not null default 'oulad_demo' check (data_source in ('oulad_demo', 'school_import', 'manual')),
    is_active       boolean not null default true,
    created_at      timestamptz not null default now(),
    updated_at      timestamptz not null default now()
);

create index if not exists idx_students_course on public.students(course_id);
create index if not exists idx_students_code on public.students(student_code);

-- ------------------------------------------------------------
-- 4. weekly_activity — долоо хоног тутмын нэгтгэсэн идэвх
-- Нэг сурагч, нэг хичээл, нэг долоо хоногт нэг л мөр байна.
-- attendance_rate нь OULAD-д жинхэнэ ирц байхгүй тул "идэвхтэй өдрийн хувь"
-- гэсэн proxy утгаар хадгалагдана. UI дээр үүнийг тодорхой тайлбарлана.
-- ------------------------------------------------------------
create table if not exists public.weekly_activity (
    id                    uuid primary key default gen_random_uuid(),
    student_id            uuid not null references public.students(id) on delete cascade,
    course_id             uuid not null references public.courses(id) on delete cascade,
    week_number           smallint not null check (week_number between 1 and 52),
    login_count           integer not null default 0 check (login_count >= 0),
    activity_count        integer not null default 0 check (activity_count >= 0),
    completed_assessments integer not null default 0 check (completed_assessments >= 0),
    missed_assessments    integer not null default 0 check (missed_assessments >= 0),
    attendance_rate       numeric(5,2) not null default 0 check (attendance_rate between 0 and 100),
    recorded_at           timestamptz not null default now(),
    unique (student_id, course_id, week_number)
);

create index if not exists idx_activity_student on public.weekly_activity(student_id, week_number);
create index if not exists idx_activity_course on public.weekly_activity(course_id);

-- ------------------------------------------------------------
-- 5. risk_predictions — загварын таамаг болон SHAP тайлбар
-- contributing_features: [{feature,label_mn,value,shap,direction,impact_mn}]
-- feature_snapshot: тухайн үеийн бүх feature (дахин таамаглах/аудит хийхэд).
-- Нэг сурагчид олон түүхэн таамаг хадгалагдаж болно.
-- ------------------------------------------------------------
create table if not exists public.risk_predictions (
    id                     uuid primary key default gen_random_uuid(),
    student_id             uuid not null references public.students(id) on delete cascade,
    risk_score             numeric(6,4) not null check (risk_score between 0 and 1),
    risk_category          text not null check (risk_category in ('low', 'moderate', 'high')),
    model_name             text not null,
    model_version          text,
    threshold              numeric(6,4),
    contributing_features  jsonb not null default '[]'::jsonb,
    feature_snapshot       jsonb not null default '{}'::jsonb,
    prediction_date        timestamptz not null default now()
);

create index if not exists idx_risk_student_date
    on public.risk_predictions(student_id, prediction_date desc);
create index if not exists idx_risk_category on public.risk_predictions(risk_category);

-- ------------------------------------------------------------
-- 6. interventions — багшийн дэмжлэгийн арга хэмжээ
-- status: planned → in_progress → completed / requires_follow_up
-- ------------------------------------------------------------
create table if not exists public.interventions (
    id                uuid primary key default gen_random_uuid(),
    student_id        uuid not null references public.students(id) on delete cascade,
    teacher_id        uuid not null references public.profiles(id) on delete restrict,
    intervention_type text not null check (char_length(intervention_type) between 2 and 80),
    description       text not null check (char_length(description) between 5 and 4000),
    status            text not null default 'planned'
        check (status in ('planned', 'in_progress', 'completed', 'requires_follow_up')),
    follow_up_date    date,
    outcome           text check (outcome is null or char_length(outcome) <= 4000),
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now()
);

create index if not exists idx_interventions_student on public.interventions(student_id);
create index if not exists idx_interventions_teacher on public.interventions(teacher_id, status);

-- ------------------------------------------------------------
-- 7. teacher_notes — багшийн хувийн тэмдэглэл
-- Зөвхөн тухайн багш болон админ харна.
-- ------------------------------------------------------------
create table if not exists public.teacher_notes (
    id         uuid primary key default gen_random_uuid(),
    student_id uuid not null references public.students(id) on delete cascade,
    teacher_id uuid not null references public.profiles(id) on delete cascade,
    note       text not null check (char_length(note) between 2 and 4000),
    created_at timestamptz not null default now()
);

create index if not exists idx_notes_student on public.teacher_notes(student_id, created_at desc);

-- ------------------------------------------------------------
-- updated_at автомат шинэчлэх trigger
-- ------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists trg_profiles_updated on public.profiles;
create trigger trg_profiles_updated before update on public.profiles
for each row execute function public.set_updated_at();

drop trigger if exists trg_courses_updated on public.courses;
create trigger trg_courses_updated before update on public.courses
for each row execute function public.set_updated_at();

drop trigger if exists trg_students_updated on public.students;
create trigger trg_students_updated before update on public.students
for each row execute function public.set_updated_at();

drop trigger if exists trg_interventions_updated on public.interventions;
create trigger trg_interventions_updated before update on public.interventions
for each row execute function public.set_updated_at();

-- ------------------------------------------------------------
-- Шинэ auth хэрэглэгч бүрт profiles мөр автоматаар үүсгэнэ.
-- full_name/role-ийг auth.users.raw_user_meta_data-аас авна.
-- ------------------------------------------------------------
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
    insert into public.profiles (id, full_name, email, role)
    values (
        new.id,
        coalesce(new.raw_user_meta_data ->> 'full_name', split_part(new.email, '@', 1)),
        coalesce(new.email, ''),
        case when new.raw_user_meta_data ->> 'role' = 'admin' then 'admin' else 'teacher' end
    )
    on conflict (id) do nothing;
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute function public.handle_new_user();

-- ------------------------------------------------------------
-- Туслах функц: одоогийн хэрэглэгч админ эсэх
-- ------------------------------------------------------------
create or replace function public.is_admin()
returns boolean
language sql
stable
security definer set search_path = public
as $$
    select exists (
        select 1 from public.profiles
        where id = auth.uid() and role = 'admin'
    );
$$;

-- ------------------------------------------------------------
-- RLS: бүх хүснэгтэд идэвхжүүлнэ
-- ------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.courses enable row level security;
alter table public.students enable row level security;
alter table public.weekly_activity enable row level security;
alter table public.risk_predictions enable row level security;
alter table public.interventions enable row level security;
alter table public.teacher_notes enable row level security;

-- profiles: өөрийн профайлыг унших/засах; админ бүгдийг.
drop policy if exists profiles_select_self on public.profiles;
create policy profiles_select_self on public.profiles
for select using (id = auth.uid() or public.is_admin());

drop policy if exists profiles_update_self on public.profiles;
create policy profiles_update_self on public.profiles
for update using (id = auth.uid() or public.is_admin())
with check (id = auth.uid() or public.is_admin());

-- courses: зөвхөн өөрийн хичээл; админ бүгдийг.
drop policy if exists courses_select_own on public.courses;
create policy courses_select_own on public.courses
for select using (teacher_id = auth.uid() or public.is_admin());

drop policy if exists courses_write_own on public.courses;
create policy courses_write_own on public.courses
for all using (teacher_id = auth.uid() or public.is_admin())
with check (teacher_id = auth.uid() or public.is_admin());

-- students: тухайн багшийн хичээлийн сурагчид.
drop policy if exists students_select_own_courses on public.students;
create policy students_select_own_courses on public.students
for select using (
    public.is_admin() or exists (
        select 1 from public.courses c
        where c.id = students.course_id and c.teacher_id = auth.uid()
    )
);

drop policy if exists students_write_own_courses on public.students;
create policy students_write_own_courses on public.students
for all using (
    public.is_admin() or exists (
        select 1 from public.courses c
        where c.id = students.course_id and c.teacher_id = auth.uid()
    )
)
with check (
    public.is_admin() or exists (
        select 1 from public.courses c
        where c.id = students.course_id and c.teacher_id = auth.uid()
    )
);

-- weekly_activity: сурагчийн хичээл өөрийн багшийнх бол.
drop policy if exists activity_select_own on public.weekly_activity;
create policy activity_select_own on public.weekly_activity
for select using (
    public.is_admin() or exists (
        select 1 from public.students s
        join public.courses c on c.id = s.course_id
        where s.id = weekly_activity.student_id and c.teacher_id = auth.uid()
    )
);

drop policy if exists activity_write_own on public.weekly_activity;
create policy activity_write_own on public.weekly_activity
for all using (
    public.is_admin() or exists (
        select 1 from public.students s
        join public.courses c on c.id = s.course_id
        where s.id = weekly_activity.student_id and c.teacher_id = auth.uid()
    )
)
with check (
    public.is_admin() or exists (
        select 1 from public.students s
        join public.courses c on c.id = s.course_id
        where s.id = weekly_activity.student_id and c.teacher_id = auth.uid()
    )
);

-- risk_predictions: ижил дүрмээр.
drop policy if exists risk_select_own on public.risk_predictions;
create policy risk_select_own on public.risk_predictions
for select using (
    public.is_admin() or exists (
        select 1 from public.students s
        join public.courses c on c.id = s.course_id
        where s.id = risk_predictions.student_id and c.teacher_id = auth.uid()
    )
);

drop policy if exists risk_write_own on public.risk_predictions;
create policy risk_write_own on public.risk_predictions
for all using (
    public.is_admin() or exists (
        select 1 from public.students s
        join public.courses c on c.id = s.course_id
        where s.id = risk_predictions.student_id and c.teacher_id = auth.uid()
    )
)
with check (
    public.is_admin() or exists (
        select 1 from public.students s
        join public.courses c on c.id = s.course_id
        where s.id = risk_predictions.student_id and c.teacher_id = auth.uid()
    )
);

-- interventions: зөвхөн өөрийн үүсгэсэн; админ бүгдийг.
drop policy if exists interventions_own on public.interventions;
create policy interventions_own on public.interventions
for all using (teacher_id = auth.uid() or public.is_admin())
with check (teacher_id = auth.uid() or public.is_admin());

-- teacher_notes: зөвхөн өөрийн тэмдэглэл; админ бүгдийг.
drop policy if exists notes_own on public.teacher_notes;
create policy notes_own on public.teacher_notes
for all using (teacher_id = auth.uid() or public.is_admin())
with check (teacher_id = auth.uid() or public.is_admin());

-- ------------------------------------------------------------
-- Аюулгүй байдлын зөвлөмж:
-- service_role түлхүүрийг зөвхөн сервер талд ашиглана. Browser-т ХЭЗЭЭ Ч
-- илгээхгүй. Supabase-ийн RLS нь anon хэрэглэгчийн шууд хандалтыг хязгаарлана.
-- ------------------------------------------------------------
