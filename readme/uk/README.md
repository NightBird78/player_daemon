# Advanced WebSocket Player Daemon

**Сучасний дистанційний аудіоплеєр** для Linux (і Windows) з підтримкою YouTube та локальних файлів.

Керуйте музикою зі свого комп’ютера з будь-якого пристрою - телефону, планшета, іншого ПК чи навіть браузера на холодильнику - через зручний веб-інтерфейс.
<p align="center">
  <img alt="desctop-view" src="https://github.com/user-attachments/assets/caca69e4-8497-4801-941d-69bd8131ba0b" height="400" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img alt="mobile-view" src="https://github.com/user-attachments/assets/d00a8241-ce22-4320-b50f-18db18fc098d" height="400" />
</p>


---

## Основна ідея

Хотілося просто «замовити» пісню своєму комп’ютеру з дивана, не встаючи.  

**Adv WS Player** - це легкий, швидкий і надійний daemon, який дозволяє додавати треки в чергу та керувати відтворенням у реальному часі через WebSocket.

---

## Ключові можливості

- **Дві черги з пріоритетами**:
  - **Active Queue** - треки, які треба слухати зараз
  - **Passive Queue** - фонова музика (вмикається автоматично після закінчення Active)
- Підтримка **YouTube** (посилання та плейлисти) через `yt-dlp`
- Підтримка **локальних MP3-файлів** з читанням ID3-тегів
- **WebSocket** - керування в реальному часі
- **MPRIS** (Linux) та **SMTC** (Windows) - інтеграція з системними медіа-клавішами, KDE Connect, GNOME тощо
- Зручний веб-інтерфейс з прогрес-баром і логами
- Автоматичний перехід з Active Queue → Passive Queue

---

## Технологічний стек

- **Backend**: Python 3 + asyncio + websockets
- **Плеєр**: [mpv](https://mpv.io/) (через Unix socket / IPC)
- **YouTube**: [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- **Метадані**: `mutagen`
- **MPRIS (Linux)**: `pydbus` + GLib
- **Frontend**: Чистий HTML + CSS + JavaScript (односторінковий)

---
## Запуск, Встановлення та Налаштування

Для роботи проєкту потрібні певні системні програми та Python-бібліотеки. Нижче наведено повну інструкцію для встановлення, налаштування та запуску залежно від вашої операційної системи.

> **Рекомендація:** Перед встановленням бібліотек **рекомендується** створити та активувати віртуальне середовище (`venv`), щоб уникнути конфліктів та не засмічувати глобальне Python-середовище.

### 1. Створення віртуального середовища (рекомендовано для всіх ОС)

```bash
# Створення venv
python3 -m venv venv

# Активація (Linux)
source venv/bin/activate

# Активація (Windows)
venv\Scripts\activate
```

### 2. Встановлення для Linux (Ubuntu / Debian)

Виконайте всі команди в терміналі.

#### 2.1. Системні залежності
```bash
sudo apt update && sudo apt install -y \
    mpv \
    python3-pip \
    python3-dbus \
    python3-gi \
    gir1.2-glib-2.0
```

#### 2.2. Python-бібліотеки
```bash
pip install websockets pydbus mutagen gbulb yt-dlp aiohttp pygobject==3.48.2 rapidfuzz
```

### 3. Встановлення для Windows

#### 3.1. Завантаження необхідних програм
1. Скачайте **mpv** з [офіційного сайту](https://mpv.io/).
2. Скачайте **FFmpeg** (включає `ffmpeg.exe` та `ffprobe.exe`) з [офіційного сайту](https://ffmpeg.org/).

#### 3.2. Розміщення файлів
Зі скачаних архівів витягніть наступні файли та **скопіюйте їх безпосередньо в кореневу папку проєкту** (поряд з `README.md` та `main.py`):

- `mpv.com`
- `ffmpeg.exe`
- `ffprobe.exe`

#### 3.3. Python-бібліотеки
Відкрийте **Command Prompt**/**cmd** або **PowerShell** у папці проєкту та виконайте:
```bash
pip install websockets mutagen yt-dlp aiohttp winsdk rapidfuzz
```

### 4. Оновлення компонентів

Якщо відео або аудіо перестали працювати (часто через застарілий `yt-dlp`):

```bash
pip install -U yt-dlp
```

### 5. Запуск проєкту

1. **Клонуйте репозиторій** (якщо ще не зробили):
   ```bash
   git clone https://github.com/NightBird78/player_daemon.git
   cd player_daemon
   ```

2. **Активуйте віртуальне середовище** (якщо використовуєте venv).

3. **Запустіть сервер**:
   ```bash
   python main.py
   ```

Сервер буде доступний за адресою: **http://localhost:8765**, також, при запуску сервера вам буде надано айпі типу `192.168.x.x:8765` для підключення з інших девайсів

4. Відкрийте цю адресу в браузері на будь-якому пристрої в тій самій локальній мережі.

### 6. Автозапуск (Linux - systemd)

Створіть файл користувацького сервісу:

```bash
mkdir -p ~/.config/systemd/user/
nano ~/.config/systemd/user/adv-ws-player.service
```

Вставте в файл такий вміст:

```ini
[Unit]
Description=Advanced WebSocket Player
After=network-online.target pipewire.service pulseaudio.service
Wants=network-online.target

[Service]
Type=simple

WorkingDirectory=/шлях/до/проєкту
Environment="PATH=/шлях/до/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/шлях/до/venv/bin/python /шлях/до/вашого/проєкту/main.py

Restart=always

[Install]
WantedBy=default.target
```

Замініть `/шлях/до/проєкту` на реальний шлях.

### Активація автозапуску
```bash
systemctl --user daemon-reload
systemctl --user enable --now adv-ws-player.service
```

---

**Готово!** Після виконання цих кроків проєкт повинен запуститися. Якщо виникнуть проблеми — перевірте, чи всі файли (`mpv.com`, `ffmpeg.exe`) знаходяться в корені проєкту, та чи активоване віртуальне середовище.
---

## Як користуватися

### Додавання треків

- **Play** - вставте посилання YouTube або шлях до `.mp3` файлу
- **Playlist** - вставте посилання на YouTube-плейлист (додасться в Passive Queue)

### Керування

- Кнопки в веб-інтерфейсі: Play/Pause, Next, Stop, Shuffle
- Системні медіа-клавіші та програми (KDE Connect, polybar, media keys тощо)

### Логи

- **Actions Log** - команди, що приходять від інших клієнтів
- **Response Log** - відповіді сервера та зміни стану

Логи допомагають розуміти, що відбувається, особливо при роботі з кількома пристроями/клієнтами.

---

## Архітектура

- `Active Queue` має вищий пріоритет
- Після закінчення всіх треків в Active Queue автоматично починається відтворення з Passive Queue
- Асинхронна архітектура на asyncio
- Чітке розділення логіки черг, плеєра та веб-інтерфейсу

---

## Плани на майбутнє (Roadmap)

- [x] Повноцінний список і редагування черг у веб-інтерфейсі
- [ ] Автодоповнення Passive Queue (за жанром, настроєм, рекомендаціями)
- [ ] Синхронізація між кількома клієнтами
- [ ] Покращена обробка помилок та retry-механізми

---

## Чому саме так зроблено?

Проєкт створений для максимальної **зручності щоденного використання** та **розуміння архітектури**. Багато компонентів реалізовані вручну, щоб мати повний контроль і мінімальні залежності.

---

## Автор

Створено з любов’ю до домашньої автоматизації та якісної музики.

**Зворотний зв’язок, ідеї та pull request** - дуже вітаються!

---
