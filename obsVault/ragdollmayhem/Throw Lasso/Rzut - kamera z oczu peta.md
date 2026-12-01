---
title: "Rzut - kamera z oczu peta"
type: animation
project: Throw Lasso
created: 2026-11-13
tags:
  - animacja
  - rzut
  - kamera
  - throw-lasso
---

# Rzut - kamera z oczu peta

> [!summary] O co chodzi
> Agor przysłał nagranie rzutu z popularnej gry tego samego gatunku: tam rzuca się jedzeniem, u nas lassem. W referencji kamera długo podjeżdża do jedzenia leżącego na ziemi, a potem przychodzi zwierzak. U nas zamiast tego jest **ujęcie z oczu zwierzaka**: idzie po trawie, nad nim przesuwa się cień pętli, podnosi głowę, z góry spada lasso i go łapie. Bierzemy tylko układ ujęć, bez modeli, grafik i dźwięków tamtej gry.

## Referencja: przebieg rzutu (nagranie 30 s, 60 kl./s)

| Czas | Co się dzieje |
|---|---|
| 9-10 s | gracz na krawędzi, pasek „TAP TO THROW” |
| 11 s | rzut, kamera tuż za ramieniem |
| 12-18 s | kamera goni jedzenie przez biomy (ok. 1 s na biom), u góry rośnie licznik LUCK i nazwa biomu |
| 18.0-18.75 s | lądowanie w ostatnim biomie, kłąb kurzu |
| 19.0 s | krótkie ściemnienie |
| 19.5-24 s | **to zastępujemy:** niska kamera przy ziemi wolno podjeżdża do jedzenia (4,5 s), winieta, „tap to skip” |
| 24.25-27 s | zbliżenie na jedzenie, zwierzak wchodzi w kadr, litery nazwy odsłaniają się po jednej |
| 27.25 s | błysk w kolorze rzadkości, krąg, cząsteczki, nazwa i zarobek |
| 28-29 s | zwierzak stoi, „tap to continue”, potem biały fade |

![[referencja - kluczowe klatki.jpg]]
![[referencja - koncowka rzutu.jpg]]

**Wnioski z referencji:**
- Napięcie bierze się z ciszy i czekania: pusta scena, winieta, powolny ruch kamery. Potem nagle pojawia się zwierzak.
- Rzut nie kończy się na lądowaniu. Ma ciąg dalszy z jasnym „kto to?”, czyli odsłanianie nazwy.
- Cały rzut, łącznie z odsłonięciem, trwa długo (ok. 20 s), ale da się go pominąć tapnięciem.

## Nasze ujęcie z oczu peta (ThrowSequence, faza `pov`)

Tylko przy złapaniu (bez peta nie ma czyich oczu). Po 80% lotu (`SEQUENCE.petPovCut`) obraz ściemnia się do czerni (0,35 s, `petPovDip`) i rozjaśnia się na oczach złapanego zwierzaka (0,5 s, `petPovFadeIn`). Pięć taktów według skilla roblox-animation (`SEQUENCE.petPov`, razem 3,45 s; Agor: v2 była trochę za szybka):

| Takt | Czas | Kamera | Lasso | Dźwięk |
|---|---|---|---|---|
| 1. Idzie | 0-1,7 s | na wysokości oczu (68% wysokości peta), krok w stronę miejsca lądowania, kołysanie, kiwanie głową, wzrok w trawę | wysoko poza kadrem, lina ukryta; od 0,3 s na trawie pojawia się cień pętli (ciemny pierścień) i przesuwa się w stronę peta | `PetPovSteps` |
| 2. Zauważa | 1,7-2,2 s | zatrzymuje się, głowa unosi się i zamiera | nad głową, pojawia się zwisająca lina | `LassoIncoming` (świst z góry) |
| 3. Patrzy w górę | 2,2-2,55 s | szybkie odchylenie w górę (do 62°), lekki przechył, szerszy kąt | pętla kręci się tuż nad głową, lina biegnie po niebie do rzucającego | |
| 4. Spada | 2,55-2,95 s | patrzy w górę | pętla spada prosto w dół wokół kamery, coraz szybciej, i wychodzi poza krawędzie kadru | |
| 5. Szarpnięcie | 2,95-3,45 s | biały błysk, wstrząs, kamera szarpnięta w stronę rzucającego i w dół, przechył; ostatnie 0,25 s ściemnia się do czerni | pętla leży na ziemi, kłąb kurzu | `LassoCatchSnap` |

Potem, jak w referencji, **bez losowania sylwetek** (Agor, 2026-11-13: „bez tej animacji losowania, patrz na film, przejście zbyt nagłe”):
- rozjaśnienie z czerni na **bliskie, niskie ujęcie z boku pętli**: widać tylko nogi peta szarpiącego się w zaciskającej pętli, jak łapy w referencji (Agor: w v2 cały pet był już widać, a litery dalej się pojawiały). Kamera jest z boku (75°), żeby lina do rzucającego nie przechodziła przez obiektyw, i lekko podjeżdża;
- na dole nazwa w pustych miejscach `_ _ _`, litery pojawiają się po jednej w losowej kolejności (`SEQUENCE.nameReveal` 2 s, tyknięcie `RouletteTick` przy każdej), wielkość 7,5% wysokości ekranu;
- ostatnia litera przychodzi z wybuchem w kolorze rzadkości, a kamera w 0,4 s odjeżdża na całego peta: pełna nazwa (z mutacją, np. HUGE ELEPHANT), pod nią rzadkość i licznik „1 in N” liczący od 1 w górę (0,7 s, dźwięk `OddsTick`), promienie, iskry, okrzyk rzadkości, karta peta, podskok. Czas na przeczytanie: `revealHold` 1,6 s.

Pet jest budowany pod ziemią już na początku ujęcia z oczu peta, żeby jego modele zdążyły się wczytać przed rozjaśnieniem.

Tapnięcie: w ujęciu z oczu peta od razu przechodzi do nazwy; w trakcie nazwy od razu ją pokazuje.

![[nasze v3 - wolniej, nogi w petli, 1 in N.jpg]]
![[nasze v2 - przejscia i nazwa po literze.jpg]]
![[nasze - caly rzut.jpg]]
![[nasze - z oczu peta klatka po klatce.jpg]]

**Szczegóły techniczne:**
- Cień pętli (Agor 2026-11-13: popraw cień): cienki, miękki pierścień o szerokości liny pętli, rysowany na płaskiej części z `SurfaceGui`. To 5 kółek z `UICorner` i `UIStroke`, od ciemnego środka do jasnego brzegu. Wcześniejszy kształt `Ring` z efektów anime miał zęby jak piła i grubą obręcz. Kiedy pętla jest wysoko, cień jest szerszy, rozmyty i jaśniejszy, a niżej ostry i ciemny (`POV_SHADOW_*`). Prawdziwy cień pętli zwykle pada tam, gdzie pet nie patrzy.

![[cien petli - przed i po.jpg]]
- Na czas ujęcia pętla dostaje promień 3, żeby wyraźnie objąć kamerę. Ślad lotu jest wyłączony (inaczej przez kadr przechodziłaby przezroczysta płachta), iskier jest mniej.
- Winieta to cztery czarne krawędzie z `UIGradient`, jak w referencji.
- Napisy u góry (moc, szczęście, biom) są schowane w trakcie ujęcia i wracają przy lądowaniu.
- Rzut trwa teraz 10,2 s od kliknięcia do następnego paska (wcześniej 5,9 s); limit w teście `first_minutes` podniesiony z 9 do 12 s, bo Agor chce wolniej, bliżej filmu (tapnięcie pomija). Serwer (`getRevealEnd`) i test liczą czas tak samo przez `LassoConfig.GetCatchTime`.

## Otwarte

- Agor generuje cztery dźwięki (prompty w `docs/SOUND_PROMPTS.md`: PetPovSteps, LassoIncoming, LassoCatchSnap, OddsTick). Do tego czasu `LassoIncoming` używa świstu rzutu, `LassoCatchSnap` dźwięku zaciśnięcia, `OddsTick` tyknięcia monet, a kroki są ciche.
- Do decyzji Agora:
  - czy ujęcie ma być przy każdym złapaniu, czy rzadziej (np. tylko w nowym biomie albo przy Rare+);
- Prawdziwy rzut z krawędzi (pasek) w Play niesprawdzony. Ujęcie było odpalane z testowym wynikiem rzutu.

## Powiązane

- [[Animacja rzutu - kierunek anime]]
- [[Dzwieki - wlasne z ElevenLabs]]
- [[Throw Lasso - zasady]]
