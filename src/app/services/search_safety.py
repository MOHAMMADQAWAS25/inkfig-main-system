"""Screen shared search text for contact details, unsafe content and abuse."""
import re
import unicodedata


def normalize_phrase(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).lower()
    text = text.translate(str.maketrans("أإآٱى", "ااااي", "ـًٌٍَُِّْٰ"))
    return " ".join(text.split())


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
    # Keep explicit contact and self-identification markers out of public suggestions.
    if re.search(r"(?:^| )(?:my name is|my number is|contact me|اسمي|رقمي|بريدي|هاتفي)(?: |$)", key):
        return False
    if re.search(r" (?:dot|نقطه|نقطة) (?:com|net|org|edu|كوم)(?: |$)", key):
        return False
    compact = key.replace(" ", "")
    return not (set(key.split()) & DENIED or re.search(
        "https?|www|porn|fuck|onlyfans|xxx|اباح|سكس|شرموط|قحب", compact
    ))
