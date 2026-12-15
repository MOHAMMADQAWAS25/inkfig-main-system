insert into public.permissions(code, description)
values ('work_types.edit', 'Edit artwork category names')
on conflict (code) do nothing;

insert into public.role_permissions(role_code, permission_code) values
    ('admin', 'work_types.edit'),
    ('system_administrator', 'work_types.edit')
on conflict (role_code, permission_code) do nothing;
