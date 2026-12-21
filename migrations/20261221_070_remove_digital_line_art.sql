-- Prevent concurrent assignments while replacing references and removing the category.
lock table public.work_types, public.works in exclusive mode nowait;

do $$
declare
    removed_type uuid;
    other_type uuid;
begin
    select type_id into strict other_type
    from public.work_types
    where code = 'other'
      and is_active and direct_selection
      and group_id = '8dbde1c3-ee52-4799-b2cb-e318d6a03304';

    select type_id into removed_type
    from public.work_types
    where code = 'digital-line-art';

    if removed_type is null then
        return;
    end if;

    update public.works
    set type_id = case when type_id = removed_type
                      then coalesce(secondary_type_id, other_type)
                      else type_id end,
        secondary_type_id = null
    where type_id = removed_type or secondary_type_id = removed_type;

    delete from public.work_types where type_id = removed_type;
end $$;
