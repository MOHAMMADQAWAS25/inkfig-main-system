insert into public.permissions(code, description)
values ('work_types.create', 'Add artwork categories')
on conflict (code) do nothing;

insert into public.role_permissions(role_code, permission_code) values
    ('admin', 'work_types.create'),
    ('system_administrator', 'work_types.create')
on conflict (role_code, permission_code) do nothing;
