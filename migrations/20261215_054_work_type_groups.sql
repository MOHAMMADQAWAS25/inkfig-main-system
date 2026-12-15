create table public.work_type_groups (
    group_id uuid primary key default gen_random_uuid(),
    name_en varchar(120) not null,
    name_ar varchar(120) not null,
    position integer not null check (position >= 0)
);

alter table public.work_type_groups enable row level security;
revoke all on public.work_type_groups from anon, authenticated;
grant select, insert, update on public.work_type_groups to service_role;

insert into public.work_type_groups (group_id, name_en, name_ar, position) values
    ('8dbde1c3-ee52-4799-b2cb-e318d6a03301', 'Digital Art', 'فن رقمي', 0),
    ('8dbde1c3-ee52-4799-b2cb-e318d6a03302', 'Hand Art', 'فن يدوي', 1),
    ('8dbde1c3-ee52-4799-b2cb-e318d6a03303', 'Video', 'فيديو', 2),
    ('8dbde1c3-ee52-4799-b2cb-e318d6a03304', 'Other', 'أخرى', 3);

alter table public.work_types
    add column group_id uuid references public.work_type_groups(group_id),
    add column position integer not null default 0 check (position >= 0),
    add column direct_selection boolean not null default false;

with assignments as (
    select groups.group_id, items.code, items.position
    from (values
        ('8dbde1c3-ee52-4799-b2cb-e318d6a03301'::uuid, array[
            'flat-art', 'mesh-art', 'blend-art', 'typography', 'brand-design', '3d-modeling', 'character-model-sheet'
        ]),
        ('8dbde1c3-ee52-4799-b2cb-e318d6a03302'::uuid, array[
            'graphite-drawing', 'colored-pencil-drawing', 'hand-drawn-line-art', 'stippling-art',
            'watercolor-painting', 'chinese-ink-drawing', 'charcoal-drawing', 'gouache-painting', 'acrylic-painting'
        ]),
        ('8dbde1c3-ee52-4799-b2cb-e318d6a03303'::uuid, array[
            'shooting-video', 'motion-graphics', '2d-animation-video', '3d-animation-video', 'hybrid-video'
        ])
    ) as groups(group_id, codes)
    cross join lateral unnest(groups.codes) with ordinality as items(code, position)
)
update public.work_types as category
set group_id = assignments.group_id, position = assignments.position::integer
from assignments where assignments.code = category.code;

update public.work_types
set group_id = '8dbde1c3-ee52-4799-b2cb-e318d6a03304',
    direct_selection = (code = 'other')
where group_id is null;

alter table public.work_types alter column group_id set not null;
create index work_types_group_id_idx on public.work_types(group_id);

insert into public.permissions (code, description)
values ('work_type_groups.manage', 'Manage artwork category groups and assignments')
on conflict (code) do nothing;

insert into public.role_permissions (role_code, permission_code) values
    ('admin', 'work_type_groups.manage'),
    ('system_administrator', 'work_type_groups.manage')
on conflict (role_code, permission_code) do nothing;
