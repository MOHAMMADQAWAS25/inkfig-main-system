alter table public.works
    add column tags_reviewed boolean not null default false,
    add column tags_scored_at timestamptz;

create index works_pending_tags_idx on public.works(work_id)
    where status = 'published' and not tags_reviewed and tags_scored_at is null;

create table public.tags (
    key text primary key check (key ~ '^[a-z][a-z0-9_]{0,47}$'),
    category text not null,
    name_en text not null unique,
    name_ar text not null unique,
    visual_prompt text
);

create table public.work_tags (
    work_id uuid not null references public.works(work_id) on delete cascade,
    tag_key text not null references public.tags(key),
    position smallint not null check (position between 0 and 4),
    primary key (work_id, tag_key),
    unique (work_id, position)
);

create index work_tags_tag_key_idx on public.work_tags (tag_key, work_id);

create table public.tag_embeddings (
    tag_key text not null references public.tags(key) on delete cascade,
    model_name varchar(100) not null,
    embedding extensions.vector(1024) not null,
    primary key (tag_key, model_name)
);

alter table public.tags enable row level security;
alter table public.work_tags enable row level security;
alter table public.tag_embeddings enable row level security;

revoke all on public.tags, public.work_tags, public.tag_embeddings from anon, authenticated;
grant select on public.tags to service_role;
grant select, insert, delete on public.work_tags to service_role;
grant select, insert on public.tag_embeddings to service_role;

insert into public.tags (key, category, name_en, name_ar, visual_prompt) values
    ('moon', 'nature_sky', 'Moon', 'القمر', 'Moon in an artwork. The moon is a prominent subject.'),
    ('night_sky', 'nature_sky', 'Night sky', 'سماء الليل', 'Night sky in an artwork. The sky after dark is central to the scene.'),
    ('stars', 'nature_sky', 'Stars', 'النجوم', 'Stars in an artwork. Stars or constellations are prominent.'),
    ('sunset', 'nature_sky', 'Sunset', 'غروب الشمس', 'Sunset in an artwork. The setting sun or its light shapes the scene.'),
    ('flowers', 'nature_sky', 'Flowers', 'الزهور', 'Flowers in an artwork. Flowers are a prominent subject.'),
    ('trees', 'nature_sky', 'Trees', 'الأشجار', 'Trees in an artwork. Trees or woodland are prominent.'),
    ('mountains', 'nature_sky', 'Mountains', 'الجبال', 'Mountains in an artwork. Mountain shapes dominate the composition.'),
    ('sea', 'nature_sky', 'Sea', 'البحر', 'Sea in an artwork. The sea, coast, or waves are central.'),
    ('cats', 'nature_sky', 'Cats', 'القطط', 'Cats in an artwork. A cat or cats are a prominent subject.'),
    ('wildlife', 'nature_sky', 'Wildlife', 'الحياة البرية', 'Wildlife in an artwork. Wild animals are a prominent subject.'),
    ('portrait', 'people_places_objects', 'Portrait', 'بورتريه', 'Portrait in an artwork. A portrait of a person is the main subject.'),
    ('street_scenes', 'people_places_objects', 'Street scenes', 'مشاهد الشارع', 'Street scenes in an artwork. The work captures life or activity in a street.'),
    ('cityscape', 'people_places_objects', 'Cityscape', 'مشهد حضري', 'Cityscape in an artwork. An urban skyline or wider city setting is central.'),
    ('architecture', 'people_places_objects', 'Architecture', 'العمارة', 'Architecture in an artwork. A building or architectural feature is the focus.'),
    ('landscape', 'people_places_objects', 'Landscape', 'مناظر طبيعية', 'Landscape in an artwork. A broad outdoor view is the main composition.'),
    ('interiors', 'people_places_objects', 'Interiors', 'المساحات الداخلية', 'Interiors in an artwork. An indoor space is the main subject.'),
    ('cars', 'people_places_objects', 'Cars', 'السيارات', 'Cars in an artwork. Cars are a prominent subject.'),
    ('food', 'people_places_objects', 'Food', 'الطعام', 'Food in an artwork. Food, ingredients, or a meal are central.'),
    ('still_life', 'people_places_objects', 'Still life', 'الطبيعة الصامتة', 'Still life in an artwork. An arrangement of objects is the main composition.'),
    ('realism', 'style_genre', 'Realism', 'الواقعية', null),
    ('abstract', 'style_genre', 'Abstract', 'التجريد', 'Abstract in an artwork. Shapes, textures, or colors carry the work.'),
    ('minimalism', 'style_genre', 'Minimalism', 'البساطة', 'Minimalism in an artwork. A limited number of deliberate elements defines the style.'),
    ('surrealism', 'style_genre', 'Surrealism', 'السريالية', null),
    ('fantasy', 'style_genre', 'Fantasy', 'الفانتازيا', 'Fantasy in an artwork. Imaginary worlds, magic, or mythical creatures are central.'),
    ('science_fiction', 'style_genre', 'Science fiction', 'الخيال العلمي', null),
    ('vintage', 'style_genre', 'Vintage', 'طابع قديم', null),
    ('anime_inspired', 'style_genre', 'Anime-inspired', 'مستوحى من الأنمي', 'Anime-inspired in an artwork. The design or visual style draws on anime conventions.'),
    ('watercolor', 'technique_craft', 'Watercolor', 'الألوان المائية', null),
    ('pencil_drawing', 'technique_craft', 'Pencil drawing', 'الرسم بقلم الرصاص', null),
    ('ink_drawing', 'technique_craft', 'Ink drawing', 'الرسم بالحبر', null),
    ('oil_painting', 'technique_craft', 'Oil painting', 'الرسم الزيتي', null),
    ('collage', 'technique_craft', 'Collage', 'الكولاج', null),
    ('photo_manipulation', 'technique_craft', 'Photo manipulation', 'تعديل الصور إبداعيًا', null),
    ('pixel_art', 'technique_craft', 'Pixel art', 'فن البكسل', null),
    ('render_3d', 'technique_craft', '3D rendering', 'الإخراج ثلاثي الأبعاد', null),
    ('digital_illustration', 'technique_craft', 'Digital illustration', 'الرسم التوضيحي الرقمي', null),
    ('black_and_white', 'color_lighting', 'Black and white', 'أبيض وأسود', 'Black and white in an artwork. The work is primarily monochrome in black, white, or grayscale.'),
    ('dark_tones', 'color_lighting', 'Dark tones', 'درجات داكنة', 'Dark tones in an artwork. Dark tones dominate the palette.'),
    ('pastel_colors', 'color_lighting', 'Pastel colors', 'ألوان باستيل', 'Pastel colors in an artwork. Soft, pale colors dominate the palette.'),
    ('vibrant_colors', 'color_lighting', 'Vibrant colors', 'ألوان زاهية', 'Vibrant colors in an artwork. Highly saturated colors dominate the palette.'),
    ('warm_tones', 'color_lighting', 'Warm tones', 'درجات لونية دافئة', 'Warm tones in an artwork. Warm hues dominate the palette.'),
    ('cool_tones', 'color_lighting', 'Cool tones', 'درجات لونية باردة', 'Cool tones in an artwork. Cool hues dominate the palette.'),
    ('neon', 'color_lighting', 'Neon', 'نيون', 'Neon in an artwork. Neon-like color or lighting defines the appearance.'),
    ('silhouette', 'color_lighting', 'Silhouette', 'صورة ظلية', 'Silhouette in an artwork. A subject reads mainly as a shape against its background.'),
    ('palestinian_heritage', 'themes_context', 'Palestinian heritage', 'التراث الفلسطيني', null),
    ('traditional_clothing', 'themes_context', 'Traditional clothing', 'الأزياء التقليدية', null),
    ('daily_life', 'themes_context', 'Daily life', 'الحياة اليومية', null),
    ('storytelling', 'themes_context', 'Storytelling', 'السرد القصصي', null),
    ('environment', 'themes_context', 'Environment', 'البيئة', null),
    ('identity', 'themes_context', 'Identity', 'الهوية', null),
    ('stop_motion', 'motion_sound_interaction', 'Stop motion', 'تحريك بإيقاف الحركة', null),
    ('motion_graphics', 'motion_sound_interaction', 'Motion graphics', 'رسوميات متحركة', null),
    ('instrumental', 'motion_sound_interaction', 'Instrumental music', 'موسيقى آلية', null),
    ('ambient_audio', 'motion_sound_interaction', 'Ambient audio', 'صوت محيطي', null),
    ('sound_design', 'motion_sound_interaction', 'Sound design', 'تصميم الصوت', null),
    ('puzzle', 'motion_sound_interaction', 'Puzzle', 'ألغاز', null),
    ('adventure', 'motion_sound_interaction', 'Adventure', 'مغامرة', null),
    ('platformer', 'motion_sound_interaction', 'Platformer', 'لعبة منصات', null);

-- The backfill is separate from schema changes and never replaces reviewed tags.
-- To roll back, revert the app first and preserve the tag data.
