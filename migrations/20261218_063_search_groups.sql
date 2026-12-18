-- A small grammar preserves actions, spatial relationships, negation and color.
-- Never sort arbitrary words. Only pairs of known visual subjects are symmetric.
create function inkfig_internal.search_group(value text) returns text
language plpgsql immutable strict parallel safe set search_path=pg_catalog as $$
declare
  phrase text := inkfig_internal.search_key(value);
  pieces text[];
  part text;
  terms text[] := '{}';
  subject constant text := '^((black|white|red|green|blue|golden|dark|bright) )?(cat|kitten|dog|moon|sun|tree|mountain|star|flower|sea|sky|forest|bird|horse|rose|city|lake|cloud)$';
  arabic constant text := '^(قط|قطة|قمر|شمس|شجرة|جبل|نجمة|زهرة|بحر|سماء|غابة|طائر|حصان|وردة|مدينة|بحيرة|سحابة)( (اسود|سوداء|ابيض|بيضاء|ازرق|زرقاء|احمر|حمراء|ذهبي|ذهبية))?$';
begin
  foreach part in array string_to_array(phrase,' ') loop
    if part in ('a','an','the') then continue; end if;
    if left(part,2)='ال' and substr(part,3) ~ '^(قط|قطة|قمر|شمس|شجرة|جبل|نجمة|زهرة|بحر|سماء|غابة|طائر|حصان|وردة|مدينة|بحيرة|سحابة|اسود|سوداء|ابيض|بيضاء|ازرق|زرقاء|احمر|حمراء|ذهبي|ذهبية)$'
    then part:=substr(part,3); end if;
    terms:=array_append(terms,part);
  end loop;
  if cardinality(terms)=0 then return phrase; end if;
  phrase:=array_to_string(terms,' ');
  pieces:=regexp_split_to_array(phrase,' (with|and|مع|و) ');
  if cardinality(pieces)=2 and
    ((pieces[1] ~ subject and pieces[2] ~ subject) or
     (pieces[1] ~ arabic and pieces[2] ~ arabic)) then
    return least(pieces[1] collate "C",pieces[2]) || ' + ' || greatest(pieces[1] collate "C",pieces[2]);
  end if;
  return phrase;
end $$;
alter table inkfig_internal.search_suggestions add column group_key text collate "C"
  generated always as (inkfig_internal.search_group(phrase)) stored;
alter table inkfig_internal.search_candidates add column group_key text collate "C"
  generated always as (inkfig_internal.search_group(phrase)) stored;
create index search_group_catalog on inkfig_internal.search_suggestions(group_key) where work_id is null;
create index search_group_candidates on inkfig_internal.search_candidates(group_key,state);
analyze inkfig_internal.search_suggestions;
