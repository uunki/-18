# Chronicles of Teyvat — turn-based RPG

Навчальний desktop-проєкт на Python. Каталог персонажів завантажується з fan-made Genshin API, а створені персонажі, JSON-кеш і збереження бою зберігаються локально.

## Можливості
- Завантаження каталогу персонажів через `https://genshin.jmp.blue`.
- Парсинг JSON-відповідей API.
- Завантаження портретів у `data/portraits` та повторне використання локального кешу.
- Створення власних персонажів і збереження їх у JSON.
- Покроковий бій: атака, захист, лікувальне зілля, історія ходів.
- Збереження та відновлення останнього бою.
- Графічний інтерфейс Tkinter.

## Запуск (Windows)
1. Встановіть Python 3.10 або новіший.
2. Відкрийте термінал у папці проєкту.
3. Виконайте:
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   py main.py
   ```
4. У вкладці **Character catalog** натисніть **Refresh API catalog**. Для першого завантаження потрібен інтернет.

Tkinter входить до стандартної бібліотеки Python. Pillow використовується як залежність для майбутнього/розширеного відображення зображень; базова логіка не залежить від нього.

## Перевірка
```bash
python -m unittest discover -s tests -v
```

## Збірка EXE
```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name ChroniclesRPG main.py
```
Готовий файл буде в `dist/ChroniclesRPG.exe`. Папку `data` потрібно тримати поруч із EXE, щоб зберігалися кеш і сейви.

## Структура
- `main.py` — точка входу.
- `rpg/models.py` — модель персонажа та базові характеристики.
- `rpg/api.py` — API, JSON-парсинг і кеш портретів.
- `rpg/game.py` — правила покрокового бою.
- `rpg/storage.py` — локальне збереження/завантаження.
- `rpg/app.py` — графічний інтерфейс.
- `data/` — локальні дані, кеш та портрети.
- `tests/` — автоматичні тести.

## API
Документація: https://github.com/genshindev/api
Базова адреса: https://genshin.jmp.blue
Використані маршрути: `/characters`, `/characters/all?lang=en`, `/characters/{id}?lang=en`, `/characters/{id}/card`.

Це фанатський API зі статичними даними; проєкт не підключається до ігрового акаунта Genshin Impact.
