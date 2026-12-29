#!/usr/bin/env python3
"""Build AIOS's local starter wordlists for authorised password audits and web discovery.
Uses only public words, names, places and keyboard patterns. No breach data.
Usage: python3 make_local_wordlists.py OUTPUT_DIR"""
import sys, os, itertools
OUT = sys.argv[1] if len(sys.argv) > 1 else 'wordlists/aios-local'
os.makedirs(OUT, exist_ok=True)

UZ_M = "Aziz Azizbek Bobur Bekzod Davron Doston Elyor Farrux Jasur Javohir Jamshid Sardor Sherzod Shoxrux Ulug'bek Otabek Oybek Rustam Ravshan Sanjar Sarvar Temur Timur Akmal Anvar Abdulla Islom Ibrohim Muhammad Muhammadali Nodir Nurbek Odil Lochin Xurshid Behruz Asilbek Diyor Javlon Mirzo Zafar Bahodir Baxtiyor Dilshod Erkin Faxriddin G'ayrat Husan Hasan Ilhom Kamol Laziz Mansur Murod Nurali Olim Qodir Rasul Shuhrat Sobir To'lqin Umid Vali Yusuf Zokir Alisher Abbos Abror Akbar Bunyod Jahongir Ogabek Ollaberdi Qurbonnazar Atajon Bekjon Qudrat Ollayor Yoqubjon Sanjarbek Shohjahon Ismoil Komil Sherali".split()
UZ_F = "Aziza Dilnoza Dildora Gulnora Gulnoza Malika Madina Mohira Nigora Nilufar Nodira Shahnoza Shahzoda Sevara Sitora Zarina Kamola Laylo Feruza Munisa Mohinur Charos Durdona Gulchehra Hilola Iroda Lola Lobar Marjona Nargiza Ozoda Robiya Sabina Saida Umida Yulduz Zilola Zuhra Odina Muslima Mubina Ruxshona Barno Dilfuza Gulbahor Oydin Shoira".split()
TK_N = "Arslan Atajan Batyr Begench Berdi Dovlet Gurban Merdan Myrat Nury Orazgeldi Perhat Rahym Serdar Shatlyk Toyly Yagmyr Kerim Maksat Aydogdy Ayna Aynur Bahar Gulshat Jemal Maya Selbi Sona Ayjemal Leyli Mahri Merjen Ogulnabat Gozel Enejan Jennet".split()
SURN = "Karimov Rahimov Yusupov Tursunov Aliyev Sobirov Ergashev Xolmatov Abdullayev Rasulov Mirzayev Saidov Nazarov Ismoilov Qodirov Jumaniyozov Matyoqubov Bobojonov Ruzmetov Otajonov Sapayev Masharipov Yoqubov Qurbonov Annayev Berdiyev Orazov Myradov Atayev Hojayev Gurbanov Nurmuhammedov".split()
PLACES = "Toshkent Tashkent Samarqand Samarkand Buxoro Bukhara Xiva Khiva Urganch Urgench Nukus Andijon Namangan Farg'ona Fergana Qo'qon Kokand Marg'ilon Qarshi Termiz Navoiy Jizzax Guliston Chirchiq Olmaliq Angren Shahrisabz Xonqa Hazorasp Gurlan Shovot Yangiariq Bog'ot Qo'shko'pir Xorazm Khorezm Qoraqalpog'iston Uzbekistan O'zbekiston Ashgabat Ashgabad Mary Turkmenabat Dashoguz Balkanabat Turkmenbashy Tejen Bayramaly Koneurgench Ahal Lebap Balkan Turkmenistan".split()
WORDS_UZ = "parol salom assalom sevgi sevaman onam otam oilam baxt dunyo bahor quyosh yulduz olma vatan mening kompyuter internet ishonch do'stim jonim asalim malikam sher burgut oltin kumush chempion futbol omad hayot muhabbat qalbim farzand bolam opa aka uka singlim".split()
WORDS_TK = "salam soygi soyyarin ejem kakam bagt dunya bahar gun yyldyz watan menin dostum janym altyn gozel arzuw yurek bagtym".split()
WORDS_XO = "salam sevgi onam atam bagt dunyo bahar kun yulduz vatan menim dostim jonim altin xorazm xivam urganchim".split()
SPORT = "Paxtakor Pakhtakor Bunyodkor Nasaf Navbahor Lokomotiv Neftchi Sogdiana Altynasyr Kopetdag Barcelona Barca Realmadrid Messi Ronaldo Juventus Chelsea Arsenal Liverpool".split()
GENERIC = "admin administrator root user test guest password qwerty letmein welcome iloveyou dragon master monkey shadow sunshine princess football".split()

KB = "1234567890qwertyuiop[]asdfghjkl;'zxcvbnm,."
RU = "1234567890йцукенгшщзхъфывапролджэячсмитьбю"
lat2ru = str.maketrans(KB, RU); ru2lat = str.maketrans(RU, KB)
KEYPAT = "qwerty qwertyuiop asdfgh asdfghjkl zxcvbn zxcvbnm 1q2w3e 1q2w3e4r 1q2w3e4r5t 123qwe qwe123 qazwsx 1qaz2wsx zaq12wsx 123456 1234567 12345678 123456789 1234567890 111111 000000 123123 654321 987654321 7777777 112233".split()

def apostrophe_forms(w):
    out = {w}
    for a in ("'", "`", "\u2019", "\u02bb", ""):
        out.add(w.replace("'", a))
    new = w.replace("o'", "ö").replace("O'", "Ö").replace("g'", "ğ").replace("G'", "Ğ")
    new = new.replace("sh", "ş").replace("Sh", "Ş").replace("ch", "ç").replace("Ch", "Ç")
    out.add(new)
    return out

CYR = [("Sh","Ш"),("sh","ш"),("Ch","Ч"),("ch","ч"),("O'","Ў"),("o'","ў"),("G'","Ғ"),("g'","ғ"),("Yo","Ё"),("yo","ё"),("Yu","Ю"),("yu","ю"),("Ya","Я"),("ya","я"),
       ("A","А"),("a","а"),("B","Б"),("b","б"),("D","Д"),("d","д"),("E","Е"),("e","е"),("F","Ф"),("f","ф"),("G","Г"),("g","г"),("H","Ҳ"),("h","ҳ"),("I","И"),("i","и"),
       ("J","Ж"),("j","ж"),("K","К"),("k","к"),("L","Л"),("l","л"),("M","М"),("m","м"),("N","Н"),("n","н"),("O","О"),("o","о"),("P","П"),("p","п"),("Q","Қ"),("q","қ"),
       ("R","Р"),("r","р"),("S","С"),("s","с"),("T","Т"),("t","т"),("U","У"),("u","у"),("V","В"),("v","в"),("X","Х"),("x","х"),("Y","Й"),("y","й"),("Z","З"),("z","з"),("'","ъ")]
def to_cyr(w):
    s = w
    for a, b in CYR: s = s.replace(a, b)
    return s

def cases(w):
    return {w.lower(), w.capitalize(), w.upper()}

base = set()
for w in UZ_M + UZ_F + PLACES + WORDS_UZ + WORDS_XO + SPORT + GENERIC:
    for f in apostrophe_forms(w):
        base |= cases(f)
    c = to_cyr(w)
    base |= cases(c)
    base.add(c.lower().translate(ru2lat))   # Cyrillic word typed on a Latin keyboard
for w in TK_N + WORDS_TK:
    base |= cases(w)
for k in KEYPAT:
    base.add(k); base.add(k.translate(lat2ru))
base = sorted(x for x in base if x and len(x) >= 3)

SUF = [""] + [str(y) for y in range(1970, 2027)] + ["%02d" % y for y in list(range(70, 100)) + list(range(0, 27))] + \
      ["1", "12", "123", "1234", "12345", "!", "@", "#", "1!", "123!", "007", "777", "77", "99", "_1", ".1", "@123"]
roots = sorted(set(w.lower() for w in UZ_M + UZ_F + TK_N + WORDS_UZ + WORDS_TK + WORDS_XO + SPORT) | set(w.capitalize() for w in UZ_M + UZ_F + TK_N))
roots = sorted(set(r.replace("'", "") for r in roots))
mangled = sorted(set(r + s for r in roots for s in SUF if len(r + s) >= 6))

users = set()
for n in UZ_M + UZ_F + TK_N:
    n0 = n.replace("'", "").lower()
    users.add(n0)
    for s in SURN:
        s0 = s.lower(); fem = s0 + "a"
        sn = fem if n in UZ_F or n in ("Ayna","Aynur","Bahar","Gulshat","Jemal","Maya","Selbi","Sona","Ayjemal","Leyli","Mahri","Merjen","Ogulnabat","Gozel","Enejan","Jennet") else s0
        users.update({f"{n0}.{sn}", f"{n0[0]}{sn}", f"{n0}_{sn}", f"{n0}{sn[0]}"})
users = sorted(users)

WEB = """kirish chiqish admin administrator boshqaruv panel foydalanuvchi foydalanuvchilar royxatdan-otish royxat parol parolni-tiklash profil sozlamalar yuklash yuklamalar fayllar hujjatlar hisobot hisobotlar bosh-sahifa yangiliklar aloqa biz-haqimizda xizmatlar mahsulotlar savat buyurtma tolov kabinet shaxsiy-kabinet arxiv zaxira baza api test eski yangi
giris cykys dolandyrys ulanyjy ulanyjylar hasaba-al acar-soz sazlamalar yuklemek faylar resminamalar hasabat bas-sahypa habarlar habarlasmak hyzmatlar harytlar sebet sargyt toleg kabinet arhiw
kiriş çıqış başqaruv faydalanuvçı sazlamala fayllar hisabat yangılıqla xizmatla""".split()
WEB = sorted(set(WEB))

def save(name, items, note):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("\n".join(items) + "\n")
    print(f"{name}: {len(items)} lines ({note})")
save("passwords-base.txt", base, "names, places, common words, keyboard patterns, spelling and script variants")
save("passwords-mangled.txt", mangled, "base roots with years and common endings")
save("usernames.txt", users, "first names and name.surname style patterns")
save("web-paths.txt", WEB, "Uzbek, Turkmen and Khorezmian words for login, admin and upload pages")
