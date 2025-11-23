import json
import random
import os
from faker import Faker

fake = Faker()

# ------------------------ CONFIG ------------------------

N_TRAIN = 2000
N_DEV = 300
# DO NOT overwrite real test.jsonl since assignment provided one
WRITE_SYNTHETIC_TEST = False
N_TEST = 300

FILLERS = ["uh", "um", "basically", "actually", "like", "you know", "so", "i mean"]
HOMOPHONES = {
    "their": "there",
    "there": "their",
    "they're": "their",
    "to": "too",
    "too": "two",
    "two": "too",
    "card": "cart",
    "phone": "fone",
    "email": "e mail",
    "credit": "credit",
    "bill": "build",
    "mark": "marc",
    "rose": "rows",
    "may": "mae",
}
AMBIGUOUS_NAMES = [
    "bill",
    "mark",
    "may",
    "april",
    "june",
    "summer",
    "autumn",
    "pat",
    "chris",
    "alex",
    "robin",
    "casey",
    "ash",
    "cliff",
    "rose",
]
MISSPELL_PROB = 0.15
SPOKEN_EMAIL_PROB = 0.7

DIGIT_WORDS = ["zero","one","two","three","four","five","six","seven","eight","nine"]

# ------------------------ HELPER FUNCTIONS ------------------------

def random_misspell(word):
    """Add simple random misspellings to simulate STT noise."""
    if len(word) <= 4 or random.random() > MISSPELL_PROB:
        return word

    r = random.random()
    if r < 0.33:  # drop letter
        idx = random.randint(1, len(word)-2)
        return word[:idx] + word[idx+1:]
    elif r < 0.66:  # swap letters
        idx = random.randint(1, len(word)-3)
        return word[:idx] + word[idx+1] + word[idx] + word[idx+2:]
    else:  # replace with random character
        idx = random.randint(1, len(word)-2)
        return word[:idx] + random.choice("abcdefghijklmnopqrstuvwxyz") + word[idx+1:]


def maybe_misspell_phrase(phrase):
    """Apply random misspelling token-wise so multi-word entities stay readable."""
    tokens = phrase.split()
    if not tokens:
        return phrase
    return " ".join(random_misspell(tok) for tok in tokens)


def spoken_digits(num_str):
    """Convert digits to noisy spoken style: 'double two', 'triple five', 'oh', etc."""
    def word_style():
        words = []
        i = 0
        while i < len(num_str):
            if i+2 < len(num_str) and num_str[i] == num_str[i+1] == num_str[i+2] and random.random() < 0.2:
                words.append("triple " + DIGIT_WORDS[int(num_str[i])])
                i += 3
            elif i+1 < len(num_str) and num_str[i] == num_str[i+1] and random.random() < 0.4:
                words.append("double " + DIGIT_WORDS[int(num_str[i])])
                i += 2
            else:
                d = num_str[i]
                if d == "0" and random.random() < 0.5:
                    words.append("oh")
                else:
                    words.append(DIGIT_WORDS[int(d)])
                i += 1
        return " ".join(words)

    def grouped_digits(group_sizes):
        digits = []
        idx = 0
        for g in group_sizes:
            chunk = num_str[idx:idx+g]
            if not chunk:
                break
            digits.append(chunk)
            idx += g
        if idx < len(num_str):
            digits.append(num_str[idx:])
        separator = random.choice([" ", " - ", " slash "])
        return separator.join(digits)

    if random.random() < 0.5:
        if len(num_str) >= 12:
            return grouped_digits([4, 4, 4, 4])
        return grouped_digits([3, 3, 4])
    return word_style()


def spoken_email(email):
    """Convert an email to STT format: 'john dot doe at gmail dot com'."""
    if "@" not in email:
        return email
    user, domain = email.split("@", 1)
    domain_parts = [p for p in domain.split(".") if p]
    spoken_user = user.replace(".", " dot ")
    spoken_domain = " dot ".join(domain_parts) if domain_parts else domain
    return spoken_user + " at " + spoken_domain


NUMBER_WORDS = {
    0: "zero",
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
    11: "eleven",
    12: "twelve",
    13: "thirteen",
    14: "fourteen",
    15: "fifteen",
    16: "sixteen",
    17: "seventeen",
    18: "eighteen",
    19: "nineteen",
}

TENS_WORDS = {
    2: "twenty",
    3: "thirty",
    4: "forty",
    5: "fifty",
    6: "sixty",
    7: "seventy",
    8: "eighty",
    9: "ninety",
}


ORDINAL_WORDS = {
    1: "first",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
    9: "ninth",
    10: "tenth",
    11: "eleventh",
    12: "twelfth",
    13: "thirteenth",
    14: "fourteenth",
    15: "fifteenth",
    16: "sixteenth",
    17: "seventeenth",
    18: "eighteenth",
    19: "nineteenth",
    20: "twentieth",
    21: "twenty first",
    22: "twenty second",
    23: "twenty third",
    24: "twenty fourth",
    25: "twenty fifth",
    26: "twenty sixth",
    27: "twenty seventh",
    28: "twenty eighth",
    29: "twenty ninth",
    30: "thirtieth",
    31: "thirty first",
}


def number_to_words(n: int) -> str:
    if n < 20:
        return NUMBER_WORDS[n]
    if n < 100:
        tens = n // 10
        rest = n % 10
        if rest == 0:
            return TENS_WORDS.get(tens, str(n))
        return TENS_WORDS.get(tens, str(tens * 10)) + " " + NUMBER_WORDS.get(rest, str(rest))
    return str(n)


def ordinal_day(n: int) -> str:
    return ORDINAL_WORDS.get(n, f"{n}th")


def year_to_words(year: int) -> str:
    tail = year % 100
    if random.random() < 0.5:
        if tail == 0:
            return "two thousand"
        return f"{NUMBER_WORDS[2]} thousand {number_to_words(tail)}"
    first = year // 100
    second = year % 100
    if second == 0:
        return number_to_words(first)
    return number_to_words(first) + " " + number_to_words(second)


def slash_style_date(m: int, d: int, y: int, spoken: bool) -> str:
    if spoken:
        return f"{number_to_words(m)} slash {number_to_words(d)} slash {year_to_words(y)}"
    return f"{m}/{d}/{y}"


def make_date():
    """Return a spoken-style date."""
    d = fake.date()
    y, m, day = map(int, d.split("-"))
    month_name = fake.month_name().lower()
    variant = random.random()
    if variant < 0.3:
        return f"{day} {month_name} {y}"
    if variant < 0.6:
        return f"{ordinal_day(day)} {month_name} {year_to_words(y)}"
    if variant < 0.8:
        return f"{number_to_words(day)} of {month_name} {year_to_words(y)}"
    spoken_slash = random.random() < 0.5
    return slash_style_date(m, day, y, spoken_slash)


def insert_fillers(text):
    """Insert filler words randomly."""
    words = text.split()
    out = []
    for w in words:
        out.append(w)
        if random.random() < 0.1:
            out.append(random.choice(FILLERS))
    return " ".join(out)


def apply_homophones(text):
    """Randomly swap words/phrases with homophone-like alternatives."""
    if random.random() > 0.3:
        return text
    words = text.split()
    for i, w in enumerate(words):
        lower = w.lower()
        replacement = HOMOPHONES.get(lower)
        if replacement and random.random() < 0.3:
            words[i] = replacement
    return " ".join(words)


def maybe_change_case(text):
    """Randomly adjust casing to mimic STT output."""
    r = random.random()
    if r < 0.4:
        return text.lower()
    if r < 0.5:
        return text.upper()
    if r < 0.7:
        parts = text.split()
        for i in range(0, len(parts), 2):
            parts[i] = parts[i].lower()
        return " ".join(parts)
    return text


def mix_city_location(city_val: str, location_val: str) -> str:
    if random.random() < 0.4:
        pattern = random.choice(
            [
                f"{location_val} near {city_val}",
                f"{city_val} downtown",
                f"{city_val} central station",
                f"{city_val} plaza",
            ]
        )
        return pattern
    return location_val


def make_example():
    """Generate a noisy example with correct entity spans."""
    positive_templates = [
        "my credit card number is {cc} please note",
        "contact number is {phone} and email is {email}",
        "send message to {email} and call {name} on {phone}",
        "my name is {name} i live in {city} near {location}",
        "booking for {date} under {name} please confirm",
        "deliver to {location} in {city} contact {phone}",
        "update profile email from {email} to {email2}",
        "meeting scheduled on {date} with {name} from {city}",
        "ship items to {location} in {city} by {date} thanks",
        "please charge credit card {cc} on {date} and reach {name}",
        "card {cc} belongs to {name} call on {phone}",
        "currently staying near {location} around {city} city center",
        "pickup from {location} near {city} and drop at {city_alt}",
        "traveling from {city_alt} but now in {city} close to {location}",
        "send documents to {email} copy {email2} and confirm by {date}",
        "need courier to {location} by {date} contact {phone}",
        "call {name} from {city} about card {cc}",
    ]
    negative_templates = [
        "just checking status of my last order nothing sensitive here",
        "please remind me to call the office tomorrow morning",
        "can you repeat the instructions i missed the first part",
        "discussion was about shipping delays no personal info shared",
        "we were just chatting about weather and weekend plans",
    ]

    negative_templates.extend(
        [
            "my order id is {num} check delivery status",
            "ticket number {num} still pending nothing else to add",
            "i bought a samsung phone last week no issues now",
            "schedule meeting on monday afternoon no dates yet",
            "mark the bill as paid and archive it",
        ]
    )

    if random.random() < 0.2:
        text = random.choice(negative_templates).format(num=random.randint(10000, 99999))
        text = insert_fillers(text)
        text = apply_homophones(text)
        text = maybe_change_case(text)
        return text, []

    cc_raw = fake.credit_card_number()
    phone_raw = fake.msisdn()
    email_raw = fake.email()
    email2_raw = fake.email()
    if random.random() < 0.2:
        name_raw = random.choice(AMBIGUOUS_NAMES).title()
    else:
        name_raw = fake.name()
    city_raw = fake.city()
    city_alt_raw = fake.city()
    location_raw = fake.street_name()
    date_raw = make_date()

    cc_val = spoken_digits(cc_raw) if random.random() < 0.5 else cc_raw
    phone_val = spoken_digits(phone_raw) if random.random() < 0.5 else phone_raw
    email_val = spoken_email(email_raw) if random.random() < SPOKEN_EMAIL_PROB else email_raw
    email2_val = spoken_email(email2_raw) if random.random() < SPOKEN_EMAIL_PROB else email2_raw

    name_val = maybe_misspell_phrase(name_raw)
    city_val = maybe_misspell_phrase(city_raw)
    city_alt_val = maybe_misspell_phrase(city_alt_raw)
    location_val = maybe_misspell_phrase(location_raw)
    location_val = mix_city_location(city_val, location_val)

    values = {
        "cc": cc_val,
        "phone": phone_val,
        "email": email_val,
        "email2": email2_val,
        "name": name_val,
        "city": city_val,
        "city_alt": city_alt_val,
        "location": location_val,
        "date": date_raw,
    }

    text = random.choice(positive_templates).format(**values)
    if random.random() < 0.3:
        extra = random.choice(negative_templates).format(num=random.randint(1000, 99999))
        text = text + " " + extra
    text = insert_fillers(text)
    text = apply_homophones(text)
    text = maybe_change_case(text)

    # Build spans
    entities = []
    used_ranges = []

    def add_entity(label, value):
        if not value:
            return
        span = find_non_overlapping_span(text, value, used_ranges)
        if span is None:
            return
        start, end = span
        entities.append(
            {
                "start": start,
                "end": end,
                "label": label,
            }
        )

    for label, key in [
        ("CREDIT_CARD", "cc"),
        ("PHONE", "phone"),
        ("EMAIL", "email"),
        ("EMAIL", "email2"),
        ("PERSON_NAME", "name"),
        ("DATE", "date"),
        ("CITY", "city"),
        ("LOCATION", "location")
        ,
        ("CITY", "city_alt"),
    ]:
        value = values[key]
        add_entity(label, value)

    return text, entities


def find_non_overlapping_span(text, value, used_ranges):
    """Locate `value` in `text` without overlapping previously used spans."""
    text_lower = text.lower()
    value_lower = value.lower()
    start_pos = 0
    while start_pos < len(text_lower):
        idx = text_lower.find(value_lower, start_pos)
        if idx == -1:
            return None
        end = idx + len(value)
        overlap = any(not (end <= s or idx >= e) for s, e in used_ranges)
        if not overlap:
            used_ranges.append((idx, end))
            return idx, end
        start_pos = idx + 1
    return None


def write_jsonl(path, n, include_entities=True):
    with open(path, "w") as f:
        for i in range(n):
            text, ents = make_example()
            item = {"id": f"utt_{i:05d}", "text": text}
            if include_entities:
                item["entities"] = ents
            f.write(json.dumps(item) + "\n")


# ------------------------ MAIN ------------------------

if __name__ == "__main__":

    # Correct folder: data is adjacent to src
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")

    os.makedirs(data_dir, exist_ok=True)

    print("Writing train.jsonl ...")
    write_jsonl(os.path.join(data_dir, "train.jsonl"), N_TRAIN)

    print("Writing dev.jsonl ...")
    write_jsonl(os.path.join(data_dir, "dev.jsonl"), N_DEV)

    if WRITE_SYNTHETIC_TEST:
        print("Writing synthetic test.jsonl ...")
        write_jsonl(os.path.join(data_dir, "test.jsonl"), N_TEST, include_entities=False)
    else:
        print("Skipping test.jsonl — using the test file provided in assignment.")

    print("✓ Dataset generation complete.")
