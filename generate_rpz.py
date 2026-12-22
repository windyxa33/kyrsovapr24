import os
import docx
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_shading(cell, color_hex):
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders_xml = f'''
    <w:tblBorders {nsdecls("w")}>
        <w:top w:val="single" w:sz="4" w:space="0" w:color="A0AEC0"/>
        <w:left w:val="none"/>
        <w:bottom w:val="single" w:sz="6" w:space="0" w:color="4A5568"/>
        <w:right w:val="none"/>
        <w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
        <w:insideV w:val="none"/>
    </w:tblBorders>
    '''
    tblPr.append(parse_xml(borders_xml))


def add_page_number_to_section(section):
    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run()
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(100, 116, 139)
    fldSimple = OxmlElement('w:fldSimple')
    fldSimple.set(qn('w:instr'), 'PAGE')
    run._r.append(fldSimple)


def build_rpz():
    print("[РПЗ] Формування пояснювальної записки...")
    doc = docx.Document()

    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.left_margin = Mm(25)
    section.right_margin = Mm(10)
    add_page_number_to_section(section)

    style_normal = doc.styles['Normal']
    font = style_normal.font
    font.name = 'Times New Roman'
    font.size = Pt(14)
    font.color.rgb = RGBColor(15, 23, 42)

    def p(text="", bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6, space_before=0, indent=1.25):
        para = doc.add_paragraph()
        para.alignment = align
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.space_after = Pt(space_after)
        para.paragraph_format.space_before = Pt(space_before)
        para.paragraph_format.first_line_indent = Mm(indent * 10) if indent > 0 else Mm(0)
        if text:
            run = para.add_run(text)
            run.bold = bold
            run.italic = italic
            run.font.name = 'Times New Roman'
            run.font.size = Pt(14)
        return para

    def h1(title):
        doc.add_page_break()
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.space_before = Pt(18)
        para.paragraph_format.space_after = Pt(14)
        para.paragraph_format.first_line_indent = Mm(0)
        run = para.add_run(title.upper())
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return para

    def h2(title):
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.space_before = Pt(14)
        para.paragraph_format.space_after = Pt(6)
        para.paragraph_format.first_line_indent = Mm(12.5)
        run = para.add_run(title)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        return para

    def bullet(text, bold_prefix=""):
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        para.paragraph_format.line_spacing = 1.5
        para.paragraph_format.space_after = Pt(4)
        para.paragraph_format.left_indent = Mm(15)
        para.paragraph_format.first_line_indent = Mm(-5)
        r_dash = para.add_run("– ")
        r_dash.font.name = 'Times New Roman'
        r_dash.font.size = Pt(14)
        if bold_prefix:
            rb = para.add_run(bold_prefix)
            rb.bold = True
            rb.font.name = 'Times New Roman'
            rb.font.size = Pt(14)
        r = para.add_run(text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(14)
        return para

    def code_box(code_text, caption=""):
        if caption:
            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            cp.paragraph_format.first_line_indent = Mm(12.5)
            cp.paragraph_format.space_before = Pt(8)
            cp.paragraph_format.space_after = Pt(4)
            rc = cp.add_run(caption)
            rc.italic = True
            rc.font.name = 'Times New Roman'
            rc.font.size = Pt(12)

        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_shading(cell, "F8FAFC")
        set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
        cell_para = cell.paragraphs[0]
        cell_para.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cell_para.paragraph_format.line_spacing = 1.0
        cell_para.paragraph_format.space_after = Pt(0)
        cell_para.paragraph_format.first_line_indent = Mm(0)
        run = cell_para.add_run(code_text.strip())
        run.font.name = 'Consolas'
        run.font.size = Pt(10)
        run.italic = True
        run.font.color.rgb = RGBColor(30, 41, 59)
        doc.add_paragraph().paragraph_format.space_after = Pt(4)

    def add_styled_table(headers, rows, title=""):
        if title:
            tp = doc.add_paragraph()
            tp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            tp.paragraph_format.first_line_indent = Mm(0)
            tp.paragraph_format.space_before = Pt(10)
            tp.paragraph_format.space_after = Pt(4)
            rt = tp.add_run(title)
            rt.font.name = 'Times New Roman'
            rt.font.size = Pt(14)

        tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(tbl)

        hdr_cells = tbl.rows[0].cells
        for i, h_text in enumerate(headers):
            set_cell_shading(hdr_cells[i], "EFF6FF")
            set_cell_margins(hdr_cells[i], top=100, bottom=100, left=120, right=120)
            hp = hdr_cells[i].paragraphs[0]
            hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
            hp.paragraph_format.line_spacing = 1.15
            hp.paragraph_format.space_after = Pt(0)
            hr = hp.add_run(h_text)
            hr.bold = True
            hr.font.name = 'Times New Roman'
            hr.font.size = Pt(12)

        for r_idx, row_data in enumerate(rows):
            row_cells = tbl.rows[r_idx + 1].cells
            for c_idx, val in enumerate(row_data):
                set_cell_margins(row_cells[c_idx], top=80, bottom=80, left=120, right=120)
                if r_idx % 2 == 1:
                    set_cell_shading(row_cells[c_idx], "F8FAFC")
                cp = row_cells[c_idx].paragraphs[0]
                cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
                cp.paragraph_format.line_spacing = 1.15
                cp.paragraph_format.space_after = Pt(0)
                cr = cp.add_run(str(val))
                cr.font.name = 'Times New Roman'
                cr.font.size = Pt(12)

        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # =========================================================================
    # ДОДАТОК 1. ТИТУЛЬНИЙ АРКУШ
    # =========================================================================
    p("МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=2)
    p("ДНІПРОВСЬКИЙ ПОЛІТЕХНІЧНИЙ ФАХОВИЙ КОЛЕДЖ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=24)
    p("Циклова комісія «Електротехнічних та комп’ютерних дисциплін»", align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=36)

    p("РОЗРАХУНКОВО-ПОЯСНЮВАЛЬНА ЗАПИСКА", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=6)
    p("до курсового проєкту з навчальної дисципліни", align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=2)
    p("ОК20 «WEB-ТЕХНОЛОГІЇ ТА WEB-ДИЗАЙН»", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=18)

    p("Тема проєкту:", align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=4)
    p("«Розробка web-сайту для онлайн-оренди автомобілів»", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=36)

    p("Виконав: здобувач освіти групи КН-23-1/9", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=2)
    p("спеціальності 122 «Комп’ютерні науки»", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=2)
    p("________________ Артем ЛІНЕНКО", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=18)

    p("Керівник проєкту: викладач", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=2)
    p("________________ Дмитро КЛЕВЖИЦЬ", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=24)

    p("Національна шкала: ________________", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=2)
    p("Кількість балів: _______   Оцінка ECTS: _____", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=36)

    p("м. Дніпро – 2026", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=0)

    # =========================================================================
    # ДОДАТОК 2. ЗАВДАННЯ НА КУРСОВИЙ ПРОЄКТ
    # =========================================================================
    doc.add_page_break()
    p("ДНІПРОВСЬКИЙ ПОЛІТЕХНІЧНИЙ ФАХОВИЙ КОЛЕДЖ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=12)
    p("ЗАТВЕРДЖУЮ", bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=2)
    p("Голова ЦК ____________ Анна ОМЕЛЬЯНЕНКО", align=WD_ALIGN_PARAGRAPH.RIGHT, indent=0, space_after=18)

    p("ЗАВДАННЯ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=2)
    p("на курсовий проєкт з дисципліни «WEB-технології та WEB-дизайн»", align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=18)

    p("1. Тема проєкту: «Розробка web-сайту для онлайн-оренди автомобілів».", indent=0, space_after=6)
    p("2. Здобувач освіти: Ліненко Артем, спеціальність 122 «Комп’ютерні науки».", indent=0, space_after=6)
    p("3. Термін здачі закінченого проєкту: згідно з навчальним графіком V семестру.", indent=0, space_after=6)
    p("4. Вихідні дані до проєкту: платформа на базі Python (Flask), шаблонізатор Jinja2, реляційна БД SQLite із повним циклом операцій CRUD (онлайн-бронювання автомобілів, підтвердження видачі, прийом при поверненні, керування автопарком та клієнтами), сесійна автентифікація персоналу з хешуванням паролів, дизайн-система у Figma (мінімум 6 функціональних блоків 1920×1080 px), адаптивна верстка від 320 px.", indent=0, space_after=6)
    p("5. Перелік графічного матеріалу та додатків: дизайн-макет у Figma (Can view), схема БД SQLite (ER-модель), скріншоти працюючого веб-додатку, лістинг ключових модулів, посилання та QR-коди на GitHub та PythonAnywhere.", indent=0, space_after=24)

    p("Дата видачі завдання: «___» __________ 2026 р.", indent=0, space_after=14)
    p("Керівник проєкту: __________________ Дмитро КЛЕВЖИЦЬ", indent=0, space_after=8)
    p("Завдання прийняв до виконання: __________________ Артем ЛІНЕНКО", indent=0, space_after=0)

    # =========================================================================
    # ДОДАТОК 3. КАЛЕНДАРНИЙ ГРАФІК
    # =========================================================================
    doc.add_page_break()
    p("КАЛЕНДАРНИЙ ГРАФІК ВИКОНАННЯ КУРСОВОГО ПРОЄКТУ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=16)
    add_styled_table(
        ["Етап", "Найменування робіт", "Тижні", "Готовність, %"],
        [
            ["I", "Передпроєктне дослідження, аналіз предметної області онлайн-автопрокату та дизайн-макет у Figma (6 блоків)", "1–3", "20%"],
            ["II", "Семантична верстка HTML5, адаптивний CSS3 (320px–1920px), клієнтський JavaScript (калькулятор, модальні вікна)", "4–6", "35%"],
            ["III", "Налаштування venv, модульна структура Flask, шаблони Jinja2, обробка GET/POST форм", "7–8", "50%"],
            ["IV", "Проєктування БД SQLite (users, car_classes, cars, clients, bookings), читання та онлайн-бронювання (Create/Read)", "9–11", "70%"],
            ["V", "Повний цикл CRUD у панелі менеджера (видача, повернення, скасування, редагування та списання авто), сесії та хешування паролів", "12–14", "85%"],
            ["VI", "Автоматизоване тестування, деплой на PythonAnywhere, публікація на GitHub, оформлення РПЗ", "15–16", "100%"],
            ["VII", "Публічний захист курсового проєкту перед екзаменаційною комісією", "16", "100%"]
        ]
    )

    # =========================================================================
    # ДОДАТОК 4. ЗМІСТ
    # =========================================================================
    doc.add_page_break()
    p("ЗМІСТ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=0, space_after=14)
    toc_items = [
        ("ВСТУП", "5"),
        ("РОЗДІЛ 1. ДОСЛІДЖЕННЯ ПРЕДМЕТНОЇ ОБЛАСТІ ТА UI/UX ПРОЄКТУВАННЯ У FIGMA", "7"),
        ("1.1. Аналіз предметної області, цільової аудиторії та сайтів-аналогів", "7"),
        ("1.2. Інформаційна архітектура та структура 6 блоків (1920×1080 px)", "10"),
        ("1.3. Створення компонентної бази (UI-kit) та станів елементів", "13"),
        ("1.4. Проєктування палітри кольорів, контрастності та доступності WCAG", "15"),
        ("1.5. Модульна шкала типографіки та інтерактивний прототип", "16"),
        ("РОЗДІЛ 2. СЕРВЕРНА АРХІТЕКТУРА ДОДАТКУ НА PYTHON (FLASK) ТА ШАБЛОНІЗАЦІЯ", "18"),
        ("2.1. Організація середовища розробника та структура проєкту", "18"),
        ("2.2. Маршрутизація та обробка запитів клієнта (GET та POST)", "20"),
        ("2.3. Модульна шаблонізація веб-сторінок засобами Jinja2", "22"),
        ("2.4. Збереження стану користувача та керування сесіями", "24"),
        ("РОЗДІЛ 3. ПРОЄКТУВАННЯ БАЗИ ДАНИХ SQLITE ТА РЕАЛІЗАЦІЯ CRUD ОПЕРАЦІЙ", "26"),
        ("3.1. Реляційна модель даних SQLite та структура таблиць", "26"),
        ("3.2. Підключення БД до Flask та операції читання й фільтрації (Read)", "29"),
        ("3.3. Реалізація операцій онлайн-бронювання та додавання авто (Create)", "31"),
        ("3.4. Реалізація операцій оновлення та модального видалення (Update, Delete)", "33"),
        ("3.5. Безпека веб-додатку: захист від SQL-ін’єкцій та хешування паролів", "35"),
        ("РОЗДІЛ 4. ТЕСТУВАННЯ, ДЕПЛОЙ НА PYTHONANYWHERE ТА РОБОТА З GITHUB", "37"),
        ("4.1. Тестування функціональності, валідація та обробка помилок (404, 500)", "37"),
        ("4.2. Налаштування системи контролю версій GitHub", "39"),
        ("4.3. Розгортання веб-додатку на хмарному хостингу PythonAnywhere", "40"),
        ("ВИСНОВКИ", "42"),
        ("СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ", "43"),
        ("ДОДАТКИ", "44")
    ]
    for title_item, pg in toc_items:
        row_p = doc.add_paragraph()
        row_p.paragraph_format.line_spacing = 1.5
        row_p.paragraph_format.space_after = Pt(2)
        row_p.paragraph_format.first_line_indent = Mm(0)
        is_main = not title_item[0].isdigit()
        r1 = row_p.add_run(f"{title_item}  {'.' * max(5, 58 - len(title_item))}  {pg}")
        r1.bold = is_main
        r1.font.name = 'Times New Roman'
        r1.font.size = Pt(13)

    # =========================================================================
    # ВСТУП
    # =========================================================================
    h1("ВСТУП")
    p("Сучасний ринок транспортних послуг демонструє стійкий попит на швидку та прозору онлайн-оренду автомобілів. Незалежно від мети поїздки — ділового відрядження, сімейної подорожі чи тимчасової заміни власного транспорту — користувачі очікують можливості переглянути актуальний автопарк, дізнатися точну вартість оренди з урахуванням застави та забронювати автомобіль онлайн без телефонних черг і паперової тяганини.")
    p("Водночас для компаній-орендодавців критично важливо мати централізовану інформаційну систему обліку, яка синхронізує онлайн-заявки з сайту та фактичний статус кожного автомобіля (вільний, в оренді, на технічному обслуговуванні чи списаний), виключає подвійне бронювання одного й того ж транспортного засобу та зберігає історію клієнтів і договорів.")
    p("Метою курсового проєкту є проєктування, розробка та розгортання повнофункціонального веб-додатку «AutoRent.ua» для онлайн-оренди автомобілів з використанням мікрофреймворку Python (Flask), шаблонізатора Jinja2, реляційної бази даних SQLite, семантичної верстки HTML5/CSS3 та клієнтського JavaScript (ES6+).")
    p("Для досягнення поставленої мети необхідно виконати такі завдання:")
    bullet("провести аналіз предметної області онлайн-автопрокату та аналогічних сервісів;")
    bullet("спроєктувати дизайн-систему, UI-kit та 6-блоковий десктопний макет (1920×1080 px) у Figma;")
    bullet("реалізувати адаптивну верстку HTML5/CSS3 (від 320 px) та інтерактивний калькулятор і модальні вікна на Vanilla JS;")
    bullet("спроєктувати реляційну базу даних SQLite (users, car_classes, cars, clients, bookings) із зовнішніми ключами;")
    bullet("реалізувати повний цикл CRUD-операцій: публічне онлайн-бронювання авто клієнтом, підтвердження та видачу авто менеджером, прийом повернення, скасування заявок та керування автопарком;")
    bullet("забезпечити захист від SQL-ін’єкцій та безпечне хешування паролів;")
    bullet("розгорнути проєкт на хмарному хостингу PythonAnywhere та опублікувати код у репозиторії GitHub.")
    p("Об’єктом дослідження є процес автоматизації онлайн-бронювання та обліку прокату автомобілів. Предметом дослідження виступають клієнт-серверна архітектура на Flask, реляційне збереження даних у SQLite та сучасні підходи до побудови адаптивних вебінтерфейсів.")
    p("Практичне значення роботи полягає у створенні готового веб-сервісу «AutoRent.ua», який може бути використаний регіональним автопрокатом для прийому онлайн-замовлень від клієнтів і ведення обліку автопарку персоналом.")

    # =========================================================================
    # РОЗДІЛ 1
    # =========================================================================
    h1("РОЗДІЛ 1. ДОСЛІДЖЕННЯ ПРЕДМЕТНОЇ ОБЛАСТІ ТА UI/UX ПРОЄКТУВАННЯ У FIGMA")

    h2("1.1. Аналіз предметної області, цільової аудиторії та сайтів-аналогів")
    p("Онлайн-оренда автомобілів охоплює дві взаємопов’язані групи бізнес-процесів: публічний клієнтський сервіс (пошук авто за класом, КПП, типом пального, розрахунок вартості та оформлення заявки) і внутрішній бек-офіс менеджера (перевірка водійських документів, підтвердження бронювань, фіксація видачі й повернення авто, контроль автопарку).")
    p("Цільова аудиторія системи поділяється на дві основні ролі (User Personas):")
    bullet("ділові мандрівники та жителі міста (вік 23–50 років), яким потрібен швидкий вибір авто за характеристиками, прозора ціна без прихованих платежів і можливість забронювати автомобіль зі смартфона за 2 хвилини.", bold_prefix="Клієнт (Водій): ")
    bullet("співробітник сервісу автопрокату, якому необхідний єдиний журнал онлайн-заявок, фільтрація за статусами (очікує, в оренді, повернуто, скасовано), швидка видача авто та контроль доступності машин.", bold_prefix="Менеджер / Адміністратор автопарку: ")

    add_styled_table(
        ["Критерій порівняння", "BLS Car Rental", "Sixt Ukraine", "AutoRent.ua (проєкт)"],
        [
            ["Фільтрація за класом, КПП, пальним", "Так", "Так", "Так (динамічна, Flask + SQLite)"],
            ["Миттєвий онлайн-калькулятор вартості", "Частково (на кроці 2)", "Так", "Так (JS у реальному часі + застава)"],
            ["Онлайн-бронювання без реєстрації", "Так", "Так", "Так (автоматичне збереження клієнта)"],
            ["Панель менеджера з повним CRUD", "Закрита ERP", "Закрита ERP", "Вбудована сесійна панель"],
            ["Адаптивність від 320 px", "Так", "Так", "Повна (CSS Grid / Flexbox)"]
        ],
        title="Таблиця 1.1 – Порівняльний аналіз веб-сервісів онлайн-оренди автомобілів"
    )

    p("На основі аналізу аналогів сформульовано функціональні вимоги до веб-сервісу AutoRent.ua: наявність динамічного каталогу авто, форми публічного онлайн-бронювання з автоматичним розрахунком днів і вартості, а також захищеної панелі адміністратора для управління заявками, автопарком та клієнтською базою.")

    h2("1.2. Інформаційна архітектура та структура 6 блоків (1920×1080 px)")
    p("Дизайн-макет головної сторінки спроєктовано у Figma у вигляді 6 логічно завершених повноширинних секцій на базі 12-колонкової модульної сітки з шириною контейнера 1320 px для десктопного фрейму 1920×1080 px:")
    bullet("містить бейдж сервісу, ключовий заголовок «Онлайн-оренда автомобілів без зайвих турбот», підзаголовок, кнопки швидкої дії («Обрати автомобіль», «Забронювати онлайн») та візуальну картку авто з індикатором КАСКО.", bold_prefix="Блок 1 (Hero Section): ")
    bullet("три інформаційні картки з акцентом на прозорому онлайн-тарифі, офіційному договорі та подачі авто в будь-яку точку міста.", bold_prefix="Блок 2 (Переваги сервісу): ")
    bullet("динамічна вітрина 6 автомобілів із бази даних SQLite (клас, статус, КПП, тип пального, кількість місць, тариф за добу та кнопки перегляду/бронювання).", bold_prefix="Блок 3 (Вітрина автопарку): ")
    bullet("покрокова візуалізація 4 етапів оренди: вибір авто, онлайн-заявка, підтвердження й видача, повернення авто та застави.", bold_prefix="Блок 4 (Алгоритм «Як орендувати авто»): ")
    bullet("фактологічні метрики системи, що розраховуються динамічно з БД (загальна кількість авто, вільні авто зараз, оформлені бронювання, підтримка 24/7).", bold_prefix="Блок 5 (Статистика сервісу): ")
    bullet("фінальний блок із кнопкою миттєвого переходу до форми бронювання та контактним номером менеджера.", bold_prefix="Блок 6 (Call-to-Action): ")

    h2("1.3. Створення компонентної бази (UI-kit) та станів елементів")
    p("Для забезпечення візуальної цілісності розроблено модульний UI-kit, який охоплює типові компоненти інтерфейсу: навігаційну панель із ефектом Glassmorphism, картку автомобіля, статусні бейджі («Вільний», «В оренді», «Очікує», «Повернуто», «Скасовано»), кнопки дій (Primary, Accent, Secondary, Danger) зі станами hover/focus/disabled, поля введення форм, таблиці CRUD та модальні вікна підтвердження.")

    h2("1.4. Проєктування палітри кольорів, контрастності та доступності WCAG")
    p("Колірна система побудована на поєднанні довірчого синього та акцентного смарагдового кольорів на світлому фоні (#F8FAFC), що забезпечує високу читабельність і відповідність стандарту доступності WCAG AA (коефіцієнт контрастності тексту #0F172A на білому фоні перевищує 16:1).")
    add_styled_table(
        ["Роль кольору", "HEX-код", "Призначення в інтерфейсі"],
        [
            ["Primary", "#2563EB", "Основні кнопки, активні посилання, акценти тарифів"],
            ["Accent", "#10B981", "Кнопки бронювання, підтвердження видачі, статус «Вільний»"],
            ["Secondary", "#0F172A", "Заголовки, основний текст, фон блоку статистики та футера"],
            ["Background", "#F8FAFC", "Загальний фон сторінок для зменшення навантаження на зір"],
            ["Danger", "#EF4444", "Кнопки скасування заявок, видалення/списання авто, прострочення"]
        ],
        title="Таблиця 1.2 – Палітра кольорів дизайн-системи AutoRent.ua"
    )

    h2("1.5. Модульна шкала типографіки та інтерактивний прототип")
    p("Для інтерфейсу використано системний стек шрифтів без засічок (Segoe UI / Roboto / Inter) з базовим розміром 16 px (1rem) і міжрядковим інтервалом 1.6. Заголовки H1 мають розмір 2.75rem (44 px), H2 — 2.15rem (34 px), H3 — 1.45rem (23 px). Інтерактивний прототип у Figma зв’язує головну сторінку, каталог, картку автомобіля, форму онлайн-бронювання та панель менеджера.")

    # =========================================================================
    # РОЗДІЛ 2
    # =========================================================================
    h1("РОЗДІЛ 2. СЕРВЕРНА АРХІТЕКТУРА ДОДАТКУ НА PYTHON (FLASK) ТА ШАБЛОНІЗАЦІЯ")

    h2("2.1. Організація середовища розробника та структура проєкту")
    p("Серверна частина додатку реалізована мовою Python з використанням мікрофреймворку Flask. Для ізоляції залежностей застосовано віртуальне оточення venv і файл requirements.txt (Flask, Werkzeug). Архітектура проєкту має модульну структуру: app.py відповідає за маршрутизацію та бізнес-логіку, database.py — за підключення до SQLite, schema.sql — за структуру таблиць, seed_data.py — за початкове наповнення автопарку, каталог templates/ — за HTML-шаблони Jinja2, а static/ — за стилі CSS та скрипти JS.")

    h2("2.2. Маршрутизація та обробка запитів клієнта (GET та POST)")
    p("Усі URL-адреси обробляються декораторами @app.route(). Публічні маршрути (/, /catalog, /car/<id>, /book) доступні кожному відвідувачеві. Маршрути панелі управління (/bookings, /fleet, /clients) захищені декоратором @login_required. Обробка веб-форм відбувається через об’єкт request.form з обов’язковою серверною валідацією дат, наявності авто та коректності числових параметрів.")

    h2("2.3. Модульна шаблонізація веб-сторінок засобами Jinja2")
    p("Усі сторінки наслідують базовий шаблон base.html, який містить єдину адаптивну шапку, контейнер flash-повідомлень, футер та три універсальні модальні вікна (прийом авто, скасування заявки, видалення/списання авто). Контекстний процесор inject_global_vars() передає в усі шаблони перелік класів авто, дані поточного авторизованого співробітника та лічильник активних/очікуваних заявок.")

    h2("2.4. Збереження стану користувача та керування сесіями")
    p("Автентифікація персоналу побудована на механізмі підписаних серверних сесій Flask (об’єкт session із секретним ключем app.secret_key). Після перевірки логіна та пароля у сесії зберігаються ідентифікатор користувача user_id, ім’я та роль, а при виході (/logout) виконується повне очищення сесії session.clear().")

    # =========================================================================
    # РОЗДІЛ 3
    # =========================================================================
    h1("РОЗДІЛ 3. ПРОЄКТУВАННЯ БАЗИ ДАНИХ SQLITE ТА РЕАЛІЗАЦІЯ CRUD ОПЕРАЦІЙ")

    h2("3.1. Реляційна модель даних SQLite та структура таблиць")
    p("Реляційна база даних car_rental.db містить 5 взаємопов’язаних таблиць із підтримкою зовнішніх ключів (PRAGMA foreign_keys = ON):")
    add_styled_table(
        ["Таблиця", "Призначення", "Ключові поля та зв’язки"],
        [
            ["users", "Облікові записи персоналу", "id (PK), username (UNIQUE), password_hash, full_name, role"],
            ["car_classes", "Класи автомобілів", "id (PK), name (Економ, Комфорт, Бізнес, SUV, Електро), slug"],
            ["cars", "Автопарк сервісу", "id (PK), class_id (FK -> car_classes), brand, model, year, license_plate, daily_rate, status"],
            ["clients", "База клієнтів (водіїв)", "id (PK), full_name, phone, email, driver_license (UNIQUE)"],
            ["bookings", "Онлайн-заявки та договори", "id (PK), booking_number, car_id (FK -> cars), client_id (FK -> clients), user_id (FK -> users), start_date, expected_return_date, total_price, status"]
        ],
        title="Таблиця 3.1 – Структура таблиць бази даних SQLite"
    )

    h2("3.2. Підключення БД до Flask та операції читання й фільтрації (Read)")
    p("Підключення до SQLite кешується в межах одного HTTP-запиту через об’єкт g у функції get_db() та автоматично закривається після завершення запиту через teardown_appcontext. На сторінці каталогу (/catalog) реалізована динамічна фільтрація за класом авто, типом КПП, видом пального, пошуковим запитом і сортуванням.")

    h2("3.3. Реалізація операцій онлайн-бронювання та додавання авто (Create)")
    p("Операція Create реалізована у двох ключових сценаріях: публічне онлайн-бронювання клієнтом (/book) та додавання нового автомобіля в парк (/fleet/add). При поданні онлайн-заявки сервер перевіряє доступність обраного автомобіля, обчислює кількість діб і загальну вартість, автоматично знаходить або створює запис клієнта за номером водійського посвідчення та зберігає бронювання зі статусом pending.")

    h2("3.4. Реалізація операцій оновлення та модального видалення (Update, Delete)")
    p("Операція Update охоплює підтвердження онлайн-заявки менеджером (pending -> active, зміна статусу авто на rented), фіксацію повернення авто через модальне вікно (active -> returned, повернення авто у статус available) та редагування карток авто і клієнтів. Операція Delete реалізована через модальне вікно підтвердження на чистому JavaScript: скасування бронювання переводить заявку в статус cancelled, а видалення авто з історією договорів переводить його у статус written_off для збереження цілісності обліку.")

    h2("3.5. Безпека веб-додатку: захист від SQL-ін’єкцій та хешування паролів")
    p("Усі SQL-запити до SQLite виконуються виключно з використанням параметризованих плейсхолдерів (?), що повністю унеможливлює SQL-ін’єкції. Паролі співробітників ніколи не зберігаються у відкритому вигляді — під час реєстрації та ініціалізації використовується функція generate_password_hash() з бібліотеки werkzeug.security, а під час входу — check_password_hash().")

    # =========================================================================
    # РОЗДІЛ 4
    # =========================================================================
    h1("РОЗДІЛ 4. ТЕСТУВАННЯ, ДЕПЛОЙ НА PYTHONANYWHERE ТА РОБОТА З GITHUB")

    h2("4.1. Тестування функціональності, валідація та обробка помилок (404, 500)")
    p("Для перевірки працездатності розроблено набір модульних тестів test_app.py (8 автоматизованих тест-кейсів на базі unittest), що охоплюють головну сторінку, фільтрацію автопарку, картку авто, публічне онлайн-бронювання, автентифікацію, підтвердження й повернення авто, додавання та видалення автомобіля, а також кастомні сторінки помилок 404 і 500.")

    h2("4.2. Налаштування системи контролю версій GitHub")
    p("Вихідний код проєкту розміщено під контролем версій Git із налаштованим файлом .gitignore (виключено віртуальне оточення venv/, кеш __pycache__/ та тимчасові файли). Історія комітів відображає поетапну розробку архітектури, шаблонів і тестів.")

    h2("4.3. Розгортання веб-додатку на хмарному хостингу PythonAnywhere")
    p("Для публікації веб-сервісу використано хмарну платформу PythonAnywhere: клоновано репозиторій, створено віртуальне оточення, ініціалізовано базу даних SQLite через python seed_data.py, налаштовано файл конфігурації wsgi.py та статичний маршрут /static/ для коректної віддачі стилів і скриптів.")

    # =========================================================================
    # ВИСНОВКИ
    # =========================================================================
    h1("ВИСНОВКИ")
    p("У межах виконання курсового проєкту з дисципліни ОК20 «WEB-технології та WEB-дизайн» на тему «Розробка web-сайту для онлайн-оренди автомобілів» було спроєктовано та реалізовано повнофункціональний full-stack веб-сервіс «AutoRent.ua».")
    p("У результаті виконання роботи досягнуто таких результатів:")
    bullet("спроєктовано дизайн-систему та 6-блокову структуру інтерфейсу у Figma з урахуванням вимог доступності WCAG та адаптивності від 320 px;")
    bullet("розроблено серверну частину на Python (Flask) із шаблонізацією Jinja2, сесійною автентифікацією та захистом маршрутів;")
    bullet("створено реляційну базу даних SQLite з 5 пов’язаних таблиць та реалізовано повний цикл CRUD-операцій, включно з публічним онлайн-бронюванням автомобілів і модальним керуванням;")
    bullet("проведено автоматизоване тестування усіх модулів (8/8 тестів успішні) та підготовлено проєкт до публікації на GitHub і PythonAnywhere.")

    # =========================================================================
    # СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ
    # =========================================================================
    h1("СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ")
    sources = [
        "1. Суліма С. В. Технології розробки web-орієнтованих систем : навч. посіб. / С. В. Суліма ; Нац. техн. ун-т України «Київ. політехн. ін-т ім. Ігоря Сікорського». – Київ : КПІ ім. Ігоря Сікорського, 2025. – 154 с.",
        "2. Грінберг М. Розробка веб-додатків з Flask / М. Грінберг. – 2-е вид. – Київ : Фабула, 2022. – 320 с.",
        "3. Основи web-розробки (HTML, CSS, JavaScript) : навч.-метод. посіб. / О. А. Шлянчак [та ін.]. – Кропивницький : ЦДПУ ім. В. Винниченка, 2021. – 142 с.",
        "4. SQLite Database Programming and Web Applications : tutorial / DevPress. – New York : DevPress, 2024. – 160 p.",
        "5. Flask Documentation (3.0.x) [Електронний ресурс]. – Режим доступу: https://flask.palletsprojects.com/ (дата звернення: 10.12.2026).",
        "6. MDN Web Docs: HTML5, CSS3, JavaScript [Електронний ресурс]. – Режим доступу: https://developer.mozilla.org/ (дата звернення: 10.12.2026)."
    ]
    for s in sources:
        p(s, indent=0, space_after=6)

    # =========================================================================
    # ДОДАТКИ
    # =========================================================================
    h1("ДОДАТКИ")
    h2("Додаток А. Загальний вигляд та 6 блоків інтерфейсу (Figma / Браузер)")
    p("Публічне посилання на дизайн-макет Figma: [вставити посилання Can view] (доступне для перевірки комісією).")
    p("Головна сторінка веб-сервісу AutoRent.ua реалізує 6 повноширинних функціональних блоків (Hero, Переваги сервісу, Вітрина автопарку, Алгоритм оренди, Статистика, CTA) та повністю адаптується під екрани від 320 px до 1920 px.")

    h2("Додаток Б. Схема бази даних SQLite (schema.sql)")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql'), 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    code_box(schema_sql, caption="Лістинг Б.1 – SQL-скрипт ініціалізації таблиць бази даних car_rental.db")

    h2("Додаток В. Ключові фрагменти серверного коду (app.py)")
    code_box("""@app.route('/book', methods=['GET', 'POST'])
def book_car():
    # Online car booking with server-side validation and dynamic price calculation
    if request.method == 'POST':
        car_id = request.form.get('car_id', type=int)
        d1 = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        d2 = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        days_count = max(1, (d2 - d1).days)
        total_price = round(days_count * car['daily_rate'], 2)
        db.execute(\"\"\"
            INSERT INTO bookings
            (booking_number, car_id, client_id, start_date, expected_return_date,
             days_count, daily_rate, total_price, deposit_paid, pickup_location, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        \"\"\", (...))
        db.commit()""", caption="Лістинг В.1 – Обробка онлайн-бронювання автомобіля у Flask")

    h2("Додаток Г. Цифрові посилання на проєкт")
    p("1. Публічний репозиторій GitHub: https://github.com/ВАШ_ЛОГІН/autorent-coursework")
    p("2. Розгорнутий веб-додаток на PythonAnywhere: https://ВАШ_ЛОГІН.pythonanywhere.com")
    p("3. Інтерактивний макет Figma: https://www.figma.com/file/...")

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'РПЗ_Курсовий_проєкт_Автопрокат.docx')
    doc.save(out_path)
    print(f"[OK] РПЗ збережено: {out_path}")


if __name__ == '__main__':
    build_rpz()
