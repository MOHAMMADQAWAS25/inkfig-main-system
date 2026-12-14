insert into public.permissions(code, description)
values ('work_types.delete', 'Delete artwork categories from the active catalog')
on conflict (code) do nothing;

insert into public.role_permissions(role_code, permission_code) values
    ('admin', 'work_types.delete'),
    ('system_administrator', 'work_types.delete')
on conflict (role_code, permission_code) do nothing;
