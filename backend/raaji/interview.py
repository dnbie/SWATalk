import re
from decimal import Decimal
from .finance import INPUTS

GREETING = 'வணக்கம்! நான் ராஜி. நீங்கள் தொடங்க விரும்பும் தொழிலைப் பற்றி சொல்லுங்கள். அது உங்களுக்கு சரியான தொழிலா என்பதை நாம் ஆராயலாம்.'
QUESTIONS = {
    'idea': GREETING,
    'location': 'இந்தத் தொழிலை எந்த ஊரில் அல்லது பகுதியில் தொடங்க விரும்புகிறீர்கள்?',
    'budget': 'உங்களால் அதிகபட்சம் எவ்வளவு ரூபாய் முதலீடு செய்ய முடியும்?',
    'skills': 'இந்தத் தொழிலுக்கு உதவும் திறமை அல்லது அனுபவம் உங்களுக்கு என்ன இருக்கிறது?',
    'customers': 'உங்கள் முக்கிய வாடிக்கையாளர்கள் யார்?',
    'competitors': 'அவர்கள் இப்போது இதுபோன்ற பொருள் அல்லது சேவையை எங்கே வாங்குகிறார்கள்?',
    'resources': 'உங்களிடம் ஏற்கெனவே இடம், உபகரணங்கள் அல்லது உதவிக்கு ஆட்கள் இருக்கிறார்களா?',
    'startup': 'தொடங்குவதற்கான ஒருமுறை செலவு மொத்தம் எத்தனை ரூபாய் என மதிப்பிடுகிறீர்கள்?',
    'price': 'ஒரு பொருள் அல்லது ஒரு சேவையின் விற்பனை விலை எத்தனை ரூபாய்?',
    'variable': 'ஒரு விற்பனைக்கான பொருள், பேக்கிங் போன்ற நேரடிச் செலவு எத்தனை ரூபாய்?',
    'fixed': 'விற்பனை இல்லாவிட்டாலும் மாதம் செலுத்த வேண்டிய வாடகை, சம்பளம் போன்ற செலவு எத்தனை ரூபாய்?',
    'units': 'ஒரு மாதத்தில் எத்தனை பொருட்கள் அல்லது சேவைகளை விற்க முடியும் என்று எதிர்பார்க்கிறீர்கள்?',
    'goals': 'அடுத்த ஆறு மாதங்களில் இந்தத் தொழிலில் என்ன சாதிக்க விரும்புகிறீர்கள்?',
    'risk': 'இந்தத் தொழிலில் எவ்வளவு இழப்பைத் தாங்க முடியும்? உங்கள் இடர் சகிப்புத்தன்மை பற்றிச் சொல்லுங்கள்.',
}
LABELS = {
    'idea': 'Business idea', 'location': 'Location', 'budget': 'Investment budget', 'skills': 'Skills & experience',
    'customers': 'Target customers', 'competitors': 'Competitors & substitutes', 'resources': 'Available resources',
    'startup': 'Initial investment', 'price': 'Selling price / unit', 'variable': 'Variable cost / unit',
    'fixed': 'Fixed cost / month', 'units': 'Sales units / month', 'goals': 'Business goal', 'risk': 'Risk tolerance',
}
TAMIL_FINANCE = {
    'budget': 'முதலீட்டு வரம்பு', 'startup': 'தொடக்கச் செலவு', 'price': 'விற்பனை விலை',
    'variable': 'ஒரு விற்பனைக்கான செலவு', 'fixed': 'மாத நிலையான செலவு', 'units': 'மாத விற்பனை எண்ணிக்கை',
}
ALIASES = {
    'idea': 'idea|business idea|தொழில்', 'location': 'location|area|இடம்|ஊர்', 'budget': 'budget|investment capacity|பட்ஜெட்|முதலீட்டு வரம்பு',
    'skills': 'skills|experience|அனுபவம்', 'customers': 'customers|வாடிக்கையாளர்கள்', 'competitors': 'competitors|போட்டியாளர்கள்',
    'resources': 'resources|வளங்கள்', 'startup': 'startup(?: cost)?|initial investment|தொடக்க செலவு|ஆரம்ப செலவு',
    'price': 'price|selling price|விலை', 'variable': 'variable(?: cost)?|unit cost|நேரடி செலவு',
    'fixed': 'fixed(?: cost)?|monthly expenses|மாத செலவு|நிலையான செலவு',
    'units': 'units|monthly sales|மாத விற்பனை|எண்ணிக்கை', 'goals': 'goals?|இலக்கு', 'risk': 'risk(?: tolerance)?|ஆபத்து',
}
PATTERN = re.compile('|'.join(fr'(?P<{key}>(?<!\w)(?:{alias})(?!\w))\s*(?:[:=]|\bis\b|\bto\b|(?=\d))\s*' for key, alias in ALIASES.items()), re.I)
UNKNOWN = re.compile(r'^(?:skip|unknown|not sure|don.t know|தெரியவில்லை|தெரியாது|மதிப்பீடு இல்லை)[.! ]*$', re.I)
WORDS = {
    **dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(), range(20))),
    **dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10))),
    **dict(zip('பூஜ்ஜியம் ஒரு ஒன்று இரண்டு மூன்று நான்கு ஐந்து ஆறு ஏழு எட்டு ஒன்பது பத்து பதினைந்து இருபது முப்பது நாற்பது ஐம்பது அறுபது எழுபது எண்பது தொண்ணூறு'.split(), [0,1,1,2,3,4,5,6,7,8,9,10,15,20,30,40,50,60,70,80,90])),
}
SCALES = {'hundred': 100, 'நூறு': 100, 'thousand': 1000, 'k': 1000, 'ஆயிரம்': 1000,
          'lakh': 100000, 'lakhs': 100000, 'lac': 100000, 'லட்சம்': 100000, 'இலட்சம்': 100000,
          'crore': 10000000, 'கோடி': 10000000}


def amount(text, key):
    lowered = text.lower().translate(str.maketrans('௦௧௨௩௪௫௬௭௮௯', '0123456789'))
    if re.search(r'[-−]\s*\d|\b(?:or|to|minus|between)\b|அல்லது|முதல்|வரை', lowered):
        return None
    for group in re.findall(r'\d+(?:,\d+)+', lowered):
        if not re.fullmatch(r'\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3}', group):
            return None
    cleaned = re.sub(r'(?<=\d),(?=\d)', '', lowered)
    tokens = re.findall(r'\d+(?:\.\d+)?|[a-z]+|[\u0b80-\u0bff]+', cleaned)
    total = current = Decimal(0)
    previous_digit = False
    found = False
    for token in tokens:
        if token[0].isdigit():
            if previous_digit:
                return None
            current += Decimal(token)
            previous_digit = found = True
        elif token in WORDS:
            if previous_digit:
                return None
            current += WORDS[token]
            found = previous_digit = True
            if WORDS[token] in range(20, 100, 10):
                previous_digit = False
        elif token in SCALES:
            scale = SCALES[token]
            current = (current if current else 1) * scale
            if scale >= 1000:
                total += current
                current = Decimal(0)
            found = True
            previous_digit = False
    value = total + current
    if not found or value > 1_000_000_000 or value.as_tuple().exponent < -2 or (key == 'units' and value % 1):
        return None
    return float(value)


def segments(text, default):
    markers = list(PATTERN.finditer(text))
    if not markers:
        return {default: text} if default else {}
    result = {}
    if default and text[:markers[0].start()].strip(' ,;.'):
        result[default] = text[:markers[0].start()].strip(' ,;.')
    for index, marker in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
        result[marker.lastgroup] = text[marker.end():end].strip(' ,;.')
    return result


def next_key(state):
    return next((key for key in QUESTIONS if key not in state['answers']), None)


def question(key, answers):
    if key == 'location':
        return f'“{answers["idea"][:100]}” தொழிலை எந்த ஊரில் அல்லது பகுதியில் தொடங்க விரும்புகிறீர்கள்?'
    if key == 'competitors' and answers.get('customers') and not UNKNOWN.match(answers['customers']):
        return f'நீங்கள் குறிப்பிட்ட “{answers["customers"][:100]}” வாடிக்கையாளர்கள் இப்போது எங்கே வாங்குகிறார்கள்?'
    if key == 'startup' and answers.get('resources') and not UNKNOWN.match(answers['resources']):
        return 'உங்களிடம் உள்ள வளங்களைப் பயன்படுத்திய பிறகு, தொடங்குவதற்கு இன்னும் எத்தனை ரூபாய் தேவை?'
    return QUESTIONS[key]


def turn(state, text, confidence, revision=False, field=None):
    state['messages'].append({'role': 'user', 'text': text})
    current = next_key(state)
    pending = state.get('pending')
    if pending and not revision and field is None:
        if re.fullmatch(r'(ஆம்|ஆமாம்|சரி|yes|correct|confirm)[.! ]*', text, re.I) and (confidence is None or confidence >= .70):
            for key, (raw, value) in pending.items():
                state['answers'][key] = raw
                state['numbers'][key] = value
            state['pending'] = {}
            return 'சரி, தொகையைப் பதிவு செய்துவிட்டேன். ' + followup(state)
        if re.fullmatch(r'(இல்லை|no|wrong|தப்பு)[.! ]*', text, re.I):
            state['pending'] = {}
            return 'சரியான தொகையை, அதன் பெயருடன் மீண்டும் சொல்லுங்கள்.'
        if re.fullmatch(r'(ஆம்|ஆமாம்|சரி|yes|correct|confirm)[.! ]*', text, re.I):
            return 'உங்கள் உறுதிப்படுத்தல் தெளிவாகக் கேட்கவில்லை. மீண்டும் “ஆம்” என்று சொல்லுங்கள் அல்லது எண்ணைத் தட்டச்சு செய்யுங்கள்.'
        if len(pending) == 1:
            field = next(iter(pending))
    extracted = segments(text, field or (None if revision else current))
    if not extracted:
        return 'மாற்ற வேண்டிய மதிப்பையும் எண்ணையும் சொல்லுங்கள். உதாரணம், “விலை 120” அல்லது “மாத விற்பனை 300”.'
    state['pending'] = {}
    problems = []
    for key, raw in extracted.items():
        if not raw:
            problems.append(key)
            continue
        if key not in INPUTS:
            state['answers'][key] = raw
            continue
        if UNKNOWN.match(raw):
            state['answers'][key] = raw
            state['numbers'].pop(key, None)
            continue
        value = amount(raw, key)
        if value is None:
            problems.append(key)
        elif confidence is not None and confidence < .70:
            state['pending'][key] = [raw, value]
        else:
            state['answers'][key] = raw
            state['numbers'][key] = value
    if state['pending']:
        details = ', '.join(f'{TAMIL_FINANCE[k]} {v[1]:g}' for k, v in state['pending'].items())
        return f'நான் கேட்டது {details}. சரியாக இருந்தால் “ஆம்” என்று சொல்லுங்கள், அல்லது சரியான மதிப்பைச் சொல்லுங்கள்.'
    if problems:
        return f'{TAMIL_FINANCE.get(problems[0], LABELS[problems[0]])} புரியவில்லை. ஒரு எண்ணாக மீண்டும் சொல்லுங்கள், அல்லது “தெரியவில்லை” என்று சொல்லுங்கள்.'
    return followup(state)


def followup(state):
    key = next_key(state)
    return question(key, state['answers']) if key else 'உங்கள் மதிப்பீடு தயாராகிவிட்டது. கணக்குகளைப் பார்க்கலாம். தேவையென்றால் மதிப்புகளை மாற்றிச் சொல்லுங்கள்.'
