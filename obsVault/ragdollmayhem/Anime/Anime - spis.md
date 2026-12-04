---
title: "Anime - spis"
aliases:
  - Anime
  - Wszystko o anime
type: index
project: Throw Lasso
created: 2026-11-13
tags:
  - anime
  - spis
  - throw-lasso
---

# Anime: wszystko w jednym miejscu

> [!info] Przeniesione z Throw a Lasso (2026-12-01)
> Ten folder przyszedł z vaulta Throw a Lasso (gałąź `claude/rozbudowa-referencja` w repo `throwalasso`, oryginał tam został). Ścieżki do kodu (`AnimeFx.luau`, `AnimeDemoV2.luau`, `tools/textures/build_anime_textures.py`, `assets/textures`) dotyczą **tamtego repo**, nie Ragdoll Mayhem. Zasady specyficzne dla Throw a Lasso (bez Neonu, styl Grow an Egg, motyw lassa, Lucky Throw) nie obowiązują tu automatycznie: Ragdoll Mayhem ma własny, komiksowy styl. Notatki o samym Throw a Lasso są w folderze `Throw Lasso`. Pierwsze użycie tej wiedzy w Ragdoll Mayhem: [[Finisher - deszcz mieczy - analiza referencji]].

> [!summary] Od czego zacząć
> Rzut lassem idzie w stronę anime. Zwykłe rzuty dostają efekty rosnące z siłą rzutu. Pełne animacje są tylko przy **Lucky Throw** (ok. 1%, szczegóły do ustalenia). Zacznij od instrukcji [[Animacja rzutu - kierunek anime]], a resztę doczytaj według tabeli niżej.

## Notatki

| Notatka | Co w niej jest | Kiedy czytać |
|---|---|---|
| [[Animacja rzutu - kierunek anime]] | główna instrukcja: decyzje Agora, poziomy oprawy, Lucky Throw, przepis na animację, techniki w Roblox, lista kroków i szablon karty animacji, STAR LOOP v1/v2, otwarte okno poprawek, luki w zasadach | przed każdą nową animacją |
| [[Referencje anime - analiza 5 TikTokow]] | rozbiór pięciu TikToków klatka po klatce (v5 najważniejszy), wspólne wnioski | gdy potrzebny wzór ujęcia, impact frame'u albo palety |
| [[VFX - jak robic efekty zeby pasowaly]] | 14 zasad robienia efektów, liczby z paczek, receptury pod lasso, czego unikać | przed każdym nowym efektem |
| [[Analiza STAR LOOP v2 - porownanie z referencjami]] | nasze nagranie obok referencji, liczby, wnioski, wynik wersji 3 | gdy poprawiamy STAR LOOP albo sprawdzamy jakość |
| [[VFX w Blenderze - styl komiksowy (do opracowania)]] | biblioteka komiksowych VFX w Blenderze (`assets/vfx/comic_fx.py`): wyglądy klatki, efekty, jak używać, co dalej | przed pracą nad efektami w Blenderze (podglądy finisherów) |
| [[Referencje VFX Roblox - 3 TikToki (2026-12-01)]] | trzy filmiki VFX z Roblox od Agora, klatka po klatce: jak naprawdę działają impact frame'y (serie kart, przejścia, animacja na dwójki) | przed każdym impact framem i dużym efektem |
| [[Impact frame'y w anime - kiedy i po co]] | 7 ujęć walk z anime (One Piece, MHA, JJK, FLCL) klatka po klatce: kiedy dawać impact frame, ile klatek, co pokazuje, rytm przed i po, długie wyglądy z powodem, ciężar bez kart; ocena finishera v3 | **przed każdym impact framem**, finisherem i sceną walki |
| [[VFX w stylu battlegrounds - refka Haymaker (2026-12-02)]] | **styl efektów, który Agor chce „dokładnie tak”**: biały rdzeń, kolor, czarny kontur i odłamki, poświata, wiry wstęg, kopuła, impact frame z rastrem, płynna fala, fontanny z ciemnymi bliźniakami, rozpad; przepis w złocie pod finisher | **przed każdym efektem VFX** |
| [[Refki VFX - domena ognia i czerwona kula (2026-12-02)]] | dwie kolejne refki tego stylu, klatka po klatce: ładowanie z ruchem do środka, rysowany okrąg, cięcia przez efekt (karty z ukośnymi smugami), karty z gwiazdami czterokątnymi, implozja i pusta klatka, długi skutek; propozycje do v7 finishera | przed każdym efektem VFX i przed planowaniem cięć |
| [[Aura w stylu anime - rozbiór i przepis]] | wzór każdej aury (kadr od Agora), z czego jest i jak ją zrobić w grze | **przed każdą aurą** |
| [[Ciężar i skala w anime - deszcz broni (Fate)]] | 3 ujęcia ufotable (Gate of Babylon, Heaven's Feel, motor wśród spadających płyt) klatka po klatce: broń jako postać, lądowanie jako wydarzenie, salwy i oddechy, wolne wielkie masy, aura, pieczęć przed atakiem, skala przez małą postać; plan v5 finishera | przed deszczem pocisków, wielkimi obiektami, aurą |
| [[Mini finisher - rękawice bokserskie - analiza referencji]] | kończący atak broni: wahadło po ósemce, trzymany zamach, cięcie przez rękawicę, seria sierpów z zatrzymaniami, każda klatka; podgląd ruchu i podgląd z efektami, czego nauczyły | przed mini finisherem dowolnej broni i przed seriami ciosów |

Załączniki (paski klatek, zrzuty) są w `Anime/Zalaczniki`: `Referencje anime`, `Przyklad STAR LOOP`, `Analiza STAR LOOP v2`, `STAR LOOP v2`.

## Co jest w grze

- **STAR LOOP** (`src/client/AnimeDemo.luau`, klip `StarLoopClip`): pierwszy przykład, wersja 3 to minimalny poziom jakości. Admin Panel → THROW → STAR LOOP DEMO.
- **STAR LOOP V2** (`src/client/AnimeDemoV2.luau`, klip `StarLoopV2Clip`):
  - własne tekstury (`assets/textures`, ID w `AnimeFx.TEXTURE_IDS`);
  - pięć czytelnych póz przed wyrzutem;
  - montaż dziesięciu ujęć;
  - kamera nie wchodzi w teren.
  
  Admin Panel → THROW → STAR LOOP V2.
- **Efekty** (`src/client/AnimeFx.luau`): kształty z Blendera (`tools/blender/build_anime_fx.py` → Studio-only `ReplicatedStorage.AnimeFx`), cząsteczki na własnych teksturach (`tools/textures/build_anime_textures.py`).

## Zasady, które dotyczą anime

Pełna tabela: [[Throw Lasso - zasady]].
- Rzut w stylu anime: pełne animacje tylko przy Lucky Throw.
- Nawiązujemy do **klimatu** anime, bez nazw, postaci, logo i dźwięków. Każda animacja ma własną nazwę.
- Ostrzeżenie o szybkich błyskach w opisie gry.
- Animacje i efekty sprawdzamy na nagraniu w pełnym tempie, klatka po klatce, w porównaniu z referencjami.
- STAR LOOP v3 to minimalny poziom jakości.
- Animacje postaci według skilla roblox-animation: pięć czytelnych póz.
- Efekty robimy sami (Blender + własne tekstury), bez paczek z Creator Store.
- Każda animacja i każdy efekt ma własny dźwięk ([[Dzwieki - wlasne z ElevenLabs]]).

## Otwarte sprawy

> [!todo] Do ustalenia z Agorem
> - **Lucky Throw:**
>   - szansa, wagi animacji, „pity”;
>   - czy daje bonus w grze;
>   - lista pierwszych animacji i ich motywy.
> - Progi poziomów oprawy zwykłych rzutów.
> - **Emocje gracza:** skąd się biorą, poza pozą, kamerą i napisami (przypomnieć przy nowych animacjach podstawowego rzutu).
> - Ton (na poważnie czy z humorem), styl napisów z nazwą, muzyka pod Lucky Throw, długość i pomijanie, co widzą inni gracze, uproszczenia na telefonach. Szczegóły: sekcja „Luki” w [[Animacja rzutu - kierunek anime]].
> - **STAR LOOP, otwarte okno poprawek:**
>   - dźwięki tymczasowe;
>   - brak lassa w ręce w pozie końcowej;
>   - wybuch umiarkowany.

## Obok anime

- [[Rzut - kamera z oczu peta]]: zwykły rzut przy złapaniu (ujęcie z oczu peta, nazwa po literze). Nie jest anime, wzór wzięty z innej gry tego gatunku.
