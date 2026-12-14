insert into public.permissions(code, description) values
    ('works.edit_any', 'Edit metadata on other artists'' public works'),
    ('exhibition_works.edit_any', 'Edit metadata on other artists'' pending and approved exhibition works')
on conflict (code) do nothing;

insert into public.role_permissions(role_code, permission_code) values
    ('admin', 'works.edit_any'),
    ('system_administrator', 'works.edit_any'),
    ('supervisor', 'exhibition_works.edit_any'),
    ('admin', 'exhibition_works.edit_any'),
    ('system_administrator', 'exhibition_works.edit_any')
on conflict (role_code, permission_code) do nothing;
