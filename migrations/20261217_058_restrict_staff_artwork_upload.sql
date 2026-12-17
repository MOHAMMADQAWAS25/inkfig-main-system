delete from public.role_permissions
where permission_code = 'works.upload'
  and role_code in ('admin', 'system_administrator');
