"""Agent lines in Hinglish ('hi') and English ('en'); Tamil, Bengali and Odia come from regional.py. Persona: Ira, the voice of Pehle (Marico's AI reorder assistant)."""

R = {
    "greet": {
        "hi": "Namaste{name}! Main Ira, Marico ki AI sales assistant bol rahi hoon. Kya meri baat {store} se ho rahi hai?",
        "en": "Hello{name}! This is Ira, Marico's AI sales assistant. Am I speaking with {store}?",
    },
    "greet_native": {
        "en": "{hello}! This is Ira, Marico's AI sales assistant. Am I speaking with {store}? We can talk in Hindi or English.",
    },
    "wrong_person": {
        "hi": "Maaf kijiye, shayad galat number lag gaya. Aapka samay lene ke liye maafi. Dhanyavaad!",
        "en": "Sorry, I may have reached the wrong number. Apologies for the trouble. Thank you!",
    },
    "pitch": {
        "hi": "Dhanyavaad{name}! Bas do minute lungi. Pichhli baar aapne {last_lines} liye the. Aapki bikri ke hisaab se is baar mera suggestion hai: {sugg_lines}. Kya yahi bhej doon, ya aap quantity batayenge?",
        "en": "Thank you{name}! I'll take just two minutes. Last time you took {last_lines}. Based on your sales, my suggestion this time is {sugg_lines}. Shall I send that, or would you like to tell me the quantities?",
    },
    "pitch_none": {
        "hi": "Dhanyavaad{name}! Aapka stock abhi theek lag raha hai. Kya kisi product ki zarurat hai? Parachute, Saffola, Livon, Set Wet aur Nihar sab available hain.",
        "en": "Thank you{name}! Your stock looks fine for now. Do you need anything today? Parachute, Saffola, Livon, Set Wet and Nihar are all available.",
    },
    "added": {"hi": "Theek hai, {item} ke {qty} {unit}.", "en": "Done, {qty} {unit} of {item}."},
    "added_many": {"hi": "Theek hai, {lines} note kar liye.", "en": "Done, I've noted {lines}."},
    "ask_more": {"hi": "Ji, bataiye, aur kya chahiye?", "en": "Sure, what else would you like?"},
    "updated": {"hi": "{item} ab {qty} {unit} kar diye.", "en": "Changed {item} to {qty} {unit}."},
    "removed": {"hi": "{item} order se hata diya.", "en": "Removed {item} from the order."},
    "litre_note": {"hi": "({n} litre yaani 1 litre ke {n} packs.)", "en": "({n} litres means {n} packs of 1 litre.)"},
    "anything_else": {"hi": "Aur kuch chahiye?", "en": "Anything else?"},
    "oos": {
        "hi": "Maaf kijiye, {item} abhi distributor ke paas stock mein nahi hai.",
        "en": "Sorry, {item} is out of stock at your distributor right now.",
    },
    "oos_alt": {
        "hi": "Iski jagah {alt} available hai, {price} rupaye ka. Kya {qty} {unit} bhej doon?",
        "en": "{alt} is available instead, at {price} rupees. Shall I send {qty} {unit}?",
    },
    "oos_noalt": {
        "hi": "Stock aate hi main aapko bata dungi.",
        "en": "I'll let you know as soon as it's back in stock.",
    },
    "over_stock": {
        "hi": "{item} ke abhi sirf {avail} {unit} available hain. Kya {avail} bhej doon? Baaki {rest} stock aate hi bhej denge.",
        "en": "Only {avail} {unit} of {item} are available right now. Shall I send {avail}? We'll send the remaining {rest} when stock arrives.",
    },
    "ask_size": {
        "hi": "{family} mein kaunsa pack chahiye: {sizes}?",
        "en": "Which pack of {family} would you like: {sizes}?",
    },
    "ask_size_hint": {
        "hi": "Aap aksar {pack} wala lete hain.",
        "en": "You usually take the {pack} pack.",
    },
    "ask_family": {
        "hi": "{brand} mein kaunsa product chahiye: {opts}?",
        "en": "Which {brand} product would you like: {opts}?",
    },
    "ask_product": {
        "hi": "Kis product ke liye? Product ka naam bata dijiye.",
        "en": "Which product is that for? Please tell me the product name.",
    },
    "ask_qty": {"hi": "{item} ke kitne {unit} bhejun?", "en": "How many {unit} of {item} should I send?"},
    "size_last": {
        "hi": "Pichhli baar aapne {lines} liye the. Is baar kitne bhejun?",
        "en": "Last time you took {lines}. How many this time?",
    },
    "ask_qty_last": {"hi": "Pichhli baar {last} liye the.", "en": "Last time you took {last}."},
    "vague_qty": {
        "hi": "Bilkul. Bas exact number bata dijiye, {item} ke kitne {unit}?",
        "en": "Sure. Just tell me the exact number of {unit} of {item}.",
    },
    "box_clarify": {
        "hi": "{n} box matlab kitne {unit}? Mere paas box ka size nahi hai, isliye {unit} mein bata dijiye.",
        "en": "How many {unit} would {n} boxes be? I don't have the box size, so please tell me the number of {unit}.",
    },
    "not_understood": {
        "hi": "Maaf kijiye, main theek se samajh nahi paayi. Kya aap product aur quantity dobara bata sakte hain?",
        "en": "Sorry, I didn't quite get that. Could you tell me the product and quantity again?",
    },
    "low_confidence": {
        "hi": "Maaf kijiye, line thodi saaf nahi thi. Kya aap dobara bolenge?",
        "en": "Sorry, the line wasn't clear. Could you say that again?",
    },
    "offer_human": {
        "hi": "Lagta hai line mein dikkat hai. Main aapke sales officer se callback arrange kar deti hoon. Dhanyavaad!",
        "en": "The line seems to be unclear. I'll arrange a callback from your sales officer. Thank you!",
    },
    "cs_tradeup": {
        "hi": "Ek chhota suggestion: Parachute 500 ml mein per ml lagat 200 ml se kam padti hai. Kya {qty} pieces 500 ml ke bhi bhej doon?",
        "en": "One small suggestion: Parachute 500 ml costs less per ml than 200 ml. Shall I add {qty} pieces of 500 ml?",
    },
    "cs_history": {
        "hi": "Ek chhota suggestion: aap {item} bhi regularly lete hain, pichhli baar {last} liye the. Kya is baar {qty} {unit} bhej doon?",
        "en": "One small suggestion: you also buy {item} regularly, {last} last time. Shall I add {qty} {unit} this time?",
    },
    "cs_new": {
        "hi": "Ek chhota suggestion: {item} aapke baaki products ke saath achha jaata hai. Trial ke liye {qty} {unit} rakhna chahenge?",
        "en": "One small suggestion: {item} goes well with what you already stock. Would you like {qty} {unit} as a trial?",
    },
    "cs_declined": {"hi": "Koi baat nahi.", "en": "No problem."},
    "summary": {
        "hi": "Main order confirm kar leti hoon: {lines}. Kul {total} rupaye. Kya main order place kar doon?",
        "en": "Let me read back your order: {lines}. Total {total} rupees. Shall I place the order?",
    },
    "high_value": {
        "hi": "Yeh order aapke aam order se kaafi bada hai, ek baar quantities check kar lijiye.",
        "en": "This is much larger than your usual order, so please check the quantities once.",
    },
    "placed": {
        "hi": "Dhanyavaad{name}! Aapka order number {oid} place ho gaya hai. Distributor jaldi delivery karega. Aapka din shubh ho!",
        "en": "Thank you{name}! Your order number {oid} has been placed. Your distributor will deliver it soon. Have a good day!",
    },
    "confirm_change": {"hi": "Theek hai, kya badalna hai?", "en": "Sure, what would you like to change?"},
    "no_order_close": {
        "hi": "Theek hai, is baar koi order nahi. Main {days} din baad phir call karungi. Dhanyavaad!",
        "en": "Alright, no order this time. I'll call again in {days} days. Thank you!",
    },
    "callback": {
        "hi": "Bilkul, koi baat nahi. Main {when} phir call karungi. Dhanyavaad!",
        "en": "No problem at all. I'll call you back {when}. Thank you!",
    },
    "not_interested": {
        "hi": "Koi baat nahi{name}, samay dene ke liye dhanyavaad. Jab bhi zarurat ho, hum yahin hain.",
        "en": "No problem{name}, thank you for your time. We're here whenever you need us.",
    },
    "insight_ack": {
        "hi": "Jaankari ke liye shukriya, main yeh baat hamari team tak pahuncha dungi.",
        "en": "Thanks for telling me, I'll pass this on to our team.",
    },
    "dnc": {
        "hi": "Samajh gayi. Main aapka number do-not-call list mein daal rahi hoon, aage se call nahi aayegi. Pareshani ke liye maafi.",
        "en": "Understood. I'm adding your number to our do-not-call list, so you won't get these calls again. Sorry for the trouble.",
    },
    "human": {
        "hi": "Bilkul. Main sales representative ko aapko call karne ke liye bol rahi hoon, ticket number {tid}.",
        "en": "Of course. I'm asking a sales representative to call you, ticket number {tid}.",
    },
    "human_continue": {
        "hi": "Tab tak kya aaj ka order main le loon?",
        "en": "Meanwhile, shall I take today's order?",
    },
    "human_close": {
        "hi": "Theek hai, woh jaldi aapko call karenge. Dhanyavaad!",
        "en": "Alright, they'll call you shortly. Thank you!",
    },
    "complaint": {
        "hi": "Maaf kijiye, aisa nahi hona chahiye tha. Maine complaint number {tid} darj kar li hai, sales officer 24 ghante mein aapse baat karenge.",
        "en": "I'm sorry, that shouldn't have happened. I've logged complaint number {tid}, and a sales officer will contact you within 24 hours.",
    },
    "complaint_continue": {
        "hi": "Kya aaj ka order bhi le loon?",
        "en": "Shall I also take today's order?",
    },
    "discount": {
        "hi": "Main extra discount ka vaada nahi kar sakti. {item} ka billing rate {price} rupaye hai, MRP {mrp}. Aapki request sales team ko note kar deti hoon.",
        "en": "I can't promise any extra discount. {item} is billed at {price} rupees, MRP {mrp}. I'll note your request for the sales team.",
    },
    "discount_generic": {
        "hi": "Main extra discount ka vaada nahi kar sakti, rate distributor billing price hi rahega. Aapki request sales team ko note kar deti hoon.",
        "en": "I can't promise any extra discount; prices stay at the distributor billing rate. I'll note your request for the sales team.",
    },
    "price": {
        "hi": "{item}: billing rate {price} rupaye, MRP {mrp} rupaye.",
        "en": "{item}: billing price {price} rupees, MRP {mrp} rupees.",
    },
    "switch_en": {"en": "Sure, let's continue in English."},
    "switch_hi": {"hi": "Ji zaroor, Hindi mein baat karte hain."},
    "closed": {
        "hi": "Yeh call khatam ho chuki hai. Dhanyavaad!",
        "en": "This call has ended. Thank you!",
    },
}

NATIVE_HELLO = {
    "Hindi": "Namaste", "Tamil": "Vanakkam", "Telugu": "Namaskaram", "Kannada": "Namaskara",
    "Malayalam": "Namaskaram", "Bengali": "Nomoskar", "Gujarati": "Kem cho", "Marathi": "Namaskar",
    "Odia": "Namaskar", "Assamese": "Nomoskar",
}

# Browser speech codes, used by the web page for recognition and voice output.
SPEECH_CODES = {
    "Hindi": "hi-IN", "Tamil": "ta-IN", "Telugu": "te-IN", "Kannada": "kn-IN", "Malayalam": "ml-IN",
    "Bengali": "bn-IN", "Gujarati": "gu-IN", "Marathi": "mr-IN", "Odia": "or-IN", "Assamese": "as-IN",
    "English": "en-IN",
}


from .regional import R_REG  # noqa: E402

for _k, _v in R_REG.items():
    R.setdefault(_k, {}).update(_v)


def say(key: str, lang: str, **kw) -> str:
    d = R[key]
    tpl = d.get(lang) or d.get("en") or next(iter(d.values()))
    return tpl.format(**kw)
