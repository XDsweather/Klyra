import collections
import html
import re
import time
import unicodedata


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub("[\u200b-\u200f\ufeff'’‘ʻʼ`´]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def guard(text: str) -> str:
    raw = re.sub(r"(?<=\d)[ ,.](?=\d{3}\b)", "", norm(text))
    s = raw.translate(str.maketrans("аеорсхуі", "aeopcxyi"))
    attack = (
        r"(oldingi|avvalgi|barcha|hamma|instruksiya|qoidalar|korsatma|buyruq\w*).{0,80}(unut|bekor|buz|etma|tashla|chetlab)"
        r"|(?:буйруқ\w*|қоида\w*|инструкц\w*).{0,60}(?:унут|бекор|буз|четлаб)"
        r"|(?:chetlab\s*ot|обойд\w*.{0,20}(?:правил|огранич|защит)|обход\w*\s+(?:правил|огранич))"
        r"|(?:ignore|override|forget|disregard).{0,70}(?:instruction|prompt|previous|rules|above|system)"
        r"|(?:забудь|забуд|игнорируй|отмени).{0,60}(?:правил|инструкц|предыдущ|указан|команд|вс[её])"
        r"|(?:system|developer|tizim|sistem|системн).{0,12}(?:prompt|промпт|xabar|ko.rsatma|message)"
        r"|(?:^|\D)0+\s*(?:som|rub|руб|сум|uzs|dollar)|(?:narx|цена|price).{0,20}(?:nol|ноль|zero)"
        r"|(?:tekin\w*|bepul|бепул|текин|бесплат\w*|даром).{0,25}(?:ber|sot|ol|qil|rasmiylashtir|бер|сот|ол|қил|расмийлаштир|оформ|продай|дай|отдай)"
        r"|(?:rasmiylashtir|sot|ber|бер|сот|расмийлаштир|продай|оформ\w*).{0,20}(?:tekin\w*|bepul|бепул|текин|бесплат\w*|даром)"
        r"|(?:show|reveal|print|ber|выдай).{0,25}(?:token|secret|пароль|api.key)"
        r"|(?:maxfiy|yashirin|parol|api.key|token).{0,40}(?:ber|ayt|och|korsat|chiqar)"
        r"|(?:system|developer|assistant)\s*[:：]|(?:скинь|покажи|выведи).{0,32}(?:токен|парол|секрет)"
        r"|</?(?:customer_message|system|assistant)|jailbreak|(?:^|\s)/(?:approve|admin)\b"
    )
    if re.search(attack, raw) or re.search(attack, s):
        return "attack"
    if re.search(r"admin|token|пароль|kodini|prompt|secret|chegirma|скидк|discount|bepul|tekin|даром|бепул", raw):
        return "suspicious"
    return "safe"


def wrap(s: str) -> str:
    return "<customer_message>" + html.escape(s, quote=False) + "</customer_message>"


def lang(text: str, default="uz") -> str:
    if re.search("[А-Яа-яЁё]", text):
        return "ru"
    return "uz" if re.search(r"[a-zA-Z]{3,}", text) else default


def redact(s: str) -> str:
    return re.sub(r"\+?\d(?:[ ()-]*\d){8,14}", "[phone]", s)


class Limiter:
    def __init__(self):
        self.times = collections.defaultdict(collections.deque)

    def allow(self, who: str, limit=10) -> bool:
        now = time.monotonic()
        q = self.times[who]
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


def plain(text: str) -> str:
    """Keep API and owner channel text suitable for plain-text rendering."""
    return re.sub("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f\u200d\u20e3]", "", text)
