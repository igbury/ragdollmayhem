# Raport wydajności (FPS): Ragdoll Mayhem, build dev (`src/`, gałąź cosmic-bike)

Data: 2026-12-01. Środowisko: Roblox Studio, Play Solo (klient i serwer w jednym procesie), jakość grafiki 21 (maks.), okno 1340x860, streaming włączony, 1 gracz (admin, tryb boga, samouczek pominięty).

## Jak mierzono

- **Klient**: każda klatka z `RenderStepped` (FPS, mediana, p95, p99, max, „1% low”, liczba klatek > 33 ms), co 0,5 s `Stats`: czas CPU i GPU renderu, krok fizyki klienta, prymitywy i kontakty.
- **Serwer**: częstotliwość `Heartbeat` (Hz), **prędkość symulacji** (suma dt z `PreSimulation` / czas rzeczywisty: 1,00x = fizyka nadąża, mniej = „slow motion”), `PhysicsStepTimeMs`, `HeartbeatTimeMs` (praca Lua), `ContactsCount`.
- Scenariusze uruchamiane przez panel admina (`spawn`, `brawl`, `killall`, `disaster`), remote `Action` (mapa, pojazd) i klawisze (W, Z). Okno pomiaru 15–27 s.
- Studio ogranicza klienta do 60 FPS, więc zapas mocy widać po czasach CPU/GPU renderu (budżet 16,7 ms na klatkę).

> **Ważne zastrzeżenie.** Od połowy Nocy Zombie okno Studio zeszło na drugi plan (na pierwszym był Minecraft). Studio w tle dławi klienta do **15 FPS i przestaje renderować (GPU 0 ms)**. Dlatego **FPS klienta od Nocy Zombie do końca jest nieważny** (oznaczone ⚠). Te liczby pokazują sam limit tła. Dane serwera są ważne przez cały test, bo serwer liczył dalej na 60 Hz (np. Noc Zombie: serwer 59,5 Hz, klient 29 FPS).

## Wyniki: klient

| # | Scenariusz | FPS | 1% low | p95 ms | max ms | klatki >33 ms | CPU renderu ms | GPU ms | krok fizyki klienta ms |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Menu (bezczynnie) | 60,0 | 41 | 18,2 | 28 | 0 | 5,9 | 3,2 | 0,2 |
| 2 | Arena, bez akcji | 60,0 | 42 | 18,5 | 26 | 0 | 5,0 | 5,1 | 0,9 |
| 3 | 30 żywych dummies | 60,0 | 37 | 20,8 | 32 | 0 | 7,4 | 5,8 | 1,5 |
| 4 | Bójka (wszyscy walczą) | 59,1 | 30 | 22,8 | 38 | 6 | 12,5 (max 34) | 5,8 | 1,8 |
| 5 | Zabij wszystkich (stos ragdolli) | 59,4 | 25 | 18,4 | **90** | 5 | 5,8 | 5,9 | 1,3 |
| 6 | Tornado | **28,1** | 5 | 110 | 224 | 218 | 9,6 | 6,2 | **11,6** |
| 7 | Tsunami | **35,6** | 2,5 | 81 | **740** | 59 | 10,3 (max 62) | 5,2 | 2,8 |
| 8 | Meteory | 42,2 | 6 | 65 | 189 | 131 | 11,7 (max 66) | 5,7 | 2,5 |
| 9 | Atomówka | 52,2 | 6 | 26 | 351 | 45 | 10,6 (max 89) | 6,1 | 1,7 |
| 10 | Trzęsienie ziemi | **32,4** | 6 | 87 | 241 | 182 | 8,1 | 6,3 | 2,9 |
| 11 | Wulkan | 53,3 | 10 | 33 | 138 | 69 | 7,4 | 5,9 | 2,5 |
| 12 | Burza (pioruny) | **24,8** | 3 | 138 | 450 | 157 | **18,1** (max 107) | 6,1 | **13,2** |
| 13 | Zamieć | 59,8 | 31 | 21 | 40 | 6 | 7,0 | 5,8 | 1,6 |
| 14 | UFO | 59,0 | 24 | 23 | 52 | 15 | 7,0 | 5,8 | 3,6 |
| 15 | Noc Zombie ⚠ (okno zeszło w tle w trakcie) | 29,1 | 10 | 69 | 109 | 275 | 9,4 | 1,8 | 2,1 |
| 16 | Ognisty Tornado ⚠ | 6,1 | 1,5 | 497 | 660 | 161 | 14,2 | — | **17,4** |
| 17 | Meteorytowe Tsunami ⚠ | 6,1 | 0,5 | 860 | **1976** | 135 | 13,5 | — | 3,5 |
| 18 | Mega Atomówka ⚠ | 13,5 | 2 | 77 | 613 | 330 | 10,6 | — | 1,7 |
| 19 | Superburza ⚠ | 5,6 | 1,2 | 476 | 816 | 142 | 14,7 | — | 4,4 |
| 20 | Czołg taranuje domy ⚠ | 14,2 | 5 | 89 | 229 | 204 | 9,0 | — | 4,0 |
| 21 | Mapa FACTORY + 30 dummies ⚠ | 15,0 | 14 | 68 | 72 | — | 5,8 | — | 1,4 |
| 22 | Mapa PORT + 30 dummies ⚠ | 15,0 | 13 | 69 | 81 | — | 5,8 | — | 1,0 |
| 23 | Slow motion (Z, 0,3) + zabij wszystkich ⚠ | 14,3 | 4 | 74 | 284 | — | 7,1 | — | 1,5 |
| 24 | Spokój na końcu (po wszystkim) ⚠ | 15,0 | 12,5 | 73 | 84 | — | 9,3 | — | 1,5 |

Przy ⚠ wiarygodne są tylko czasy CPU renderu, krok fizyki klienta i max ms (nagłe zacięcia widać mimo limitu 15 FPS).

## Wyniki: serwer (ważne przez cały test)

| # | Scenariusz | Heartbeat Hz | prędkość symulacji | krok fizyki ms (max) | praca Lua ms | max klatka ms | kontakty (max) |
|---|---|---|---|---|---|---|---|
| 1 | Menu | 60,0 | 1,00x | 0,9 (1,4) | 0,7 | 26 | 11 |
| 2 | Arena, bez akcji | 60,0 | 1,00x | 2,2 (3,1) | 1,3 | 37 | 852 |
| 3 | 30 dummies | 60,0 | 1,00x | 2,9 (3,6) | 1,4 | 39 | 1 229 |
| 4 | Bójka | 59,1 | 1,00x | 3,8 (5,0) | 1,8 | 54 | 2 368 |
| 5 | Zabij wszystkich | 59,4 | 1,00x | 2,1 (4,2) | 1,1 | **92** | 3 187 |
| 6 | Tornado | **28,1** | 0,88x | **29,3** (64) | 7,4 | 171 | 39 941 |
| 7 | Tsunami | 35,5 | **0,78x** | 14,3 (42) | **19,3** | **666** | 38 367 |
| 8 | Meteory | 42,2 | 0,96x | 15,5 (48) | 4,6 | 198 | 40 393 |
| 9 | Atomówka | 52,2 | 0,95x | 7,1 (48) | 3,7 | 333 | 40 162 |
| 10 | Trzęsienie ziemi | 32,4 | 0,89x | **28,6** (61) | 5,6 | 161 | **64 540** |
| 11 | Wulkan | 53,3 | 0,99x | 8,0 (31) | 2,3 | 155 | 57 841 |
| 12 | Burza | **24,8** | **0,57x** | **29,9** (71) | 13,0 | 277 | 59 383 |
| 13 | Zamieć | 59,8 | 1,00x | 2,7 (7,1) | 1,5 | 40 | 3 079 |
| 14 | UFO | 59,0 | 1,00x | 4,1 (6,8) | 1,8 | 70 | 23 693 |
| 15 | Noc Zombie | 59,5 | 1,00x | 3,2 (6,0) | 1,6 | 66 | 857 |
| 16 | Ognisty Tornado | **24,3** | 0,76x | **34,7** (68) | 13,1 | 253 | 42 346 |
| 17 | Meteorytowe Tsunami | **24,3** | **0,61x** | 24,6 (49) | **53,7** | **1 069** | 40 307 |
| 18 | Mega Atomówka | 54,0 | 0,96x | 6,1 (41) | 2,9 | 486 | 34 362 |
| 19 | Superburza | **22,2** | **0,49x** | 27,9 (67) | 18,1 | 319 | 53 654 |
| 20 | Czołg taranuje domy | 56,5 | 0,99x | 4,2 (8,4) | 2,3 | 134 | 12 379 |
| 21 | Mapa FACTORY + 30 dummies | 60,0 | 1,00x | 2,2 (3,1) | 2,3 | 43 | 710 |
| 22 | Mapa PORT + 30 dummies | 60,0 | 1,00x | 2,1 (2,5) | 1,1 | 43 | 688 |
| 23 | Slow motion + zabij wszystkich | 57,2 | 0,99x | 4,2 (10,6) | 1,3 | 164 | 4 315 |
| 24 | Spokój na końcu | 60,0 | 1,00x | 3,1 (3,6) | 1,4 | 38 | 1 456 |

## Wnioski

1. **Zwykła rozgrywka jest zdrowa.** Menu, arena, 30 dummies, bójka, FACTORY, PORT, czołg i slow motion trzymają 57–60 Hz na serwerze i 1,00x prędkości symulacji. Klient (przed zejściem w tło) ma 60 FPS z zapasem: render CPU 5–7 ms, GPU 5–6 ms z budżetu 16,7 ms. Wyjątek to bójka: skoki CPU renderu do 34 ms (6 zacięć w 20 s).
2. **Katastrofy to jedyny poważny problem.** Najgorsze są: Superburza (0,49x, 22 Hz), Burza (0,57x, 25 Hz), Meteorytowe Tsunami (0,61x, zacięcie 1,1 s na serwerze i 2 s na kliencie), Ognisty Tornado (0,76x, 24 Hz), Tsunami (0,78x, zacięcie 0,7 s), Tornado i Trzęsienie ziemi (~30 Hz). Zamieć, UFO i Noc Zombie (serwer) nie szkodzą.
3. **Główny koszt to fizyka gruzu, nie grafika.** W złych katastrofach kontakty skaczą z ~1 tys. do **40–65 tys.**, a krok fizyki serwera z 2 ms do **28–35 ms** (budżet 16,7 ms). GPU klienta prawie się nie zmienia (5–6 ms). Wszystkie te katastrofy rozbijają mapę przez `Map.blast` / `Map.flip` / `Map.sweep`. Gruz nie zderza się sam ze sobą (grupa „Debris”, limit 250 sztuk), więc kontakty najpewniej powstają między luźnymi kostkami a wokselową mapą areny (~45 tys. prymitywów). To hipoteza, nie zmierzona przyczyna.
4. **Tsunami i Meteorytowe Tsunami mają drugi problem: Lua.** Praca w Heartbeat wynosi 19 ms i **54 ms** (normalnie 1–2 ms). Podejrzany jest `Map.sweep` wywoływany co 0,2 s na całej szerokości fali (`server/Disasters.luau` ~linia 200) i to on daje zacięcia 0,7–1,1 s.
5. **Burza i Ognisty Tornado obciążają też klienta.** Krok fizyki klienta to 13–17 ms (normalnie 1–2 ms), a CPU renderu skacze do 107 ms. Klient symuluje część gruzu i ciał.
6. **Brak kumulacji.** Po całej baterii testów serwer wraca do 60 Hz i 1,00x. Krok fizyki 3,1 ms przy 2,2 ms na starcie, kontakty 1,5 tys. Ogień po Ognistym Tornadzie zgasł (zostało 1 `Fire`). Pamięć procesu Studio urosła z 5,1 do 6,1 GB w trakcie i spadła do 5,6 GB. To pamięć całego Studio (edytor + oba DataModele), więc nie mierzy samej gry.
7. **Pojedyncze zacięcia ~90 ms** przy „zabij wszystkich” i 134–164 ms przy czołgu i slow motion. To pewnie jednorazowe skoki przy masowej zmianie stanu (ragdolle, poof ciał, rozbijanie domów). Do sprawdzenia w MicroProfilerze.

## Ograniczenia

- Play Solo w Studio: klient i serwer dzielą jeden proces i CPU, więc ciężka fizyka serwera obniża też FPS klienta. Na żywym serwerze klient tego nie odczuje bezpośrednio, ale odczuje „slow motion” (prędkość symulacji < 1) i opóźnienia.
- Jeden gracz, jeden komputer (PC), maksymalna jakość grafiki. Nie testowano telefonu ani trybu wydajności (PerfMode).
- FPS klienta dla scenariuszy 15–24 jest nieważny (okno w tle). Żeby je uzupełnić, trzeba powtórzyć pomiar z oknem Studio na pierwszym planie.
- Noc Zombie trwa 44 s, a zmierzono 27 s.

---

## Optymalizacja katastrof (ten sam dzień)

### Co naprawdę lagowało (zmierzone, nie zgadnięte)

Ablacje na Tornadzie z 30 dummies (krok fizyki serwera):

| Wariant | krok ms | Hz |
|---|---|---|
| normalnie | 29,3 | 29 |
| bez dummies | 4,4 | 59 |
| tylko rzucanie ciałami, bez `harm` | 9,2 | 54 |
| `harm` bez obrażeń (bez zgonów) | 13,0 | 50 |
| bez kolizji dummy z dummy | 24,8 | 29 |
| bez gruzu | 26,5 | 30 |

1. **Pętla zgonów i odrodzeń.** Martwy dummy od razu dostawał następcę 14–30 studów za graczem, a każda katastrofa krąży wokół gracza. Nowy dummy wpadał w nią, ginął (obrażenia x5) i wołał kolejnego. Ten ciągły spawn, poof i usuwanie modeli to około połowy kosztu.
2. **Ragdolle leżące na gruzie.** Trzęsienie (i inne) szarpie każde ciało w zasięgu co 0,4 s. Każde szarpnięcie budziło cały stos kostek pod ciałem. Przy tej samej liczbie kostek (~290) krok fizyki spadł z 33,2 do 11,6 ms, gdy kostki przestały kolidować z ciałami.

### Zmiany (`src/server/init.server.luau`)

- `RESPAWN.run`: w trakcie katastrofy (`Map.holds > 0`) następca czeka do jej końca, a potem pojawia się w losowym momencie w ciągu 4 s (nie wszystkie w jednej klatce).
- Nowa grupa kolizji **„Dummy”** dla żywych dummies (jak „Default”). Gruz („Debris”) nie zderza się z „Dummy” ani z „Corpse”, ale dalej leży na podłodze i odbija się od graczy. `setGroup` zamienia „Default” na „Dummy” albo „Corpse”, a `spawnDummy` ustawia grupę od razu. „CarDriver” nie koliduje z „Dummy”, tak samo jak wcześniej z dummies.

Sprawdzone i **odrzucone**, bo pomiar nie pokazał stałej poprawy: limit tempa tworzenia gruzu, skrót w `Map.shatter` (bez dzielenia bloku cegła po cegle) oraz zmiana `SetNetworkOwner` co tick (w benchmarku nic nie kosztowała).

### Wyniki po zmianach (Studio na pierwszym planie, 30 dummies, po 1 przebiegu)

| Katastrofa | serwer Hz przed → po | tempo fizyki przed → po | krok fizyki ms przed → po | FPS klienta po |
|---|---|---|---|---|
| Tornado | 28,1 → **54,9** | 0,88x → 1,00x | 29,3 → 7,9 | 54,9 |
| Tsunami | 35,5 → 33,7–44,0 (3 przebiegi) | 0,78x → 0,77–0,85x | 14,3 → 7–13 | 34–44 |
| Meteory | 42,2 → 48,7 | 0,96x → 0,99x | 15,5 → 10,3 | 48,7 |
| Atomówka | 52,2 → 54,7 | 0,95x → 0,97x | 7,1 → 4,6 | 54,6 |
| Trzęsienie ziemi | 32,4 → 38,8 | 0,89x → **0,97x** | 28,6 → 21,3 | 38,8 |
| Wulkan | 53,3 → 55,6 | 0,99x → 1,00x | 8,0 → 5,2 | 55,6 |
| Burza | 24,8 → **50,1** | 0,57x → **1,00x** | 29,9 → 7,6 | 50,1 |
| Zamieć | 59,8 → 59,8 | 1,00x | 2,7 → 2,0 | 59,8 |
| UFO | 59,0 → 59,0 | 1,00x | 4,1 → 4,8 | 59,1 |
| Noc Zombie | 59,5 → 60,0 | 1,00x | 3,2 → 2,7 | **60,0** (wcześniejsze 29 to był artefakt okna w tle) |
| Ognisty Tornado | 24,3 → **53,3** | 0,76x → **1,00x** | 34,7 → 5,8 | 53,3 |
| Meteorytowe Tsunami | 24,3 → 35,3 | 0,61x → 0,80x | 24,6 → 16,0 | 35,3 |
| Mega Atomówka | 54,0 → 56,4 | 0,96x → 0,98x | 6,1 → 2,8 | 56,4 |
| Superburza | 22,2 → **41,6** | 0,49x → **0,98x** | 27,9 → 15,5 | 41,6 |

Efekt „slow motion” (tempo < 0,9x) zniknął wszędzie poza Tsunami i Meteorytowym Tsunami.

### Co zostało

- ~~Tsunami i Meteorytowe Tsunami~~: naprawione, patrz niżej.
- **Trzęsienie ziemi** nadal ~39 Hz w ostatnim przebiegu (w innych 47–57 Hz): fizyka gruzu na podłodze.
- Każdy wynik to 1 przebieg losowej katastrofy, rozrzut sięga ±10 Hz. Studio Play Solo, 1 gracz, PC.

## Tsunami (ten sam dzień, `src/server/Map.luau`)

### Przyczyna (zmierzona liczniki w `Map.sweep`)

Fala woła `Map.sweep` co 0,2 s (~50 razy na falę). Na świeżej arenie jedna fala wybijała **17 385 cegieł** (~370 na wywołanie). Każda była odkotwiczona, replikowana do klienta i po chwili usuwana przez limit `MAX_DEBRIS`, bo kolejne wywołanie dorzucało następne. Do tego `shatter` dzielił każdy budynek na kawałki, klonował i łączył (`pair`) te, które zostają, choć następne wywołanie 0,2 s później i tak je ścinało.

### Zmiany

1. `SWEEP_FLYING = 40`: jedno wywołanie rzuca najwyżej 40 cegieł (`shatter` z `flyCap`, `knock` z `flyLeft`). Reszta znika od razu, zamiast lecieć i być sprzątana.
2. „Połknięcie” (`swallow`): mały blok (promień ≤ 6 studów) w całości w szerokości i wysokości fali idzie w całości. Nie jest dzielony, klonowany ani łączony. Z niego leci kilka losowych cegieł.

### Wyniki (świeża arena, ten sam kierunek fali, 35 dummies, 18 s)

| Wersja | Serwer Hz | Tempo | Klatki > 100 ms | Czas `Map.sweep` na falę | Wybite cegły |
|---|---|---|---|---|---|
| Przed | 43,9 | 0,89x | 20 | 2 775 ms | 17 385 |
| Limit 40 cegieł | 52,1–53,6 | 0,98x | — | 1 486–1 693 ms | — |
| + połknięcie (2 przebiegi) | **55,9 / 57,2** | **0,99x** | **4 / 2** | **864 / 837 ms** | 7 432 / 7 373 |

W `shatter` tworzenie kawałków spadło z 460 do 171–178 ms na falę, a łączenie z 339 do 27–34 ms. Klient: 55,9 i 57,2 FPS. Meteorytowe Tsunami (arena już zniszczona przez poprzednią falę, więc tylko kontrolnie): 50 Hz, 0,99x, brak błędów w konsoli. Spychacz (`server/MegaDozer`) używa tego samego `Map.sweep`; nie testowany osobno.
