# InkFig artwork tag expansion

This expansion adds 104 bilingual visual tags in nine groups. The [starter catalog](artwork-tag-catalog.md) and this expansion contain 162 internal tags in total. See the [offline evaluation](artwork-tag-evaluation.md) for measured strengths and limitations.

- Apply a specific tag when the artwork shows enough visual evidence. Use `moon` for a Moon of unclear phase and `full_moon` when the whole disc is illuminated. A red Moon alone gives insufficient evidence for `lunar_eclipse`.
- A broader tag helps organize interests. Assign it separately only if it adds useful information. A black cat in thick fog can express two interests through `black_cat` and `fog`.
- Distinguish a subject's color from the work's palette. A black cat against a bright background supports `black_cat`. Assign a palette tag only when that color dominates the composition.
- Look for race equipment, livery, or competition context before assigning `race_car`. For Palestinian heritage and Hebron-specific tags, look for identifiable motifs, landmarks, or clear visual labels.
- Evaluate each candidate on clear positives and similar-looking negatives before adding it to automatic tagging. Include photographs, digital art, and hand art where applicable, and check that both labels express the same concept.

## Sky and weather (السماء والطقس)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `full_moon` | Full moon | بدر | `moon` | A round, fully illuminated lunar disc is prominent. |
| `crescent_moon` | Crescent moon | هلال | `moon` | A narrow illuminated arc of the Moon is prominent. |
| `lunar_eclipse` | Lunar eclipse | خسوف القمر | `moon` | A recognizably eclipsed Moon is central, with a dark curved shadow crossing its disc or a clearly depicted total lunar eclipse. |
| `milky_way` | Milky Way | درب التبانة | `night_sky` | A dense, luminous band of the Milky Way stretches across the night sky. |
| `star_trails` | Star trails | مسارات النجوم | `stars` | Stars form visible curved or streaked trails across the sky. |
| `aurora` | Aurora | الشفق القطبي | `night_sky` | Curtains or ribbons of auroral light are central to the sky. |
| `lightning` | Lightning | البرق | — | One or more visible lightning bolts are a subject. |
| `rainbow` | Rainbow | قوس قزح | — | A rainbow arc is visibly present in the sky. |
| `fog` | Fog | الضباب | — | Fog obscures or softens the visible landscape or street. |
| `rain` | Rain | المطر | — | Falling rain, rain streaks, or droplets visibly define the scene. |
| `storm_clouds` | Storm clouds | سحب عاصفة | — | Dense storm clouds dominate the sky. |
| `cloudscape` | Cloudscape | مشهد السحب | — | Cloud formations are the primary subject of the composition. |

## Flowers and plants (الزهور والنباتات)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `rose` | Rose | ورد جوري | `flowers` | A recognizable rose bloom is prominent. |
| `sunflower` | Sunflower | دوّار الشمس | `flowers` | A flower with a large central disc and surrounding ray petals is recognizable as a sunflower. |
| `tulip` | Tulip | التوليب | `flowers` | A recognizable tulip bloom is prominent. |
| `daisy` | Daisy | الأقحوان | `flowers` | A recognizable daisy has a central button and radiating petals. |
| `cherry_blossoms` | Cherry blossoms | أزهار الكرز | `flowers` | Recognizable clusters of cherry blossoms on branches are prominent. |
| `poppy` | Poppy | شقائق النعمان | `flowers` | A recognizable poppy bloom with thin petals and a dark or contrasting center is prominent. |
| `lotus` | Lotus | اللوتس | `flowers` | A recognizable lotus bloom or seed pod is prominent. |
| `orchid` | Orchid | الأوركيد | `flowers` | A recognizable orchid bloom or cluster is prominent. |
| `wildflowers` | Wildflowers | أزهار برّية | `flowers` | Flowers growing naturally in a meadow, verge, or other uncultivated setting are prominent. |
| `flower_bouquet` | Flower bouquet | باقة زهور | `flowers` | An arranged bunch of cut flowers is a prominent subject. |
| `cactus` | Cactus | الصبّار | — | A recognizable cactus is a prominent subject. |
| `autumn_leaves` | Autumn leaves | أوراق الخريف | `trees` | Seasonal red, orange, or yellow tree leaves are prominent. |

## Animals (الحيوانات)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `black_cat` | Black cat | قط أسود | `cats` | A cat with a predominantly black coat is prominent. |
| `white_cat` | White cat | قط أبيض | `cats` | A cat with a predominantly white coat is prominent. |
| `tabby_cat` | Tabby cat | قط مخطّط | `cats` | A cat with recognizable tabby striping or markings is prominent. |
| `kitten` | Kitten | هرّ صغير | `cats` | A visibly young cat is prominent. |
| `dog` | Dog | كلب | — | A recognizable dog is a prominent subject. |
| `puppy` | Puppy | جرو | `dog` | A visibly young dog is prominent. |
| `owl` | Owl | بومة | — | An owl is identifiable by its head, eyes, or body shape. |
| `eagle` | Eagle | عقاب | — | A recognizable eagle is prominent. |
| `butterfly` | Butterfly | فراشة | — | A recognizable butterfly is prominent. |
| `horse` | Horse | حصان | — | A recognizable horse is prominent. |
| `fish` | Fish | سمك | — | One or more recognizable fish are a subject. |
| `sea_turtle` | Sea turtle | سلحفاة بحرية | `wildlife` | A marine turtle is recognizable from its body and paddle-shaped limbs. |

## Landscapes and water (المناظر الطبيعية والمياه)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `snowy_mountains` | Snowy mountains | جبال مكسوّة بالثلوج | `mountains` | Visible snow covers prominent mountain peaks or slopes. |
| `desert_dunes` | Desert dunes | كثبان صحراوية | `landscape` | Wind-shaped sand dunes dominate a desert scene. |
| `forest_trail` | Forest trail | درب في الغابة | `landscape` | A visible path leads through a forest or woodland. |
| `waterfall` | Waterfall | شلال | — | Water visibly drops over a cliff or ledge. |
| `lake` | Lake | بحيرة | — | A body of standing inland water is prominent. |
| `river` | River | نهر | — | A flowing inland waterway is prominent. |
| `sandy_beach` | Sandy beach | شاطئ رملي | `sea` | A sandy shoreline meets the ocean or sea. |
| `sea_cliffs` | Sea cliffs | جروف بحرية | `sea` | Steep rock faces meet the ocean or sea. |
| `island` | Island | جزيرة | — | A clearly separated landmass surrounded by water is prominent. |
| `canyon` | Canyon | وادٍ سحيق | — | A deep gorge with steep sides is prominent. |
| `open_fields` | Open fields | حقول مفتوحة | `landscape` | A wide view of open farmland, pasture, or grassland dominates. |
| `underwater_scene` | Underwater scene | مشهد تحت الماء | — | The scene is visibly depicted from below the water surface. |

## City and transport (المدينة ووسائل النقل)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `classic_car` | Classic car | سيارة كلاسيكية | `cars` | A car with recognizable styling from an earlier era is the subject. |
| `sports_car` | Sports car | سيارة رياضية | `cars` | A recognizable sports car is the subject. |
| `race_car` | Race car | سيارة سباق | `cars` | The vehicle visibly has competition features, racing livery, or a racing context. |
| `motorcycle` | Motorcycle | دراجة نارية | — | A recognizable motorcycle is prominent. |
| `bicycle` | Bicycle | دراجة هوائية | — | A recognizable bicycle is prominent. |
| `bus` | Bus | حافلة | — | A recognizable bus is a main subject. |
| `train` | Train | قطار | — | A recognizable train or locomotive is a main subject. |
| `airplane` | Airplane | طائرة | — | A recognizable fixed-wing aircraft is a main subject. |
| `street_market` | Street market | سوق شعبي في الشارع | `street_scenes` | Outdoor stalls or vendors make a street market visibly central. |
| `city_skyline` | City skyline | أفق المدينة | `cityscape` | The outline of city buildings against the sky is a main subject. |
| `old_town_street` | Old town street | شارع في البلدة القديمة | `street_scenes` | A street is visibly defined by historic buildings, paving, or other old-town features. |
| `stone_arches` | Stone arches | أقواس حجرية | `architecture` | Visible arches made of stone are prominent architectural features. |

## People and objects (الأشخاص والأشياء)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `close_up_portrait` | Close-up portrait | بورتريه مقرّب | `portrait` | A person's face occupies most of the composition. |
| `profile_portrait` | Profile portrait | بورتريه جانبي | `portrait` | A person is shown mainly in a side view. |
| `group_portrait` | Group portrait | بورتريه جماعي | `portrait` | Two or more people are jointly depicted as portrait subjects. |
| `hands` | Hands | الأيدي | — | Hands are a primary subject or focal detail. |
| `dance` | Dance | الرقص | — | A visibly depicted dance pose or performance is central. |
| `seated_figure` | Seated figure | شخصية جالسة | — | A person's seated posture is central to the composition. |
| `coffee` | Coffee | القهوة | `food` | A coffee drink, beans, or a recognizable coffee preparation is a subject. |
| `fruit` | Fruit | الفاكهة | `food` | Visible fruit is a prominent subject. |
| `bread` | Bread | الخبز | `food` | Visible loaves, flatbread, rolls, or slices of bread are prominent. |
| `musical_instruments` | Musical instruments | آلات موسيقية | — | Recognizable musical instruments are central to the image. |
| `books` | Books | الكتب | — | Books or open pages are a prominent subject. |
| `ceramics` | Ceramics | الخزف | — | Pottery or recognizable ceramic objects are prominent. |

## Lighting and palette (الإضاءة والألوان)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `backlighting` | Backlighting | إضاءة خلفية | — | A visible light source behind the subject creates a bright rim or background. |
| `golden_hour` | Golden-hour light | إضاءة الساعة الذهبية | `warm_tones` | Low sun casts visibly warm, soft, directional light. |
| `blue_hour` | Blue-hour light | إضاءة الساعة الزرقاء | `cool_tones` | Twilight is depicted with a predominantly cool blue cast. |
| `candlelight` | Candlelight | ضوء الشموع | — | Visible candles cast light on the scene or are the principal light source. |
| `spotlight` | Spotlight | إضاءة موضعية | — | A concentrated pool or beam of light visibly isolates the subject. |
| `high_contrast` | High contrast | تباين عالٍ | — | Strong separation between light and dark areas defines the image. |
| `low_key` | Low-key lighting | إضاءة خافتة بظلال كثيفة | `dark_tones` | Shadows dominate and a small amount of controlled light picks out the subject. |
| `duotone` | Duotone | ثنائي اللون | — | The work is intentionally rendered mainly in two hues or inks. |
| `red_palette` | Red palette | لوحة ألوان يغلب عليها الأحمر | — | Red is a dominant visual hue across a substantial part of the work. |
| `blue_palette` | Blue palette | لوحة ألوان يغلب عليها الأزرق | — | Blue is a dominant visual hue across a substantial part of the work. |
| `green_palette` | Green palette | لوحة ألوان يغلب عليها الأخضر | — | Green is a dominant visual hue across a substantial part of the work. |
| `purple_palette` | Purple palette | لوحة ألوان يغلب عليها البنفسجي | — | Purple is a dominant visual hue across a substantial part of the work. |

## Visual form and illustration (الشكل البصري والرسم التوضيحي)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `line_art` | Line art | رسم خطّي | — | Visible outlines and line marks carry the composition. |
| `repeating_pattern` | Repeating pattern | نمط متكرّر | — | Repeated motifs or elements cover a meaningful part of the composition. |
| `geometric_abstraction` | Geometric abstraction | تجريد هندسي | `abstract` | Geometric shapes organize a visibly abstract composition. |
| `expressive_brushwork` | Expressive brushwork | ضربات فرشاة تعبيرية | — | Distinct, expressive brushstrokes are a defining visual feature. |
| `botanical_illustration` | Botanical illustration | رسم توضيحي نباتي | — | Illustration describes recognizable plant forms or botanical details. |
| `character_design` | Character design | تصميم الشخصيات | — | A depicted character's visual design is central, often shown in poses, expressions, or views. |
| `comic_panel` | Comic panel | لوحة قصص مصوّرة | — | A comic panel or sequence is identifiable from layout, drawing, or dialogue balloons. |
| `architectural_illustration` | Architectural illustration | رسم توضيحي معماري | `architecture` | A drawn or rendered depiction shows visible building design or construction details. |
| `typographic_design` | Typographic design | تصميم تايبوغرافي | — | Letterforms or the arrangement of type drive the composition. |
| `isometric_art` | Isometric art | فن إيزومتري | — | Parallel angled axes create a recognizable isometric or isometric-style view. |
| `paper_cutout` | Paper cutout | قصاصات ورقية | — | Distinct cut-paper shapes or layered paper edges define the visible style. |
| `embroidered_pattern` | Embroidered pattern | نمط مطرّز | — | Visible thread stitching forms a decorative motif or pattern. |

## Palestinian heritage (التراث الفلسطيني)

| Stable key | English | العربية | Broader tag | Use when |
| --- | --- | --- | --- | --- |
| `palestinian_tatreez` | Palestinian tatreez | التطريز الفلسطيني | `palestinian_heritage` | Recognizable Palestinian tatreez motifs or embroidery are a central subject. |
| `palestinian_thobe` | Palestinian thobe | الثوب الفلسطيني | `traditional_clothing` | A recognizable traditional Palestinian dress is prominently depicted. |
| `palestinian_keffiyeh` | Palestinian keffiyeh | الكوفية الفلسطينية | `traditional_clothing` | A recognizable Palestinian keffiyeh is a prominent visual element. |
| `olive_harvest` | Olive harvest | قطف الزيتون | — | People harvesting olives, or freshly gathered olives with picking tools or nets, are central. |
| `olive_grove` | Olive grove | بستان زيتون | `trees` | A group of recognizable olive trees is the central setting or subject. |
| `hebron_old_city` | Hebron Old City | البلدة القديمة في الخليل | — | A recognizable Hebron Old City landmark or a clear location marker identifies the scene. |
| `hebron_glass` | Hebron glass | زجاج الخليل | — | A recognizable Hebron glassmaking workshop, or a clearly identified example of the craft, is central. |
| `stone_terraces` | Stone terraces | المصاطب الحجرية | — | Distinct stepped agricultural plots retained by stone walls define the landscape. |
