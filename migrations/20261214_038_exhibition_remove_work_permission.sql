insert into public.permissions(code, description)
values ('exhibitions.remove_work', 'Remove an approved artwork from an exhibition')
on conflict (code) do nothing;

insert into public.role_permissions(role_code, permission_code) values
    ('supervisor', 'exhibitions.remove_work'),
    ('admin', 'exhibitions.remove_work'),
    ('system_administrator', 'exhibitions.remove_work')
on conflict (role_code, permission_code) do nothing;
