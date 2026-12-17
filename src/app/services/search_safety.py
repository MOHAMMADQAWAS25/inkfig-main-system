"""Only general art language and exact public artist names can be shared."""
import re
import unicodedata


def normalize_phrase(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).lower()
    text = text.translate(str.maketrans("أإآٱى", "ااااي", "ـًٌٍَُِّْٰ"))
    return " ".join(text.split())


# Supplement the bilingual public tag vocabulary. Unknown words fail closed in SQL.
ART_WORDS = set(normalize_phrase("""
a an the and or of to with without in on at under over above below next beside near by behind between
around through from into for against front out inside outside across up down looking sitting walking
standing running flying playing sleeping smiling watching holding wearing night day dark light bright
beautiful cute abstract realistic surreal simple minimal modern vintage traditional art artwork design
abstract digital sketch painting drawing illustration portrait photo photography watercolor cartoon
anime ink pencil oil graphic nature calligraphy arabic landscape background silhouette pattern
black white red green blue purple yellow brown orange pink golden gray grey silver colorful
cat cats kitten dog bird horse tree flower flowers rose moon sky sun stars star sea mountain mountains
girl boy woman man child people person face eyes hands animal animals city street forest water
مع في على تحت فوق امام خلف بجانب عند قرب من الى بين بدون حول داخل خارج و او وقط وقطة وقمر
قمر القمر اسود سوداء الاسود السوداء ابيض بيضاء الابيض البيضاء احمر حمراء ازرق زرقاء
اخضر خضراء اصفر صفراء ذهبي ذهبية ملون ملونة جميل جميلة ليلا ليل الليل نهار سماء نجوم
قط القط قطة القطة قطط كلب عصفور طائر حصان شجرة زهرة زهور وردة ورود شمس بحر جبال جبل
منظر طبيعة طبيعي طبيعية خط عربي فن رسم لوحة صورة رسمة رقمي رقمية تصوير بالرصاص بالالوان
فتاة ولد بنت رجل امراة طفل وجه عيون ينظر تنظر يجلس تجلس يمشي تمشي مدينة غابة
""").split())

DENIED = set(normalize_phrase("""
fuck shit bitch asshole dick pussy cunt porn xxx nude nudes naked sex sexy slut rape racist
nigger nigga faggot idiot bastard whore kill suicide hentai onlyfans email phone address password
جنس جنسي جنسية اباحي اباحية سكس عاري عارية عراة شرموط شرموطة كس زب قحبة منيوك نيك متناك
حمار غبي حقير كلبه وسخ احمق لعنة عنصري بريد هاتف رقم عنوان
""").split())


def safe_phrase(value: str) -> bool:
    key = normalize_phrase(value)
    if not (3 <= len(key) <= 40 and len(value.strip()) <= 40 and len(key.split()) <= 6):
        return False
    # No digits, contact punctuation, mixed-script tokens or invisible control characters.
    if not all(re.fullmatch("[a-z]+|[ء-ي]+", word) for word in key.split()):
        return False
    if any(unicodedata.category(char).startswith("C") for char in value):
        return False
    compact = key.replace(" ", "")
    return not (set(key.split()) & DENIED or re.search(
        "https?|www|porn|fuck|onlyfans|xxx|اباح|سكس|شرموط|قحب", compact
    ))
