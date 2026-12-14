insert into public.permissions(code, description)
values ('exhibition_works.edit', 'Edit metadata on your own exhibition artworks')
on conflict (code) do nothing;

insert into public.role_permissions(role_code, permission_code) values
    ('supervisor', 'exhibition_works.edit'),
    ('admin', 'exhibition_works.edit'),
    ('system_administrator', 'exhibition_works.edit')
on conflict (role_code, permission_code) do nothing;
