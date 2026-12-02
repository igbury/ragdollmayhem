---
title: "Animacja rzutu - kierunek anime"
aliases:
  - Rzut w stylu anime
  - Instrukcja animacji anime
  - Lucky Throw
type: instruction
project: Throw Lasso
created: 2026-11-13
updated: 2026-11-13
status: kierunek ustalony, szczegóły do omówienia
tags:
  - animacja
  - vfx
  - anime
  - instrukcja
  - throw-lasso
---

# Animacja rzutu: kierunek anime

> [!summary] Esencja
> Rzut lassem idzie w stronę anime, bo to teraz modne i dobrze się ogląda na TikToku. **Zwykłe rzuty** dostają coraz mocniejsze efekty anime w miarę siły rzutu. **Pełne animacje** są zarezerwowane dla **Lucky Throw**: rzadkiego rzutu (bazowo ok. 1%), który losuje jedną animację z puli. Każda animacja z puli jest inna, ma własny motyw i kolory nawiązujące do klimatu jakiegoś anime i jest dopieszczona tak, żeby dało się ją nagrać i promować nią grę. Przepis wzięty z analizy pięciu TikToków: [[Referencje anime - analiza 5 TikTokow]].

## Decyzje Agora (2026-11-13)

| Temat | Decyzja | Status |
|---|---|---|
| Kiedy oprawa anime | coś pomiędzy: zwykłe rzuty dostają efekty rosnące z siłą, pełne animacje tylko przy Lucky Throw | ustalone |
| Lucky Throw | przy każdym rzucie bazowo ~1% szansy, potem losowanie animacji z puli, każda ma swoją szansę | **do przedyskutowania** (liczby i zasady) |
| Kolory | różne w każdej animacji. Każda animacja to nawiązanie do innego anime (przykład Agora: oddech płomienia z Demon Slayera) | ustalone, patrz „Prawa autorskie” |
| Jakość | animacje mają być dopieszczone, bo będą nagrywane na TikToka i promować grę | ustalone |
| Błyski | bez ograniczeń albo z minimalnymi. Ostrzeżenie o błyskach w opisie gry, jak w innych grach | ustalone |
| Emocje | poza i kamera gracza, napisy i nazwy. Reszta do ustalenia przy nowych animacjach podstawowego rzutu | **do omówienia** (przypomnieć Agorowi) |

## Poziomy oprawy

> [!note] Liczby i progi do ustalenia z Agorem
> Poniżej jest proponowany podział. Rośnie z intensywnością rzutu, którą już mamy (`ThrowSequence`, pierwiastek z odległości przez długość wąwozu, od 0,2 do 1).

| Poziom | Kiedy | Co dochodzi do obecnego rzutu |
|---|---|---|
| **1. Zwykły** | słaby rzut, blisko | linie prędkości przy wypuszczeniu, mocniejsza smuga lassa, krótki błysk |
| **2. Mocny** | średnia intensywność | **jeden krótki impact frame przy wypuszczeniu** (czarna klatka → sylwetka czarno-biała → kolor, razem ~0,1 s), krótka pauza w zamachu przed puszczeniem, linie prędkości za lassem w locie |
| **3. Bardzo mocny** | daleki rzut, nowy biom | + przechylona kamera przy zamachu, impact frame także przy złapaniu, kształty 2D (gwiazdki, kolce) przy lądowaniu, mocniejsze zwolnienie |
| **Lucky Throw** | ~1% rzutów (do ustalenia) | **pełna animacja z puli** (4–10 s), z przyciskiem pominięcia; zastępuje cały rzut |

## Lucky Throw (pomysł Agora, do przedyskutowania)

- Przy każdym rzucie jest szansa na Lucky Throw, bazowo około 1%.
- Gdy wypadnie, losujemy jedną animację z puli. Każda animacja ma swoją wagę (rzadsze są bardziej efektowne).
- Każda animacja jest inna: własny motyw, kolory, kształty i dźwięki, jako nawiązanie do klimatu jakiegoś anime.

**Do ustalenia razem:**
- Czy Lucky Throw daje coś w grze (większa moc, szczęście, gwarantowana rzadkość), czy jest tylko efektem?
- Czy szansę podnosi lasso, poziom krowy, szczęście? Czy jest „pity” (gwarancja po N rzutach bez Lucky Throw)?
- Czy gracz widzi nazwę animacji na ekranie? Czy jest kolekcja zobaczonych animacji (np. strona w Indeksie)?
- Czy inni gracze widzą czyjś Lucky Throw (ogłoszenie na serwerze)?
- Ile animacji na start i jakie motywy?

**Technicznie (gdy ruszymy):** losuje serwer (żeby nie dało się oszukać) i odsyła w wyniku rzutu nazwę animacji. Klient ją odtwarza. W Admin Panelu dochodzi „następny rzut = Lucky Throw <nazwa>”, żeby nagrywać konkretne animacje na TikToka.

## Budowa animacji (przepis z referencji)

Każda pełna animacja ma te fazy. Czasy to przybliżenia z v5, najbardziej dopracowanej referencji.

| Faza | Czas | Co robić |
|---|---|---|
| Wejście | 0,2–0,3 s | z czerni albo z białego błysku, cięcie na zbliżenie |
| Ładowanie | 0,8–1,5 s | niski kąt, prześwietlenie, kolor przewodni zaczyna świecić (u nas lasso), powolny obrót albo najazd kamery, łuki i wiatr wokół postaci |
| Wypuszczenie | 0,1–0,2 s | **impact frame**, potem cięcie na ujęcie przez ramię albo za lassem |
| Lot | 0,5–1,5 s | kamera za lassem, linie prędkości z punktu zbiegu, ślad, drobne akcenty co ~0,15 s (błysk, pierścień, kolce) |
| Trafienie | 0,3–0,5 s | dłuższa seria impact frame'ów ze **zmianą palet** (v5: ~12 klatek), białe koło na czerni jako przejście |
| Wybuch / skutek | 1–3 s | wielki kształt w kolorze przewodnim, kolce wyskakujące co 0,2–0,5 s, plan z daleka dla skali, wstrząs |
| Wyjście | 0,5–1 s | zatrzymanie na pozie albo zgaśnięcie do czerni, napis z nazwą |

![[v5 - ladowanie od dolu (0.3-1.4).jpg]]
![[v5 - impact frame przy wypuszczeniu (2.37-2.60).jpg]]
![[v5 - lot za pociskiem i linie predkosci (2.5-3.6).jpg]]
![[v5 - paleta kolorow przy trafieniu (3.60-4.07).jpg]]
![[v5 - wybuch i kolce (4.0-5.3).jpg]]


**Zasady rytmu:**
- Przeplatać długie zatrzymania (1,5–3,5 s zbliżenia, poza) z seriami cięć po 1–3 klatki. Bez zatrzymań szybkie rzeczy nie robią wrażenia.
- Większe uderzenie to dłuższa seria impact frame'ów i więcej zmian palet.
- Cięcia i impact frame'y kłaść na uderzenia w dźwięku (v2: co 0,3–0,5 s na rytm muzyki).
- Ważne rzeczy w środku kadru, bo nagranie będzie w pionie.

## Techniki w Roblox

> [!important] Zanim dodasz efekt
> Przeczytaj [[VFX - jak robic efekty zeby pasowaly]]: każdy efekt ma przyczynę, kierunek i motyw (u nas pętla, lina, węzeł), 2–4 warstwy z rolami i krótkie życie.

> [!tip] Wszystko budować z góry
> Kształty, modele i obrazy efektów tworzymy i wczytujemy przed rzutem (`ContentProvider:PreloadAsync` na modelach, jak przy modelach zwierząt i dźwiękach). Inaczej pierwsza animacja zatnie się albo pokaże puste klatki.

**Impact frame (czarna sylwetka na bieli i odwrotnie).** ScreenGui na cały ekran (`IgnoreGuiInset`) z ViewportFrame. Do środka trafia klon postaci gracza i lassa (przed klonowaniem `Archivable = true`), wszystkie części na czarno, bez tekstur. Kamera ViewportFrame ustawiona jak kamera gry. Kolor tła ViewportFrame to tło klatki, a `Ambient` i `LightColor` dają kolor sylwetki: czarna sylwetka na białym tle, a w następnej klatce odwrotnie. Klatki odwrócone i w fałszywych kolorach to ten sam ViewportFrame z innym tłem i `ImageColor3`. Każda klatka trwa ok. 1/30 s (przy 60 kl./s dwie klatki), ale zawsze co najmniej jedną wyrenderowaną klatkę.

![[v5 - impact frame przy strzale (1.43-1.70).jpg]]
![[v1 - finisher z impact frameami (8.5-10.0).jpg]]


**Odbarwienie i kolor przewodni.** `ColorCorrectionEffect` w `Lighting`: `Saturation` w dół (szare chwile jak w v3), `TintColor` w kolorze animacji, `Contrast` w górę. Na czas ruchu można zmienić świat (v2: noc i czerwień) i wrócić na skutki. Zawsze przywrócić ustawienia po animacji, także po pominięciu.

![[v3 - szare zwolnione uderzenie (20.3-21.7).jpg]]
![[v2 - skala filar i powrot do dnia (18.8-25.3).jpg]]


**Linie prędkości jak w mandze.** Bez wgrywania obrazów: kilkadziesiąt cienkich czarnych `Frame` w ScreenGui, obróconych wokół punktu zbiegu (środek albo miejsce lassa), w każdej klatce losowo zmieniają długość i przezroczystość. Poziome linie akcji (v3) to te same paski ułożone równolegle.

![[v3 - dash smear i uderzenie (2.1-4.0).jpg]]


**Płaskie kształty 2D** (kolce, korony, gwiazdki, półksiężyce, krzyże, koła, plamy tuszu). Modele z Blendera (patrz niżej) jako płaskie MeshParty ustawione przodem do kamery, animowane skalą, obrotem i przezroczystością. Albo obrazy w ScreenGui, jeśli Agor je wgra. Czarno-białe z obrysem dla stylu mangi (v4), kolorowe dla energii (v5).

![[v4 - aureola i symbole 2D (0.0-2.7).jpg]]
![[v4 - tuszowy impact i gasnacy wybuch (2.5-4.9).jpg]]
![[v5 - korona kolcow sylwetka (5.30-5.57).jpg]]


**Smugi ruchu.** `Trail` albo `Beam` z gradientem na lassie i dłoni, a przy mocnych ruchach model półksiężyca z Blendera, który rośnie i znika w 0,1–0,2 s.

**Specjalne tło** (v1). Na czas ładowania wielkiego ruchu: kamera w pustym miejscu poza mapą albo ściany z modeli wokół postaci, abstrakcyjne pasy światła w kolorze animacji, postać jako sylwetka.

![[v1 - przejscie do specjalnego tla (5.5-6.6).jpg]]
![[v1 - ladowanie z najazdem (6.2-7.8).jpg]]


**Kamera.** `Camera.CameraType = Scriptable`. Cięcia to natychmiastowa zmiana `CFrame`, a nie płynne przejście. Do dyspozycji:
- niski kąt przy ładowaniu;
- przez ramię przy wypuszczeniu;
- za lassem w locie;
- plan z bardzo daleka dla skali (postać maleńka, efekt ogromny);
- przechylenie (dutch) o 8–15° przez `CFrame.Angles(0, 0, roll)`;
- powolny najazd przy napięciu;
- kopnięcie FOV i wstrząs przy uderzeniu (już mamy).

Zwolnienie korzysta z obecnej skali czasu sekwencji.

![[v3 - plan z gory dla skali (8.2-10.3).jpg]]
![[v3 - dlugie zblizenie na twarz (13.3-16.9).jpg]]


**Napisy i nazwy.** Nazwa ruchu albo animacji na ekranie, w stylu gry (UiKit, Montserrat ExtraBold, czarny obrys), jak imię w v4. Przy Lucky Throw zawsze. Przy rzadkim złapaniu już mamy napis („LEGENDARY!”).

![[v4 - sylwetka z obrysem i napis (10.3-13.7).jpg]]


**Bez Neonu.** Zasada gry obowiązuje też efekty. Świecenie robimy kolorem, `LightEmission` w cząsteczkach i beamach, `ColorCorrectionEffect`. Jeśli przy jakiejś animacji będzie bez Neonu źle, pytamy Agora, zamiast łamać zasadę.

## Efekty z Blendera

Tak samo jak lassa i krowa:
1. Skrypt w `tools/blender/` buduje kształty kodem: płaskie kolce, korony, półksiężyce, pierścienie, krzyże, plamy, odłamki. Każda animacja ma swój zestaw, nazwy `<Animacja>_<Kształt>`.
2. Eksport do FBX w `assets/blender/`, Agor importuje w Studio (3D Importer), kod przenosi je do folderu tylko w Studio (np. `ReplicatedStorage.AnimeFx`), jak `LassoModels`.
3. Kod animuje je (skala, obrót, przezroczystość, kolor) według karty animacji.
4. Tekstury i arkusze klatek (flipbook do `ParticleEmitter`) Blender może wyrenderować, ale wgrywa je Agor. Nie wymyślamy ID.
5. Część wgranych meshy może się nie wczytać w kliencie gry (tak było z lassami). Każdy kształt sprawdzamy w Play i mamy zastępstwo.

## Dźwięk

Każda animacja ma własne dźwięki ([[Dzwieki - wlasne z ElevenLabs]]): ładowanie (pętla, narastanie), wypuszczenie, impact (krótki, mocny), lot (pętla), trafienie, wybuch, wyciszenie. Do Lucky Throw można dodać krótki motyw muzyczny (ElevenLabs Music). Impact frame'y i cięcia kładziemy na uderzenia dźwięku, a nie odwrotnie.

## Nagrywanie pod TikToka

- Admin Panel, strona RECORD: czysty ekran (H), ramka 9:16 (J), FOV, pora dnia. Dochodzi wymuszenie konkretnego Lucky Throw.
- Kompozycja pod pion: postać, lasso i wybuch w środkowej trzeciej części kadru.
- Nagrywać w 60 kl./s, bo impact frame'y trwają 1–2 klatki.
- Każda animacja powinna dać się nagrać w całości w 8–15 s z wejściem i wyjściem.

## Bezpieczeństwo i prawa

**Błyski.** Decyzja Agora: bez ograniczeń albo z minimalnymi. Do opisu gry (i ewentualnie krótko przy pierwszym wejściu) dodajemy ostrzeżenie o szybkich błyskach dla osób z padaczką fotogenną, jak robią inne gry. Minimalne: unikamy wielu czerwonych błysków na cały ekran pod rząd, bo są najbardziej ryzykowne.

**Prawa autorskie.** Nawiązujemy do klimatu anime, nie kopiujemy go. Roblox usuwa gry z cudzymi postaciami, nazwami i logo.
- **Wolno:** klimat i technika, np. ogniste smugi w kształcie fal i płomieni jak w oddechu płomienia.
- **Nie wolno:** nazwy z anime („Rengoku”, „Flame Breathing”, „Demon Slayer”), wygląd postaci, logo, cytaty i dźwięki z anime.

Każda animacja ma własną nazwę wymyśloną dla Throw Lasso.

## Jak robimy nową animację (lista kroków)

1. **Karta animacji w vaulcie** (szablon niżej): motyw, kolory, nawiązanie (tylko klimat), fazy z czasami.
2. **Storyboard:** tabela ujęć (czas, kamera, poza, efekt, dźwięk), zatwierdzona przez Agora.
3. **Pozy postaci:** klip póz w `assets/anim/<nazwa>.json` (skill roblox-animation, sprawdzenie `lint`, `fk`, `preview`), konwersja przez `tools/anim/spec_to_luau.py`. Gracz ma swój awatar, więc emocje dają poza i kamera.
4. **Kształty w Blenderze**, import przez Agora.
5. **Prompty dźwięków** do `docs/SOUND_PROMPTS.md`, Agor generuje i wgrywa.
6. **Kod:** moduł animacji odtwarzany przez sekwencję rzutu, wszystko przywracane po końcu i po pominięciu.
7. **Test w Play:** 60 kl./s, pierwsze odtworzenie bez zacięć, pominięcie działa, kamera wraca.
8. **Nagranie** przez Admin Panel, wpis w worklogu i w karcie.

### Szablon karty animacji

```markdown
# Lucky Throw - <Nazwa>
- Motyw / nawiązanie (tylko klimat): 
- Kolor przewodni i paleta impact frame'ów: 
- Szansa w puli: 
- Kształty z Blendera: 
- Dźwięki: 
| Czas | Ujęcie kamery | Poza | Efekt | Dźwięk |
|---|---|---|---|---|
```

## Przykład: STAR LOOP (2026-11-13, wersja 2)

Przykład na zasadach z tej notatki i z [[VFX - jak robic efekty zeby pasowaly]], a nie gotowy Lucky Throw. Pierwsza wersja (efekty z ramek UI) była według Agora „biedna i tandetna”. Wersja 2 bierze każdy efekt z lassa (pętla, lina, węzeł). Kod: `src/client/AnimeDemo.luau` (sekwencja) i `src/client/AnimeFx.luau` (kształty z Blendera, cząsteczki, światło: wspólne dla kolejnych animacji). Poza: `assets/anim/star_loop.json` → `StarLoopClip`. Uruchomienie: Admin Panel → THROW → **STAR LOOP DEMO** (stań przed pomarańczową krawędzią, przodem do wąwozu). Działa tylko na ekranie testującego.

| Czas | Faza | Co się dzieje i dlaczego |
|---|---|---|
| 0,00–0,25 | wejście | z czerni |
| 0,25–1,50 | ładowanie | 8 szybkich obrotów lassem (poza), niski przechylony kadr, świat ciemnieje i traci kolor; pętla świeci obrysem w kolorze lassa (Highlight); 3 łuki wiatru krążą w rytm obrotów; energia zbiega się do pętli; aura z ciała; pierścień przy stopach; przy każdym świście kurz spod nóg |
| 1,50 | wypuszczenie | impact frame z sylwetką (5 klatek), potem efekty na węźle: błysk, półksiężyc w kierunku rzutu (z czarnym obrysem), fala i kurz pod stopami, iskry kolor + czerń, krótkie światło |
| 1,50–1,95 | ujęcie przez ramię | lasso już leci, widać efekty wyrzutu |
| 1,95–2,85 | lot | kamera za lassem, linie prędkości jak w mandze, iskierki w śladzie |
| 2,85–3,05 | zaciśnięcie | pierścień zamyka się na pętli leżącej na ziemi (motyw: lasso się zaciska) |
| 3,05 | trafienie | w chwili zamknięcia: białe koło na czerni i 6 klatek zmieniających się palet |
| 3,05–4,55 | skutek | gwiazda (biała z czarnym obrysem), korona kolców w kolorze lassa, druga korona chwilę później, czarne odłamki, iskry, kurz, światło; napis **STAR LOOP!** |
| 4,55–4,90 | wyjście | do czerni, wszystko wraca |

![[star loop v2 1_charge.jpg]]
![[star loop v2 2_release.jpg]]
![[star loop v2 3_tighten.jpg]]
![[star loop v2 4_burst.jpg]]

**Czego nauczyły testy:**
- Efekt blisko kamery musi być mały. Półksiężyc w skali 7 na węźle zasłaniał pół ekranu, w skali 3,4 i wysunięty w przód czyta się dobrze.
- Na jasnej mapie biała fala z małą przezroczystością i jasny kurz w słońcu wybielają dół kadru. Fala ma przezroczystość 0,5, a kurz jest ciemniejszy, bardziej przezroczysty i jest go mniej.
- Czarna warstwa aury na tle nieba robi ciemną gwiazdę. Czerń zostawiamy tylko przy iskrach i odłamkach.
- Efekty wyrzutu nie mogą startować pod impact frame'ami, tylko zaraz po nich, i potrzebują ujęcia, w którym je widać.

**Uproszczenia:** dźwięki tymczasowo z istniejących; cząsteczki na wbudowanych teksturach Robloxa (później własne z Blendera); bez przycisku pominięcia i bez prawdziwego wyniku rzutu.

## STAR LOOP v2 (2026-11-13): cztery punkty

Agor: v1 to około 40% poziomu referencji. Zapytany wprost, Claude odpowiedział szczerze: to nie była okrojona wersja testowa, braki biorą się z narzędzi (tylko wbudowane tekstury), za rzadkiej animacji postaci, za małej liczby ujęć i za małej liczby rund poprawek; do 100% w pokazowych animacjach najlepszy jest układ mieszany (animację postaci robi człowiek w Moon Animatorze, Claude resztę). STAR LOOP v2 wprowadza cztery punkty. v1 (`AnimeDemo`) zostaje bez zmian.

| Punkt | Co zrobiono |
|---|---|
| 1. Własne tekstury | `tools/textures/build_anime_textures.py` → `assets/textures/*.png` (dym jako animacja klatkowa 4×4, smuga iskry, gwiazda, flara, półksiężyc, fala, plama tuszu, wiatr, odłamki 2×2). Białe i szare z przezroczystością, barwione w kodzie. `AnimeFx.TEXTURE_IDS` (puste do czasu wgrania przez Agora; do tego czasu wbudowane tekstury) i nowe rodzaje cząsteczek: `toonSmoke`, `streak`, `flare`, `ink`, `debris`, `slash`, `ring`, `wind` |
| 2. Gęsta animacja postaci | `tools/anim/build_star_loop_v2.py` → `assets/anim/star_loop_v2.json` → `StarLoopV2Clip`: 48 klatek kluczowych (było 16): zebranie się nisko, wyrzut ręki w górę, 7 obrotów, które narastają, zwinięcie z celowaniem drugą ręką i drżeniem, wybuchowy wyrzut z przestrzeleniem w wykrok, poza bohatera. Postać obniżana w kodzie tak, żeby najniższa stopa stała na ziemi |
| 3. Montaż | 12 ujęć (było 6): stopy, ręka od dołu, okrążenie, zbliżenie z celowaniem, profil przy wyrzucie, za lassem, z góry na zaciskającą się pętlę, impact, bliżej z falami, ujęcie z kierunku lądowania, poza bohatera |
| 4. Rundy | 2 rundy nagranie → rozbiór → poprawka. Runda 1: za dużo dymu, ujęcie dla skali w drzewie, pas liny w pozie, niewidoczna ręka w celowaniu, mała sylwetka. Runda 2: poprawione |

Uruchomienie: Admin Panel → THROW → **STAR LOOP V2**. Kod: `src/client/AnimeDemoV2.luau`.

![[star loop v2 - przebieg.jpg]]
![[tekstury.jpg]]

**Poprawka po uwadze Agora (ten sam dzień):** początek był „zbyt chaotyczny, za dużo ruchów, nie wiadomo, co robi postać”. Przyczyna: 28 klatek kluczowych na samo kręcenie (każda kołysała tułowiem i nogami) i szybkie cięcia na stopy i rękę, które zasłaniały akcję. Według skilla roblox-animation („pięć póz na akcję”, „klatka kluczowa musi zmieniać sylwetkę”, „nie poza na każdą klatkę”) początek ma teraz 5 czytelnych póz: przygotowanie (przysiad, lasso nisko, głowa w dół), lasso w górę, spokojne kręcenie (kręci się pętla, ciało prawie stoi i powoli się zwija), zwinięcie z celowaniem, wyrzut. Klip ma 20 kluczy zamiast 48. Montaż początku: jedno spokojne ujęcie całej postaci z wolnym najazdem, potem okrążenie i zbliżenie z celowaniem (z prawej strony, bo tułów obraca się w prawo). Arkusz póz sprawdzony narzędziem `preview` skilla.

![[pozy poczatku.png]]
![[przebieg v2b_01.jpg]]

**Zasada na przyszłość:** pozy sprawdzać w arkuszu `preview` przed wejściem do gry; najpierw ma się czytać na kilku pozach, dopiero potem dokładać ruch. Zamrożone zrzuty z gry nie nadają się do oceny póz (klip gra dalej w normalnym tempie), tylko nagranie w pełnym tempie.

**Tekstury wgrane (2026-11-13).** Agor wgrał 9 tekstur, a ID są w `AnimeFx.TEXTURE_IDS`. Tuż po wgraniu Roblox przez kilka minut nie wydaje obrazków (błąd „No asset content representation found”), a cząsteczka z niewczytaną teksturą jest niewidoczna. Dlatego AnimeFx wczytuje tekstury na starcie (`ContentProvider:PreloadAsync`) i dopóki któraś się nie wczyta (przetwarzanie, moderacja, odrzucenie), używa tekstury wbudowanej.

**Kamera nie może wejść w teren.** Na nagraniu z teksturami ujęcie skali pokazywało brązową ścianę: kamera stała za lądowaniem w środku zbocza. Każde ujęcie postaci i celu przechodzi teraz przez `clearView`: promień od punktu, na który patrzy kamera, do kamery. Jeśli po drodze trafi w coś widocznego i kolizyjnego, kamera staje 1,5 studa przed tym miejscem (niewidzialne ściany są pomijane). Animację można włączyć w dowolnym miejscu mapy, więc ujęcia muszą to wytrzymać.

## STAR LOOP: okno do poprawy (otwarte)

> [!todo] Nie zamknięte
> Agor (2026-11-13) o wersji 3: „nie jest idealnie, ale o niebo lepiej”. Wersja 3 jest wzorem minimalnej jakości, ale dalej ją poprawiamy, gdy Agor wskaże, co jeszcze nie gra. Każda poprawka: nagranie w pełnym tempie, rozbiór klatka po klatce, porównanie z referencjami, wpis tutaj.

Znane braki:
- dźwięki tymczasowe (własne z ElevenLabs: ładowanie, impact, lot, trafienie, fale, poza);
- w pozie końcowej nie ma lassa w ręce;
- wybuch umiarkowany (większe dopiero w rzadszych animacjach z puli Lucky Throw);
- styl napisu z nazwą i emocje gracza do ustalenia;
- cząsteczki na wbudowanych teksturach (później własne z Blendera).

## Luki: czego brakuje w zasadach

Tu przydałyby się decyzje Agora albo nowe referencje (TikToki):
1. **Lasso jako broń.** Żadna referencja nie pokazuje rzucanej liny, bata ani łańcucha. Brakuje wzoru, jak efektownie pokazać lot i zaciśnięcie pętli (np. ataki łańcuchem albo batem w anime).
2. **Złapanie i pokazanie zwierzaka.** Referencje kończą się wybuchem. Brakuje wzoru „ujawnienia” stworzenia (przywołanie, wejście postaci w anime) i tego, jak połączyć to z obecną ruletką sylwetek.
3. **Krótkie efekty do zwykłych rzutów** (0,3–1 s). Referencje to same wielkie finały. Brakuje przykładów zwykłych ataków z gier typu battlegrounds w Roblox.
4. **Ton.** Gra jest kreskówkowa i ranczerska, a referencje są poważne i bojowe. Czy Lucky Throw ma być na poważnie, czy z humorem (chibi, krople potu, zabawne pozy)?
5. **Emocje gracza** (już zapisane do omówienia): czego używamy oprócz pozy, kamery i napisów.
6. **Dźwięk.** W referencjach gra muzyka, efektów prawie nie słychać. Czy Lucky Throw ma krótki motyw muzyczny i jakie efekty mają pod nim leżeć?
7. **Napisy z nazwą:** styl (nasz UiKit czy coś bardziej „anime”, np. pionowy pędzel), język, czy nazwa ma podtytuł.
8. **Długość i pomijanie:** ile maksymalnie może trwać Lucky Throw w grze (TikTok może mieć dłuższą wersję) i czy pierwszy raz można pominąć.
9. **Inni gracze:** czy widzą czyjś Lucky Throw w świecie (mniejsza wersja), czy tylko ogłoszenie.
10. **Telefony:** jak bardzo upraszczać efekty na słabszych urządzeniach.

## Do omówienia z Agorem

> [!todo] Przypomnieć Agorowi
> Przy robieniu nowych animacji podstawowego rzutu ustalić dokładnie, **skąd biorą się emocje** (Agor: poza i kamera gracza, napisy i nazwy; reszta do omówienia).

- Liczby Lucky Throw (szansa, wagi, pity, czy daje bonus) i lista pierwszych animacji.
- Progi poziomów zwykłych rzutów.
- Czy trening na krowie też dostaje drobne efekty anime.

## Powiązane

- [[Anime - spis]]: spis wszystkich notatek o anime
- [[Referencje anime - analiza 5 TikTokow]]
- [[Throw Lasso - zasady]]
- [[Dzwieki - wlasne z ElevenLabs]]
- [[Animacja wyklucia z noobem - referencja]] (vault Grow an Egg): sposób pracy nad animacjami
