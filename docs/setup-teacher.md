# Установка и настройка Dozorniy (инструкция для учителя)

Краткий гайд по установке сервера на ПК учителя, агента на ПК учеников, настройке портов/кабинетов и обновлению версий.

---

## 1. Установка на ПК учителя

1. Скачай `DozorniyServer-Setup.exe` со страницы **Releases** (или из артефактов GitHub Actions).
2. Запусти установщик от имени администратора (`Adm`).
3. Программа установится в `C:\Program Files\DozorniyServer\`, появятся ярлыки в меню «Пуск» (`Dozorniy → Dozorniy Server`).
4. Установщик **автоматически** добавляет входящие правила брандмауэра Windows для всех профилей сети (`profile=any`):
   - `Dozorniy Server WS` — **TCP 8888** (основное соединение WebSocket);
   - `Dozorniy Server Discovery` — **UDP 8889** (маяк автопоиска в локальной сети).
5. Открой `Dozorniy Server` и включи тумблер сервера. В логах должно появиться `Server is activated on 0.0.0.0:8888`.

---

## 2. Установка на ПК учеников

> Ставить **1 раз из-под учётной записи администратора (`Adm`)** — не под `Cpp`, `Python`, `Web` или другими ученическими учётками.

1. Скачай `DozorniyAgent-Setup.exe`.
2. Запусти установщик под `Adm`:
   - агент ставится глобально в `C:\Program Files\DozorniyAgent\` (обычные пользователи получают только `Read & Execute` и не могут править `.env` или удалять файлы);
   - создаётся задача в Планировщике заданий **`DozorniyAgent`** с триггером **при входе любого пользователя (`ONLOGON`)** — так агент работает в живой сессии (где `mss` видит экран) на всех учётках (`Cpp`, `Python`, `Web`, `Scratch`, `Olympian`, `PC`).
3. Отредактируй `C:\Program Files\DozorniyAgent\.env` (под `Adm`) — подробности ниже.

---

## 3. Настройка `.env` (кабинет, автопоиск, статический IP, порт)

Файл лежит в `C:\Program Files\DozorniyAgent\.env` (при обновлении через установщик существующий `.env` **не перезаписывается**):

```ini
AGENT_NAME=PC_03
SERVER_HOST=None
SERVER_PORT=8888
ROOM=301
TELEMETRY_INTERVAL=1
SCREEN_INTERVAL=10
RECONNECT_DELAY=3.0
VERSION=1.0.0
```

| Параметр | Что задаёт |
| :--- | :--- |
| `AGENT_NAME` | Имя компьютера, которое увидит учитель в списке (`PC_01`, `PC_03` и т. д.). |
| `SERVER_HOST` | `None` — **автопоиск** сервера по UDP-маяку (порт `8889`). Если нужно жёстко задать IP (например, в сложной сети), впиши адрес учителя: `SERVER_HOST=10.10.1.112`. |
| `SERVER_PORT` | Порт WebSocket. В режиме `SERVER_HOST=None` клиент берёт порт автоматически из ответа сервера; в статическом режиме использует это значение (по умолчанию `8888`). |
| `ROOM` | Код кабинета (`301`, `303`, `default`). Разводит несколько классов в одной подсети `10.10.1.x`. **Должен совпадать** со значением `room` на сервере. |
| `RECONNECT_DELAY` | Пауза между попытками переподключения, в секундах. |

### Как поменять порт WebSocket (`8888` → другой, например `9000`)
1. На сервере: поменяй `port` в `ServerConfig` (`src/main_app/main.py`) и пересобери релиз.
2. На ПК учителя: обнови правило брандмауэра под новый порт (в PowerShell от администратора):
   ```powershell
   netsh advfirewall firewall delete rule name="Dozorniy Server WS"
   netsh advfirewall firewall add rule name="Dozorniy Server WS" dir=in action=allow protocol=TCP localport=9000 profile=any
   ```
3. На ПК учеников: при `SERVER_HOST=None` менять ничего не нужно (порт прилетит из UDP-маяка); при статическом `SERVER_HOST` поменяй `SERVER_PORT=9000` в `.env`.

---

## 4. Сборка нового релиза и обновление агента

### Сборка через GitHub Actions
- **Через тег (публикует GitHub Release):**
  ```bash
  git tag v1.0.1
  git push origin v1.0.1
  ```
  Workflow `.github/workflows/build-windows.yml` соберёт `DozorniyServer-Setup.exe` и `DozorniyAgent-Setup.exe` на `windows-latest` и прикрепит их к релизу `v1.0.1`.
- **Вручную без тега:** вкладка **Actions → Build Windows Installers → Run workflow**, укажи версию (файлы появятся в Artifacts).

### Автообновление при старте ПК (GitHub Releases `latest`)
При установке агента автоматически создаётся вторая задача Планировщика **`DozorniyAgentUpdater`** (от имени `SYSTEM`, триггер `At startup` — до входа учеников):
- запускает `C:\Program Files\DozorniyAgent\check_update.ps1`;
- сверяет локальный `version.txt` (обновляется при каждой установке) с последним опубликованным релизом на GitHub (`releases/latest`), проверяя строгий формат `X.Y.Z` и наличие `DozorniyAgent-Setup.exe`;
- если версия отличается — вызывает `update_agent.ps1` и тихо обновляет агент, **не затирая `.env`**;
- журнал работы пишется в `C:\Program Files\DozorniyAgent\update.log` (если интернета нет, задача тихо записывает ошибку и не мешает загрузке ПК).

### Ручное тихое обновление (или откат) на конкретную версию
```powershell
powershell -ExecutionPolicy Bypass -File "C:\Program Files\DozorniyAgent\update_agent.ps1" -Version 1.0.1
```

> Запускать вручную нужно из-под **`Adm`**: обычная ученическая учётка не имеет прав записи в `C:\Program Files\DozorniyAgent\`.

---

## 5. Быстрая проверка и типовые проблемы

1. **Проверка доступности порта учителя с ПК ученика (PowerShell):**
   ```powershell
   Test-NetConnection 10.10.1.112 -Port 8888
   ```
   Ожидается `TcpTestSucceeded : True`.

2. **Если клиент не находит сервер (профиль сети «Общедоступная»):**
   На ПК учителя в PowerShell (администратор) проверь/добавь правила вручную:
   ```powershell
   netsh advfirewall firewall show rule name="Dozorniy Server WS"
   netsh advfirewall firewall show rule name="Dozorniy Server Discovery"
   ```
   Если правил нет — создай их с `profile=any` на `TCP 8888` и `UDP 8889`.

3. **В логах сервера светится `ip: 198.18.0.1`:**
   Это виртуальный адрес VPN/TUN-интерфейса (на отображение влияет `get_local_ip()`), но сам сервер слушает `0.0.0.0:8888`, а клиент при автопоиске берёт реальный IP из заголовка UDP-ответа (например `10.10.1.112` или `192.168.0.110`), поэтому на подключение это не влияет.

4. **Перезапуск агента после правки `.env`:**
   Перезайди в учётную запись пользователя (или выполни `schtasks /Run /TN "DozorniyAgent"`).
