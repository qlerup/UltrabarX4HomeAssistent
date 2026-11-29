# UltraBar til Home Assistant

## Installation med HACS

Åbn **HACS → ⋮ → Brugerdefinerede repositories**. Indsæt `https://github.com/qlerup/UltrabarX4HomeAssistent`, og vælg typen **Integration**. Find **UltraBar**, vælg **Download**, og genstart Home Assistant. Tilføj derefter **UltraBar** under **Indstillinger → Enheder og tjenester**.

## Manuel installation

Pak releasens `ultrabar.zip` ud direkte i `config/custom_components/ultrabar/`, eller brug kildekoden som beskrevet nedenfor.

Kopiér mappen `custom_components/ultrabar` til `config/custom_components/ultrabar` på din Home Assistant, og genstart Home Assistant. Tilføj **UltraBar** under **Indstillinger → Enheder og tjenester → Tilføj integration**.

Vælg fx typen `light` for at dele alle nuværende og fremtidige lys. Vil du kun dele én lampe, skal du vælge den under **Medtag enkelte entiteter**. Under **Udelad enkelte entiteter** kan du undtage fx soveværelseslampen fra den valgte type.

Åbn **Konfigurér** på integrationen for at ændre udvalget. Gemte ændringer gælder ved næste forespørgsel. Ryd alle tre felter for at stoppe delingen.

## Lokalt API

Klienten henter kataloget fra Home Assistants egen adresse og port med `GET /api/ultrabar/v1/entities`. Brug Home Assistants sædvanlige `Authorization: Bearer <token>` i HTTP-headeren. Endpointet følger Home Assistants netværksadgang og brugerens læserettigheder. Udvalget gælder UltraBar-kataloget. Tokenets rettigheder til Home Assistants øvrige API styres af Home Assistant.

Eksempel på svar med én valgt lampe:

```json
{"entities":[{"entity_id":"light.stue","domain":"light","name":"Stuelampe","state":"off","unit_of_measurement":null,"actions":["turn_on","turn_off","toggle"]}]}
```

Brug `entity_id` som reference og `name` som knappens foreslåede navn. Listen sorteres efter `entity_id`. Et tomt udvalg giver `{"entities":[]}`. Entiteter uden en registreret tilstand i Home Assistant udelades, indtil de findes igen.

### Læs og styr en entitet

Brug `GET /api/ultrabar/v1/entities/light.stue` til at hente én lampes aktuelle tilstand. Både kataloget og enkeltsvaret indeholder Home Assistants senest rapporterede `state`, en eventuel måleenhed og en liste over tilladte `actions`.

Send fx `POST /api/ultrabar/v1/entities/light.stue` med `Content-Type: application/json` og kroppen `{"action":"turn_on"}`. Brug samme Bearer-token som ved læsning. Svaret indeholder entiteten med senest kendte tilstand. En fysisk enhed kan rapportere ændringen senere. Hent da tilstanden igen med GET.

Lys, kontakter og input-booleans understøtter `turn_on`, `turn_off` og `toggle`. Knapper understøtter `press` og scener `turn_on`. Sensorer kan aflæses. Vis kun handlingerne i entitetens `actions`. Ved gentagelse efter en netværksfejl kan `toggle` og `press` udføre handlingen igen.

Fravalgte entiteter giver HTTP 404. Manglende login giver 401, manglende styringsrettighed ved læseadgang giver 403, en ukendt handling giver 400, og en utilgængelig enhed giver 409 ved styring.
Lys kan desuden tilbyde `set_brightness` med `brightness_pct` (0–100), `set_color` med `rgb_color` ([R,G,B]) og `set_temperature` med `color_temp_kelvin`. Gardiner tilbyder `open_cover`, `close_cover`, `stop_cover` og/eller `set_cover_position` med `position` (0–100). Læs aktuelle værdier og kelvingrænser i `attributes`.
