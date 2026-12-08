insert into public.work_types (code, name_en, name_ar, is_active)
values
    ('photography', 'Photography', 'تصوير فوتوغرافي', true),
    ('ai-art', 'AI Art', 'فن الذكاء الاصطناعي', true)
on conflict (code) do update
set name_en = excluded.name_en,
    name_ar = excluded.name_ar,
    is_active = true;
