insert into public.work_types (code, name_en, name_ar, is_active)
values ('other', 'Other', 'أخرى', true)
on conflict (code) do update set is_active = true;

update public.works
set type_id = (select type_id from public.work_types where code = 'other')
where type_id in (
    select type_id from public.work_types
    where code in ('audio', 'games', 'interactive', 'vr-ar')
);

delete from public.work_types
where code in ('audio', 'games', 'interactive', 'vr-ar');
