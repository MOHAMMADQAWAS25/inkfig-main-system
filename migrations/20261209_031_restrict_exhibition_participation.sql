delete from public.role_permissions
where permission_code = 'exhibitions.participate'
  and role_code in ('supervisor', 'admin', 'system_administrator');
