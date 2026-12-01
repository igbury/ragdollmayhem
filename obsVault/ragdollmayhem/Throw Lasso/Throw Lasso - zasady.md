---
title: "Throw Lasso - zasady"
aliases:
  - Zasady Throw Lasso
type: rules
project: Throw Lasso
created: 2026-11-13
tags:
  - zasady
  - throw-lasso
---

# Throw Lasso - zasady

> [!summary] Jak czytać
> Throw Lasso stoi na wiedzy z Grow an Egg (vault `../growanegg/obsVault/growanegg`), ale nie wszystko robimy tak samo. Przy każdej zasadzie jest kolumna **Grow an Egg**: *tak samo* (bierzemy stamtąd), *inaczej* (świadomie inne podejście) albo *nowe* (w Grow an Egg tego nie ma). Nowe zasady dopisujemy tutaj, z datą i uzasadnieniem. `CLAUDE.md` w repo ma tylko ich skrót.

## Zasady

| Zasada | Dlaczego | Grow an Egg | Od kiedy |
|---|---|---|---|
| Kod Luau według skilla **roblox-best-practices** (VARIABLES / FUNCTIONS / INITIALIZATION, bez komentarzy w środku funkcji) | jeden styl kodu w obu grach | tak samo | 2026-11-10 |
| Wszystko, co widzi gracz, w stylu Grow an Egg: UiKit, Montserrat ExtraBold, czarne obrysy, każda akcja ma dźwięk i „pop” | gry tej samej grupy mają wyglądać jak rodzina | tak samo | 2026-11-10 |
| **Bez materiału Neon** nigdzie (mapa, efekty, lasso, UI). Zamiast niego Plastic z wariantem `Studs` albo SmoothPlastic; blask z koloru i światła | Neon wygląda okropnie | inaczej (pety z Grow an Egg zostają bez zmian) | 2026-11-11 |
| **Nigdy równych schodkowych tarasów.** Zbocza to kolumny klocków o nierównej wysokości | tarasy wyglądały sztucznie | nowe | 2026-11-11 |
| Wyglądu petów nie zmieniamy | to modele Grow an Egg | tak samo | 2026-11-10 |
| Gdy nie wiadomo, **pytać Agora** zamiast zgadywać | mniej przeróbek | tak samo | 2026-11-10 |
| **Każda nowa funkcja, animacja i efekt dostaje własny dźwięk** z ElevenLabs, nie dźwięk z Grow an Egg. Szczegóły: [[Dzwieki - wlasne z ElevenLabs]] | dźwięków z Grow an Egg nie dało się słuchać w tej grze | inaczej | 2026-11-13 |
| Nie wymyślamy ID zasobów; każde ID sprawdzone w Studio | wymyślone ID nie działają | tak samo | 2026-11-10 |
| Bez publikowania i zmian w Creator Hub bez zgody Agora | to jego decyzje | tak samo | 2026-11-10 |
| Commit i push tylko na prośbę Agora; przed commitem `tools/check/check.sh` | kontrola nad historią | tak samo | 2026-11-10 |
| Repo Grow an Egg (`../growanegg`) tylko do czytania | to inna gra | nowe | 2026-11-10 |
| Rzut w stylu anime: zwykłe rzuty dostają efekty rosnące z siłą, pełne animacje tylko przy **Lucky Throw** (szczegóły do omówienia). Instrukcja: [[Animacja rzutu - kierunek anime]] | modne, dobre do promocji na TikToku | inaczej | 2026-11-13 |
| Animacje nawiązują do **klimatu** anime, ale bez nazw, postaci, logo i dźwięków z anime; każda ma własną nazwę | Roblox usuwa gry z cudzą własnością | nowe | 2026-11-13 |
| Ostrzeżenie o szybkich błyskach w opisie gry | animacje anime mocno migają | nowe | 2026-11-13 |
| Animacje i efekty **sprawdzamy na nagraniu w pełnym tempie** (nagranie okna Studio, rozbiór klatka po klatce, porównanie z referencjami), nie tylko na zatrzymanych kadrach. Zasady i wnioski: [[VFX - jak robic efekty zeby pasowaly]], [[Analiza STAR LOOP v2 - porownanie z referencjami]] | zatrzymany kadr wyglądał dobrze, a w ruchu efekt ginął | nowe | 2026-11-13 |
| **STAR LOOP v3 to minimalny poziom jakości** dla animacji anime (impact z treścią, lot za pętlą, fale po trafieniu, poza na koniec), a nie wersja końcowa: zostaje otwarty do poprawek | Agor: „nie jest idealnie, ale o niebo lepiej” | nowe | 2026-11-13 |
| Animacje postaci według skilla **roblox-animation**: pięć czytelnych póz na akcję, klatka kluczowa tylko wtedy, gdy zmienia sylwetkę, arkusz `preview` przed grą. Cięcia nie mogą zasłaniać tego, co robi postać | początek STAR LOOP v2 był chaotyczny i nieczytelny | nowe | 2026-11-13 |
| **Efekty robimy sami**, nie z paczek z Creator Store: ostre kształty z Blendera (`tools/blender/build_anime_fx.py` → `ReplicatedStorage.AnimeFx`), cząsteczki na wbudowanych teksturach Robloxa, a potem na własnych teksturach z Blendera wgranych przez Agora | efekty mają pasować do każdej animacji, bez cudzych tekstur | nowe | 2026-11-13 |

## Grow an Egg: co bierzemy, co inaczej

- **Bierzemy:** UiKit i wygląd okien, system ekwipunku petów (port od Kuby), modele petów, płot działki (GaeFence), SoundFX jako mechanizm odtwarzania, styl klockowych modeli ([[Block style models]] w vaulcie Grow an Egg).
- **Inaczej:** materiały (bez Neonu), dźwięki (własne), animacje postaci jako klipy póz z JSON (bez wgrywanych animacji), modele z Blendera budowane kodem (krowa, lassa).

## Notatki z vaulta Grow an Egg

Vault Grow an Egg: `../growanegg/obsVault/growanegg` (tylko do czytania). Linki poniżej to nazwy tamtych notatek.

| Notatka Grow an Egg | Do czego u nas | Jak | Od kiedy |
|---|---|---|---|
| [[Styl ikon interfejsu - blocky low-poly]] | ikony HUD, sklepu, lass, krów | tak samo | 2026-11-13 |
| [[Styl ikon gamepassow i developer productow]] | ikony zakupów za Robuxy, gdy dojdą | tak samo | 2026-11-13 |
| [[Styl miniaturek Roblox - proces tworzenia]] | miniaturka i ikona gry przed premierą | tak samo | 2026-11-13 |
| [[Tworzenie TikTokow - instrukcje i przyklady]] | teasery Throw Lasso; nagrywanie z Admin Panelu (RECORD, ramka 9:16) | tak samo | 2026-11-13 |
| [[Block style models]] | drzewa, skały i dekoracje mapy | tak samo | 2026-11-13 |
| [[Styl petow - klockowe stwory fantasy]] | tylko do czytania, pety się nie zmieniają | tak samo | 2026-11-13 |
| [[Styl batow]] | styl lass: jeden przedmiot w motywie biomu | inaczej: bez Neonu na akcentach, budowane w Blenderze kodem | 2026-11-13 |
| [[Styl bossow - klockowe kolosy]] | poziomy krowy-manekina | inaczej: akcent poziomu z koloru, nie ze świecenia | 2026-11-13 |
| [[Animacja wyklucia z noobem - referencja]] | sposób pracy przy animacjach (dopasowanie do tego, co gracz ma, kamera, UI, muzyka, pułapki) | inaczej: rzut w stylu anime, patrz [[Animacja rzutu - kierunek anime]] | 2026-11-13 |

Pomijamy karty poszczególnych petów i bossów oraz konkretne animacje wykluć: to treść Grow an Egg, nie zasady.

## Powiązane

- [[Anime - spis]]: wszystko o anime w jednym miejscu (folder `Anime`)
- [[Dzwieki - wlasne z ElevenLabs]]
- `TODO_AND_WORKLOG.md` w repo: dziennik pracy
