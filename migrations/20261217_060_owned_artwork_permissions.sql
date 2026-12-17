-- Keep existing owner controls independent of permission to publish new works.
insert into public.permissions (code, description) values
    ('works.edit_own', 'Edit metadata on own regular artworks and eligible pending submissions'),
    ('works.delete_own', 'Delete own regular artworks')
on conflict (code) do nothing;

insert into public.role_permissions (role_code, permission_code) values
    ('user', 'works.edit_own'), ('user', 'works.delete_own'),
    ('supervisor', 'works.edit_own'), ('supervisor', 'works.delete_own'),
    ('admin', 'works.edit_own'), ('admin', 'works.delete_own'),
    ('system_administrator', 'works.edit_own'), ('system_administrator', 'works.delete_own')
on conflict do nothing;
