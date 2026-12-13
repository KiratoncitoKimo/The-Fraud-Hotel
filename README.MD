# The Fraud Hotel

**The Fraud Hotel** to aplikacja do zarządzania hotelem. Projekt składa się z interfejsu React + TypeScript oraz API napisanego w Pythonie z Flask, które przechowuje dane w bazie SQLite.

## Funkcjonalności

- zarządzanie pokojami hotelowymi i ich cenami,
- tworzenie i usuwanie rezerwacji,
- wyszukiwanie rezerwacji według pokoju lub nazwiska gościa,
- rejestracja i logowanie użytkowników,
- tokenowa autoryzacja sesji,
- oddzielne uprawnienia administratora,
- przeglądanie i zarządzanie kontami.

## Technologie

### Frontend

- React 19
- TypeScript
- Vite
- React Router
- CSS

### Backend

- Python
- Flask
- Flask-CORS
- SQLite

## Struktura projektu

```text
The-Fraud-Hotel/
├── api/
│   ├── database.py       # operacje na bazie danych i modele
│   ├── database.db       # baza danych SQLite
│   └── server.py         # REST API Flask
├── frontend/
│   ├── src/
│   │   ├── components/   # komponenty wielokrotnego użytku
│   │   ├── pages/        # widoki aplikacji
│   │   └── App.tsx       # konfiguracja aplikacji i routingu
│   └── package.json
├── index.html            # tymczasowa strona testowa
└── script.js             # obsługa tymczasowej strony testowej
```

## Wymagania

- Python 3.10 lub nowszy,
- Node.js i npm,
- Flask oraz Flask-CORS.

## Instalacja i uruchomienie

### 1. Backend

Z katalogu głównego projektu zainstaluj zależności Pythona:

```bash
python -m pip install flask flask-cors
```

Uruchom serwer API:

```bash
python api/server.py
```

API będzie domyślnie dostępne pod adresem:

```text
http://localhost:5001
```

### 2. Frontend

W drugim terminalu przejdź do katalogu frontendu:

```bash
cd frontend
npm install
npm run dev
```

Aplikacja frontendu będzie zwykle dostępna pod adresem:

```text
http://localhost:5173
```

Na potrzeby szybkiego testu można także otworzyć plik `index.html` w przeglądarce, a API uruchomić na porcie `5001`.

## Główne endpointy API

### Pokoje i rezerwacje

| Metoda | Endpoint | Opis |
| --- | --- | --- |
| `GET` | `/api/test?name=Imię` | Test działania API |
| `GET` | `/api/rooms` | Lista pokoi |
| `POST` | `/api/room-create` | Dodanie pokoju — wymagane uprawnienia administratora |
| `POST` | `/api/room-destroy` | Usunięcie pokoju — wymagane uprawnienia administratora |
| `POST` | `/api/reservation-create` | Utworzenie rezerwacji |
| `POST` | `/api/reservation-destroy` | Usunięcie rezerwacji po ID lub numerze pokoju |
| `GET` | `/api/reservations` | Lista rezerwacji; opcjonalne filtry `room` i `name` |

### Konta i autoryzacja

| Metoda | Endpoint | Opis |
| --- | --- | --- |
| `POST` | `/api/user-create` | Utworzenie konta |
| `POST` | `/api/user-destroy` | Usunięcie konta — wymagane uprawnienia administratora |
| `GET` | `/api/users` | Lista kont |
| `POST` | `/api/user-login` | Logowanie i otrzymanie tokenu |
| `POST` | `/api/user-logout` | Wylogowanie i unieważnienie tokenu |

## Autoryzacja

Po wywołaniu `/api/user-login` serwer zwraca token. Token należy przekazywać w nagłówku `Authorization` przy endpointach wymagających uprawnień administratora:

```http
Authorization: Bearer <token>
```

## Dostępne skrypty frontendu

Z katalogu `frontend`:

```bash
npm run dev      # serwer deweloperski Vite
npm run build    # kompilacja i budowa wersji produkcyjnej
npm run lint     # analiza kodu przez oxlint
npm run preview  # podgląd zbudowanej aplikacji
```

## Status projektu

Projekt jest w trakcie tworzenia. Frontend i backend są rozwijane równolegle, a część widoków nadal korzysta z tymczasowej strony testowej lub zostanie rozbudowana o pełną integrację z API.

### Uruchomienie lokalne na macOS

Z katalogu głównego uruchom `sh start-backend.sh`. Skrypt tworzy środowisko
`.venv`, instaluje Flask i Flask-CORS oraz uruchamia API na `127.0.0.1:5001`.
Można ustawić inny port zmienną `PORT`. W osobnym terminalu uruchom
`cd frontend && npm install && npm run dev`.
Frontend korzysta domyślnie z `http://localhost:5001`; inny adres można ustawić
przez `VITE_API_BASE_URL` (przykład w `frontend/.env.example`).

### Panel gościa i logowanie

Panel gościa pobiera numery pokoi i ceny z API. Po wybraniu pokoju można
podać imię i nazwisko oraz daty pobytu. Serwer odrzuca rezerwacje nachodzące
na istniejący pobyt i rezerwacje nieistniejącego pokoju. Zdjęcie pokoju jest
poglądowe; typ i pojemność pokoju nie są jeszcze częścią modelu danych.

Strona `/login` korzysta z istniejących kont w bazie. Po zalogowaniu
administrator przechodzi do `/admin`, a użytkownik do `/user`.
Token jest przechowywany w sessionStorage i sprawdzany przez
`GET /api/session` po odświeżeniu strony. Wylogowanie unieważnia token.
Nie ma jeszcze formularza rejestracji w React. Rezerwacje w istniejącym API
pozostają dostępne również bez logowania.

### Sprawdzenie zmian

```bash
npm run build --prefix frontend
npm run lint --prefix frontend
.venv/bin/python -m unittest discover -s api -p 'test_*.py' -v
```

Testy używają tymczasowej bazy i nie zmieniają danych hotelu.

### Filtrowanie pokoi (PROJECT-26)

Panel gościa pozwala filtrować cenę za noc (zakres w PLN, granice włącznie)
i dostępność przez cały wybrany pobyt. Przyjazd jest liczony od 14:00,
a wyjazd do 11:00. Daty przechodzą do formularza rezerwacji; po zapisie
lista dostępnych pokoi odświeża się. Dostępne są sortowanie po numerze
lub cenie oraz przycisk czyszczenia filtrów.

`GET /api/rooms` obsługuje opcjonalne `price_min`, `price_max` oraz parę
`check_in`, `check_out` w formacie ISO. Błędne zakresy zwracają HTTP 400.
Bez parametrów endpoint nadal zwraca wszystkie pokoje. Nakładające się
rezerwacje wykluczają pokój; przylegające terminy są dozwolone.
### Rejestr pracowników (PROJECT-23)

Administrator ma dostęp do strony `/admin/employees`: lista pracowników,
wyszukiwanie po nazwisku, stanowisku i kontakcie, dodawanie, edycja,
archiwizacja oraz przywracanie. Dane pracownika obejmują imię i nazwisko,
stanowisko i opcjonalnie e-mail oraz telefon. Archiwizacja zachowuje rekord.
Rejestr personelu jest niezależny od kont użytkowników i uprawnień logowania.

Endpointy wymagają tokenu administratora:

| Metoda | Endpoint | Działanie |
| --- | --- | --- |
| GET | /api/employees | Aktywni pracownicy; `?include_inactive=true` obejmuje archiwum |
| POST | /api/employees | Dodanie pracownika |
| PATCH | /api/employees/:id | Edycja danych; `active: false/true` archiwizuje lub przywraca |

Tabela `employees` powstaje automatycznie przy uruchomieniu backendu.
Nie zmienia istniejących pokoi, rezerwacji ani kont.
Ścieżkę bazy można ustawić zmienną `HOTEL_DATABASE_PATH`, np. do osobnej
bazy testowej. Testy API obejmują uprawnienia, walidację, edycję, archiwum
i zachowanie danych po ponownym otwarciu bazy.

Tworzenie konta z rolą administratora wymaga istniejącej sesji administratora.
Ponowne użycie istniejącego ID lub loginu zwraca 409 zamiast nadpisania konta.
