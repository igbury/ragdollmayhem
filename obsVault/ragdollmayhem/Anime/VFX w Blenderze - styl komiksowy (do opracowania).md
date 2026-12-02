---
title: "VFX w Blenderze - styl komiksowy (do opracowania)"
type: plan
project: Ragdoll Mayhem
created: 2026-12-01
status: biblioteka v1 zrobiona i sprawdzona renderami (2026-12-01), dalsze punkty do zrobienia
tags:
  - vfx
  - blender
  - komiks
  - do-zrobienia
---

# VFX w Blenderze w stylu komiksowym: do opracowania

> [!todo] Zadanie od Agora (2026-12-01)
> Trzeba poświęcić dużo czasu, żeby opracować, jak tworzyć VFX w Blenderze w pasującym stylu (tym razem **komiksowym**, styl Ragdoll Mayhem), i ogólnie jak sprawić, żeby Claude był w stanie takie rzeczy w Blenderze tworzyć. Agor zlecił to po obejrzeniu podglądu v2 finishera [[Finisher - deszcz mieczy - analiza referencji]].

## Skąd to zadanie

W podglądzie v2 z Blendera był sam ruch i kamera. Wszystkie efekty (impact frame'y, rozbita szyba, sepia, kurz, iskry, smugi) odłożyliśmy do gry, więc film wyglądał płasko i „nic się nie działo”. Żeby podgląd był epicki i dało się go ocenić, efekty muszą powstawać już w Blenderze, w tym samym komiksowym stylu co gra.

## Co trzeba opracować

1. **Wygląd bazowy:** toon shading (cień na 2–3 progi), czarne kontury (odwrócona powłoka działa, sprawdzić też Line Art lub Freestyle), paleta kolor + czerń.
2. **Biblioteka efektów jako kod:** skrypt Pythona z gotowymi efektami (fala-pierścień, iskry, kurz, gruz, smugi prędkości, błysk, rozbłysk trafienia, ślad cięcia, dym komiksowy), każdy z parametrami czasu, skali i koloru. Podglądy finisherów korzystają z niej, zamiast budować efekty od zera.
3. **Impact frame'y i przejścia w Blenderze:** czarno-białe sylwetki z odwracaniem, białe i sepiowe klatki, szkic konturowy, rozbita szyba. Do sprawdzenia: compositor, osobne warstwy renderu, materiały przełączane kluczami.
4. **Ruch kamery dający ciężar:** wstrząsy, szarpnięcia zoomu, zatrzymanie akcji na kilka klatek (hit-stop), przerzuty kamery. Gotowe funkcje do wywołania na znaczniku trafienia.
5. **Scena-galeria do testów:** każdy efekt osobno na tle, renderowany przez `look` i porównywany z referencjami (zasady z [[VFX - jak robic efekty zeby pasowaly]]).
6. **Przejście do Roblox:** przy każdym efekcie zapisać, jak zrobi go gra (części, ViewportFrame, Beam, ParticleEmitter, tekstury), żeby podgląd nie obiecywał rzeczy, których Roblox nie pokaże.
7. **Utrwalenie wiedzy:** zasady i przepisy w tym vaulcie, a powtarzalny sposób pracy jako skill w `.claude/skills/`, żeby każda następna sesja umiała to od razu.

## Biblioteka v1: `assets/vfx/comic_fx.py` (zrobione 2026-12-01)

Moduł Pythona do Blendera 5.x (EEVEE). Każdy efekt powstaje z kodu, jak cała scena. Próbna galeria: `exec(open(".../assets/vfx/comic_fx.py").read(), {"__name__": "__main__"})` buduje osobną scenę `FXG` z każdym efektem i każdym wyglądem klatki (klatki 1–75). Wszystko poniżej sprawdzone renderem `look`.

### Wyglądy klatki (impact frame'y i przejścia)

Każdy materiał dostaje na wyjściu grupę `ComicLook` (`comicify_all(scene)`), która czyta właściwości sceny `fx_*`. Przełącza się je kluczami (`key_fx`), co klatkę, bez kompozytora.

| Właściwość | Co robi |
|---|---|
| `fx_thresh` | progowanie czarno-białe: świecące jasne, reszta czarna (scenografia tnie wyżej niż bohaterowie, żeby ziemia nie szumiała) |
| `fx_neg` | negatyw kolorowy, posteryzowany do 3 poziomów, nasycony |
| `fx_sil` | bohaterowie jako czarna sylwetka na białym (z `fx_inv`: biała na czarnym) |
| `fx_void` | czarna pustka: wszystko poza bohaterami czarne, bohater oświetlony |
| `fx_sketch` | szkic: papier i same kontury |
| `fx_flash` | biel (z `fx_inv`: czerń) |
| `fx_inv`, `fx_sepia`, `fx_level` | odwrócenie, paleta krem i brąz, próg |

- Bohater: `mat["fx_hero"] = 1` (postacie, kolos). Kontury: `mat["fx_ink"] = 1`. Bohaterowie mają **własny** materiał konturu, bo w sylwetce kontur scenografii znika, a bohatera nie.
- `impact_series(scene, t, [(klatki, wygląd), ...])`: cała seria kart **w pełnych klatkach** (liczenie w sekundach zaokrąglało dwie karty na jedną klatkę). `key_fx(..., fade=True)`: płynne przejście do następnego klucza (biel gasnąca przez 5–7 klatek).
- `clear_fx(scene)` przed ponownym kluczowaniem.

### Efekty

| Funkcja | Co to jest |
|---|---|
| `speed_lines` | linie mangowe przy kamerze: promieniste albo równoległe, przerysowane co 2 klatki |
| `impact_star` | kolczasta gwiazda trafienia; z `spikes=4, inner=(0.12, 0.16)` czteroramienna gwiazdka |
| `dust_puff` | komiksowy obłok: kule w dwóch tonach z konturem |
| `spark_burst` | iskry jako jeden obiekt, rozlatują się przez skalę |
| `shock_ring` | fala-pierścień z czarną krawędzią |
| `spike_crown` | korona kolców wokół uderzenia, na 1–3 klatki, za każdym razem inna paleta |
| `slash_arc` | cięcie-półksiężyc: biały środek, kolorowy brzeg, otwiera się w 2 klatki i gaśnie |
| `screen_card` | pełnoekranowa karta koloru, opcjonalnie z rastrem kropek |
| `step_keys` | animacja skokowa „na dwójki” (jak duże efekty w refkach) |
| `toon_material`, `flat_material`, `add_outline` | dwa płaskie tony, płaski kolor bez światła, kontur odwróconą powłoką |

Siatki efektów są współdzielone (po 4 warianty na rodzaj), więc setki obłoków nie ważą dużo.

### Użycie w finisherze

`sword_rain.py` (sekcja „Comic effects and frame looks”): obłoki, iskry i gwiazdki przy mieczach wbijających się koło manekina, półksiężyce na każdym trafieniu, korony kolców przy trafieniach i przy kolosie, linie przy wskazaniu, wbiciu kolosa i zjeździe wzdłuż ostrza, karta z rastrem, gwiazdki przy klejnocie. Serie impactów według gramatyki z [[Referencje VFX Roblox - 3 TikToki (2026-12-01)]]: przy T/Y, przy szybie, na trafieniach (kolor między seriami, żeby kopnięcia kamery było widać), szkic kopuły, plansza w bieli na czerni, sepia, wbicie kolosa, złote wybielenie i odsłonięcie skutku.

## Biblioteka v2: `assets/vfx/anime_fx.py`, styl battlegrounds (2026-12-02)

Agor wskazał wzór „dokładnie tak”: [[VFX w stylu battlegrounds - refka Haymaker (2026-12-02)]]. Druga biblioteka odtwarza ten styl, a `comic_fx.py` zostaje dla kart (wyglądów klatki).

**Jak to jest zbudowane**
- Każdy efekt to wstęga z UV: u wzdłuż, v w poprzek. Materiał rysuje pasy w poprzek: biały rdzeń, złoto, pomarańcz i cienki czarny brzeg.
- Obiekt ma właściwości `afx_reveal` / `afx_erase` (rysowanie i znikanie wzdłuż wstęgi), `afx_dissolve` (rozpad szumem, od brzegów), `afx_glow`, `afx_alpha` i `afx_burn` (linie na ziemi przechodzą w bruzdę). Wszystkie są kluczowane w czasie.
- Przezroczystość: mieszanie z Transparent BSDF, tryb Blended.
- Poświata: Glare typu Bloom w kompozytorze. W Blenderze 5.3 to `scene.compositing_node_group` z wejściem `Type = "Bloom"`.

**Elementy**

| Funkcja | Co to jest |
|---|---|
| `swirl` | wir z sierpów |
| `shards` | czarne odłamki |
| `dome` | kopuła z jasnym brzegiem |
| `ground_lines` | linie energii na ziemi |
| `wave` | chromowa fala |
| `halfrings` | pół-pierścienie z ciemnym bliźniakiem |
| `fountains` | łuki z ciemnymi bliźniakami |
| `smoke` | płaski, dwuszary dym |
| `dots` | kropki i gwiazdki |
| `impact_card` | impact frame z rastrem i rombem |
| `aura` | pionowe sierpy wokół postaci |
| `bloom` | poświata w kompozytorze |

`keep_colour()` przepuszcza efekty obok złotej tonacji kart.

**Zasady i ograniczenia**
- `comic_fx.comicify()` owija tylko kolor efektu (węzeł Mix oznaczony `fx_alpha`), więc w kartach efekt zachowuje kształt.
- **Próg poświaty powyżej emisji świata.** `bloom()` ma domyślnie próg 2,6, a rdzenie efektów świecą z mocą 3,5. Przy progu 0,95 setki portali (emisja do 2,2) dały brązową mgłę na całym nocnym niebie. Ciemne tło sprawdzać liczbowo (np. 10. percentyl jasności nieba).
- **`ground_lines` leżą na `z=0.2`** nad punktem docelowym. Posadzka placu jest na 0,11–0,12 studa, więc niżej linie chowają się pod płytami.
- **Płaskie efekty przy ziemi giną przy kamerze tuż nad ziemią.** Kamera musi być trochę wyżej albo wiry trzeba przechylić do obiektywu (`tilt`) i dodać pionowe.
- Złoto z mocą emisji powyżej ok. 1,2 przepala się do żółtobiałego (widok Standard). Tylko rdzeń ma być biały, kolor zostaje przy mocy ok. 1.

### Dodatki v7 (2026-12-02): ładowanie, cięcia, implozja, karty z gwiazdami

Zrobione z [[Refki VFX - domena ognia i czerwona kula (2026-12-02)]]. **Agor o v7: „zajebiście, jest bardzo duża poprawa”.** To jest teraz potwierdzony styl domu: tak budować efekty w kolejnych finisherach i w grze.

| Funkcja | Co robi | Jak zbudowane |
|---|---|---|
| `gather` | ładowanie mocy | Szare wstęgi wiatru (`mat_wisp`, alfa 0,5) wkręcają się DO środka, złote drobiny lecą do piersi, biały rdzeń rośnie i migocze. Na końcu błysk gwiazdki na 2 klatki. Pusty obiekt z COPY_LOCATION na części postaci. |
| `wipe` | cięcie przez efekt | 4 klatki wokół cięcia: smugi wpadają na stare ujęcie (fc-2), kremowa karta ze złotymi smugami (fc-1), czarna karta z kremowymi smugami (fc), smugi schodzą z nowego ujęcia (fc+1). Kąt smug = kierunek ruchu, w każdym cięciu inny. |
| `black_burst` | czarny kolczasty wybuch | Billboard, kolce (`spiky_mesh`) przetasowane i rosnące co klatkę przez 3 klatki, ze złotymi i karmazynowymi cięciami. W kolorze na ujęciu, nie na karcie. |
| `ring_draw` | okrąg rysowany na ziemi | Wstęga-pierścień (`ring_mesh`) odsłaniana `afx_reveal` od kąta startu, z gwiazdką na czele. Rozbłysk (`flare_at`), potem kurczy się do środka w 4 klatki. |
| `converge` | implozja | Złote drobiny i czarne kropki wciągane do punktu w 4 klatki. |
| `ground_lines(implode_at=…)` | linie, które się zwijają | Zamiast wypalania w bruzdę: rozbłysk i `afx_erase` w 4 klatki, razem z okręgiem. |
| `star_card` | karty z gwiazdami | Karty na kamerze z poszarpanymi gwiazdkami czterokątnymi (`star4_mesh`: ciało `|cos|^3,2`, inaczej gwiazdy za chude). Sekwencja: biała z czarnymi (2 kl.), czarna z białymi (1), biała ze złotymi (2), same drobinki (1). Co klatkę przetasowane, na końcu gasną. |
| `pillar` | słup światła | Pasek z LOCKED_TRACK do kamery (oś Z zablokowana). Rośnie w 5 klatek, migocze, od `t_thin` cienieje do 3% szerokości, potem znika od dołu w górę. |
| `mat_accent` | akcent koloru | Wstęga karmazyn → fiolet z czarnym brzegiem. 1–2 wstęgi na wir, nigdy więcej: to przyprawa, nie kolor przewodni. |

Wspólne poprawki w bibliotece:
- **Poszarpane czoło wstęg:** próg odsłaniania i znikania porównuje `u` z dodanym szumem (skala 2×9, ±0,07), więc koniec wstęgi jest rwany, a nie prosty.
- **Efekty nie rzucają cieni** (`visible_shadow=False` w `_obj`). Rdzeń ładowania kładł cień na twarz postaci.
- **Karty na kamerze tuż za `clip_start`.** `_card_root` stawia korzeń 1,5 × `clip_start` przed kamerą i skaluje go o tę samą wartość. Dzieci układa się jak na odległości 1, więc wygląd się nie zmienia, ale nic ze sceny nie wejdzie przed kartę. W v7 przy karcie na 1 studzie rękojeść miecza lecącego przy obiektywie przebiła się przez cięcie.

Rytm kulminacji, który zadziałał (wbicie kolosa, klatki filmu):
1. Zawieszenie: okrąg rysuje się ok. 12 klatek, linie pełzną razem z nim.
2. Rozbłysk okręgu na 1–2 klatki.
3. Implozja: okrąg, linie i drobiny zwijają się do punktu w 4 klatki.
4. **3 puste klatki**: sam plac i ostrze, które tylko drga w dół.
5. Czarna klatka, biała klatka, karta z rastrem (3 klatki).
6. 6 klatek kart z gwiazdami.
7. Kolor: wiry z akcentem, fale, długi skutek, a na końcu słup, który cienieje do kreski.

Puste klatki działają dlatego, że wcześniej kadr był pełny. Cisza przed hukiem musi mieć z czym kontrastować.

## Co dalej

- **Po nauce z anime** ([[Impact frame'y w anime - kiedy i po co]]) brakuje w bibliotece narzędzi do dobrze umieszczonych impactów: karta z sylwetek w chwili zetknięcia (ten sam kadr, wybuch promienisty z punktu trafienia, linie w kierunku ciosu), „mrugnięcie” (1 czarna klatka przed wyzwoleniem), karta „sama kreska” na białym, zmiana tonacji całej sceny po kulminacji, długi tryb sylwetki z grozą, akcent 1 klatki w stałym rytmie (seria drobnych trafień), zatrzymanie akcji przed kontaktem.
- Postacie i świat w dwóch płaskich tonach (`toon_material`) zamiast obecnych materiałów: sprawdzić, czy pasuje do stylu gry.
- Płaskie, rysunkowe płomienie i wielkie wiry (refka 3) jako siatki z animacją na dwójki.
- ~~Słup energii~~ **zrobione w v7** (`pillar`); brakuje jeszcze pionowych smug i mgły u podstawy (refka 1).
- Plansza z nazwą (szeroko rozstawione litery, glitch na wyjściu), kiedy Agor zatwierdzi nazwę.
- Przeniesienie do Roblox: każdy wygląd klatki i efekt zapisać jako przepis dla gry (ViewportFrame, części, Beam, ParticleEmitter, tekstury).
- Skill w `.claude/skills/`, gdy biblioteka się ustabilizuje.

## Pomysły do sprawdzenia (niezweryfikowane)

- Toon: `Shader to RGB` → `ColorRamp` (Constant) w EEVEE.
- Kontury: modyfikator Line Art albo Grease Pencil (Blender 5.x) do kresek, smug i linii prędkości rysowanych kodem.
- Efekty jako płaskie siatki z teksturą lub maską i kluczami kształtu (anime-style mesh VFX), animowane progiem przezroczystości.
- Iskry, gruz i pierścienie przez Geometry Nodes albo instancje kluczowane z Pythona (tak jak teraz w `sword_rain.py`).
- Rastrowanie komiksowe (halftone) w shaderze albo w compositorze.

## Powiązane

- [[Finisher - deszcz mieczy - analiza referencji]]: pierwszy klient tej biblioteki.
- [[VFX - jak robic efekty zeby pasowaly]], [[Referencje anime - analiza 5 TikTokow]].
- `assets/finisher/sword_rain.py`: obecny sposób budowania sceny i efektów kodem.
