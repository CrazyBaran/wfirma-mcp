# wfirma-mcp

Serwer [MCP](https://modelcontextprotocol.io/) (Model Context Protocol) łączący asystentów AI (Claude, Cursor i inne) z systemem księgowym [wFirma.pl](https://wfirma.pl).

Opakowuje [REST API wFirmy](https://doc.wfirma.pl/) i udostępnia 69 narzędzi obsługujących faktury, kontrahentów, koszty, płatności, towary oraz słowniki pomocnicze.

## Obsługiwane moduły

| Moduł | Narzędzia | Operacje |
|---|---|---|
| **Faktury** | 7 | find, get, add, edit, delete, download (PDF/PNG), send (email) |
| **Kontrahenci** | 5 | find, get, add, edit, delete |
| **Płatności** | 5 | find, get, add, edit, delete |
| **Koszty** | 7 | find, get, add, edit, delete, find (wg miesiąca), wyczyść cache schematów |
| **Towary / Produkty** | 5 | find, get, add, edit, delete |
| **Serie** (numeracja faktur) | 5 | find, get, add, edit, delete |
| **Tagi** | 5 | find, get, add, edit, delete |
| **Kody VAT** | 5 | find, get, add, edit, delete |
| **Notatki** | 5 | find, get, add, edit, delete |
| **Konta firmowe** | 5 | find, get, add, edit, delete |
| **Sposoby dostawy faktur** | 5 | find, get, add, edit, delete |
| **Opisy faktur** | 5 | find, get, add, edit, delete |
| **Kraje deklaracji** | 2 | find, get (tylko odczyt) |
| **Języki tłumaczeń** | 2 | find, get (tylko odczyt) |
| **Schematy operacji księgowych** | 1 | get (tylko odczyt) |

### Czego nie obsługuje

Następujące obszary API wFirmy **nie są** zaimplementowane:

- Paragony
- Konta bankowe
- Magazyn / gospodarka materiałowa
- Pracownicy i kadry
- KPiR (Księga Przychodów i Rozchodów)
- Raporty JPK / SAF-T
- Oferty i wyceny
- Zamówienia
- Załączniki
- Kalendarz i zadania
- Rejestracja czasu pracy
- Zarządzanie wieloma firmami (jedna firma na instancję serwera przez `WFIRMA_COMPANY_ID`)

## Ostrzeżenie — testowanie na koncie z firmą produkcyjną

> [!WARNING]
> Jeśli na koncie administratora masz już firmę produkcyjną i tworzysz nowe konto testowe w celu przetestowania tego serwera MCP, **pamiętaj o weryfikacji konta testowego**. wFirma stosuje mechanizm fallback: jeżeli administrator ma więcej niż jedną firmę, a jedna z nich jest niedostępna (np. nieopłacona lub niezweryfikowana), API automatycznie przypisuje operacje do najstarszej aktywnej firmy tego administratora. Możesz w ten sposób nieświadomie tworzyć faktury lub edytować dane w firmie produkcyjnej.

## Wymagania

- Python 3.11+ lub Docker
- [`uv`](https://docs.astral.sh/uv/) — jeśli uruchamiasz lokalnie
- Konto wFirma z włączonym dostępem do API — klucze (`accessKey`, `secretKey`, `appKey`) znajdziesz w panelu wFirma w zakładce **Ustawienia → API**

## Konfiguracja

Skopiuj `.env.example` do `.env` i uzupełnij dane:

```bash
cp .env.example .env
```

```dotenv
WFIRMA_ACCESS_KEY=twoj_access_key
WFIRMA_SECRET_KEY=twoj_secret_key
WFIRMA_APP_KEY=twoj_app_key
WFIRMA_COMPANY_ID=        # opcjonalne: wymagane przy kontach z wieloma firmami
WFIRMA_TRANSPORT=stdio    # stdio (domyślnie) lub http
WFIRMA_HTTP_PORT=8000     # używane tylko przy WFIRMA_TRANSPORT=http
```

`WFIRMA_COMPANY_ID` jest potrzebne tylko wtedy, gdy użytkownik API ma dostęp do więcej niż jednej firmy.

## Uruchamianie

### Docker (zalecane do samodzielnego wdrożenia)

Zbuduj i uruchom przez Docker Compose — zmienne środowiskowe pobierane są z pliku `.env`:

```bash
docker compose up --build
```

Serwer nasłuchuje na porcie `8000` (transport HTTP).

Możesz też uruchomić bez Compose:

```bash
docker build -t wfirma-mcp .
docker run --rm --env-file .env -p 8000:8000 wfirma-mcp
```

### Lokalnie — transport stdio (domyślny)

Przeznaczony dla klientów MCP działających jako proces potomny (Claude Desktop, Claude Code, Cursor itp.):

```bash
uv sync
uv run wfirma-mcp
```

### Lokalnie — transport HTTP

```bash
uv sync
WFIRMA_TRANSPORT=http uv run wfirma-mcp
```

Serwer nasłuchuje na `0.0.0.0:8000` (lub porcie z `WFIRMA_HTTP_PORT`).

> [!CAUTION]
> Transport HTTP **nie ma żadnego uwierzytelniania**. Serwer udostępnia pełen odczyt, zapis i usuwanie danych w Twoim systemie księgowym — każdy, kto dosięgnie portu `8000`, uzyskuje pełną kontrolę nad kontem wFirma. **Nigdy nie wystawiaj go bezpośrednio do internetu.** Uruchamiaj go wyłącznie na `localhost`, w izolowanej sieci, albo za reverse proxy wymuszającym uwierzytelnianie.

## Podłączenie do Claude Desktop

Dodaj wpis do konfiguracji Claude Desktop (`~/Library/Application Support/Claude/claude_desktop_config.json` na macOS):

**Wariant lokalny (stdio):**

```json
{
  "mcpServers": {
    "wfirma": {
      "command": "uv",
      "args": ["run", "--directory", "/bezwzgledna/sciezka/do/wfirma-mcp", "wfirma-mcp"]
    }
  }
}
```

**Wariant Docker (HTTP):**

```json
{
  "mcpServers": {
    "wfirma": {
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

## Podłączenie do Claude Code

**Wariant lokalny (stdio):**

```bash
claude mcp add wfirma -- uv run --directory /bezwzgledna/sciezka/do/wfirma-mcp wfirma-mcp
```

**Wariant Docker (HTTP):**

```bash
claude mcp add --transport http wfirma http://localhost:8000/mcp
```

## Konwencje danych

- **Wartości pieniężne** są stringami w formacie `"100.00"` (dwa miejsca po przecinku, separator kropka)
- **Daty** w formacie `"YYYY-MM-DD"`
- **Paginacja** przez parametry `page` (od 1) i `limit`

### Filtrowanie — `conditions`

Najprostsza forma to słownik filtrów równości:

```json
{"payment_state": "unpaid"}
```

Wartość może też być słownikiem `{operator: wartość}` — każdy operator daje osobny warunek,
więc zakres na jednym polu zapisuje się w jednym wpisie:

```json
{"date": {"ge": "2026-01-01", "le": "2026-01-31"}}
```

Dostępne operatory: `eq`, `ne`, `gt`, `lt`, `ge`, `le`, `like`, `not like`, `in`,
`is null`, `is not null`. Dla `in` wartością może być lista. Warunki łączone są przez `AND`.

### Ograniczanie odpowiedzi — `fields`

Każde narzędzie `find_*` przyjmuje opcjonalny `fields` — listę kolumn w notacji `Model.pole`.
Ograniczenie jest realizowane po stronie API wFirmy, więc zmniejsza zarówno rozmiar
odpowiedzi, jak i czas zapytania:

```json
{"fields": ["Invoice.id", "Invoice.fullnumber", "Invoice.date", "Invoice.brutto"]}
```

Bez `fields` API zwraca komplet pól, co przy 20 rekordach potrafi przekroczyć limit
kontekstu modelu.

## Testy

```bash
uv sync --group dev
uv run pytest
```

Testy używają `respx` do mockowania HTTP i nie wymagają aktywnego konta wFirma.

## Licencja

MIT
