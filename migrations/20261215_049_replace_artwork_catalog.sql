-- Prevent new old-category assignments during the catalog switch.
lock table public.work_types, public.works in exclusive mode nowait;

insert into public.work_types (code, name_en, name_ar, is_active)
values ('other', 'Other', 'أخرى', true)
on conflict (code) do update set is_active = true;

with fallback as (select type_id from public.work_types where code = 'other')
update public.works artwork
set type_id = fallback.type_id, secondary_type_id = null
from fallback
where artwork.type_id <> fallback.type_id or artwork.secondary_type_id is not null;

-- Keep old rows available for historical references.
update public.work_types
set is_active = false
where code <> 'other' and is_active;

insert into public.work_types (code, name_en, name_ar, is_active)
values
    ('flat-art', 'Flat Art', 'الفن المسطّح', true),
    ('digital-line-art', 'Digital Line Art', 'الرسم الرقمي بالخطوط', true),
    ('blend-art', 'Blend Art', 'فن المزج اللوني', true),
    ('mesh-art', 'Mesh Art', 'فن التدرّج الشبكي', true),
    ('typography', 'Typography', 'فن الحروف', true),
    ('3d-modeling', '3D Modeling', 'النمذجة ثلاثية الأبعاد', true),
    ('character-model-sheet', 'Character Model Sheet', 'اللوحات المرجعية للشخصيات', true),
    ('brand-design', 'Brand Design', 'تصميم الهوية البصرية', true),
    ('stippling-art', 'Stippling Art', 'رسم بالتنقيط', true),
    ('hand-drawn-line-art', 'Hand-Drawn Line Art', 'الرسم اليدوي بالخطوط', true),
    ('chinese-ink-drawing', 'Chinese Ink Drawing', 'رسم بالحبر الصيني', true),
    ('colored-pencil-drawing', 'Colored Pencil Drawing', 'رسم بالألوان الخشبية', true),
    ('watercolor-painting', 'Watercolor Painting', 'رسم بالألوان المائية', true),
    ('charcoal-drawing', 'Charcoal Drawing', 'رسم بالفحم', true),
    ('graphite-drawing', 'Graphite Drawing', 'رسم بالرصاص', true),
    ('acrylic-painting', 'Acrylic Painting', 'رسم بألوان الأكريليك', true),
    ('gouache-painting', 'Gouache Painting', 'رسم بألوان الجواش', true),
    ('2d-animation-video', '2D Animation Video', 'فيديوهات التحريك ثنائي الأبعاد', true),
    ('3d-animation-video', '3D Animation Video', 'فيديوهات التحريك ثلاثي الأبعاد', true),
    ('shooting-video', 'Shooting Video', 'الفيديوهات المصوّرة', true),
    ('hybrid-video', 'Hybrid Video', 'الفيديوهات الهجينة', true),
    ('motion-graphics', 'Motion Graphics', 'الرسوم الجرافيكية المتحركة', true)
on conflict (code) do update set
    name_en = excluded.name_en,
    name_ar = excluded.name_ar,
    is_active = true;
