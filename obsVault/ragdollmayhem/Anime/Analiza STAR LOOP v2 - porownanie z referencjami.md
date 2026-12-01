---
title: "Analiza STAR LOOP v2 - porownanie z referencjami"
aliases:
  - STAR LOOP v2 klatka po klatce
type: analysis
project: Throw Lasso
created: 2026-11-13
source:
  - "Nagranie STAR LOOP v2 z okna Studio (Play, 30 kl./s; realnie co druga klatka się powtarza, więc rozdzielczość czasu to ~1/15 s)"
  - "v5, v1, v3 z [[Referencje anime - analiza 5 TikTokow]]"
tags:
  - animacja
  - analiza
  - vfx
  - throw-lasso
---

# Analiza STAR LOOP v2: porównanie z referencjami

> [!summary] Werdykt
> Agor: ładowanie super, wszystko po wyrzucie tandetne, a najsłabsze są impact frame i efekt przy uderzeniu. Pomiar potwierdza: po uderzeniu **93% klatek prawie stoi** (średni ruch 1,9 przy 32 w v5), wybuch zajmuje **około 5% kadru** (v5 około 40–50%, v3 około 70%), a impact frame przy trafieniu to **puste kolorowe plansze z kółkiem**, bez żadnej treści. U referencji każda klatka impactu pokazuje scenę albo kształty. Problemem nie jest liczba efektów, tylko **pustka, mała skala i brak ciągu dalszego**.

## Oś czasu po wyrzucie (moje nagranie)

| Czas w nagraniu | Co widać | Ocena |
|---|---|---|
| 2,80–3,10 | impact przy wyrzucie: czarna → 4 klatki czarnej sylwetki na bieli → 2 klatki „biała na czerni”, ale sylwetki prawie nie widać (błąd: biała sylwetka renderuje się ciemna) → 2 klatki sylwetki na pomarańczowym | sam pomysł działa, ale sylwetka trwa za długo (prawdopodobnie przycięcie przy klonowaniu postaci do ViewportFrame), a środkowa klatka jest zepsuta |
| 3,13–3,23 | przez ramię: półksiężyc i iskry | półksiężyc mały i daleko, ujęcie krótkie |
| 3,27–4,10 | lot: kamera za lassem | lasso to mała kropka w środku kadru przez 0,85 s, linie prędkości cienkie, iskierki ledwo widać |
| 4,13–4,30 | zaciskający się pierścień | czytelny, ale mały i daleko |
| 4,33–4,83 | impact przy trafieniu: 4 klatki białego kółka na czerni, potem cyjan, biały, czerwony, żółty, pomarańczowy, biały, każdy po 2 klatki | **najsłabszy moment**: same płaskie plansze, równy rytm „tik-tak”, nic na nich nie ma |
| 4,87–5,10 | plan z daleka: gwiazda i korona kolców | wybuch to ~5% kadru, znika po 0,4 s |
| 5,10–5,87 | trawa i napis STAR LOOP! | martwa sekunda: nic się nie rusza, napis mały, pomarańcz na zieleni słabo kontrastuje |
| 5,87–6,23 | do czerni | w porządku |

## Porównanie obok siebie

**Impact przy wyrzucie.** U mnie sylwetka stoi bez zmian, a jedna klatka jest zepsuta. W v5 sylwetka jest progowana z otoczeniem (włosy, dłoń, pierścień, rozbryzg), a każda klatka jest inna.
![[moje - impact przy wyrzucie.jpg]]
![[v5 - impact przy strzale.jpg]]

**Lot.** U mnie lasso to kropka w oddali. W v5 pocisk jest duży, świeci, ma gruby ślad, iskry i linie wokół, a kamera jest tuż za nim.
![[moje - wyrzut i lot.jpg]]
![[v5 - lot.jpg]]

**Impact przy trafieniu.** U mnie jest 6 pustych plansz w kolorach. W v5 każda klatka ma treść: odwrócona scena, siatka, gwiazdy, koło, sylwetka wybuchu. Kolory zmieniają się co klatkę i nieregularnie.
![[moje - zaciśnięcie i impact przy trafieniu.jpg]]
![[v5 - impact przy trafieniu.jpg]]

**Po uderzeniu.** U mnie mały błysk, a potem pusta trawa. W v5 przez ponad 4 s rośnie wielowarstwowy wybuch: kopuła, rdzeń, pierścienie, czarne linie, gwiazdy, dym, a co 0,2–0,5 s dochodzą nowe kolce. W v3 po ciosie plan stoi, ale efekt zajmuje prawie cały kadr.
![[moje - po uderzeniu.jpg]]
![[v5 - po trafieniu.jpg]]
![[v3 - plan dla skali.jpg]]

## Liczby

| | Średni ruch na klatkę | Klatki prawie bez ruchu | Wielkość efektu w kadrze |
|---|---|---|---|
| **Moje, po uderzeniu (1 s)** | 1,9 | 93% | ~5% |
| v5, po trafieniu (4,3 s) | 32 | 0% | ~40–50% |
| v1, finisher (1,9 s) | 50 | 4% | ~cały kadr |
| v3, plan dla skali (1,9 s) | 3,5 | 68% | ~70% |

Nieruchomy kadr nie jest błędem (v3 też stoi), ale tylko wtedy, gdy efekt jest ogromny i trzymany celowo. U mnie kadr stoi, a efektu prawie nie ma.

## Wnioski (zasady do dopisania)

1. **Impact frame musi mieć treść.** Każda klatka pokazuje scenę: sylwetkę postaci, lassa albo wybuchu, progowaną albo odwróconą, plus kształty (gwiazda, kolce, rozbryzg, linie). Pusta kolorowa plansza to nie impact frame.
2. **Nieregularny rytm impactu.** Mieszać długości (1 klatka, 1, 2, 1, 3) i treść (sylwetka, odwrócona scena, kształt). Równe „tik-tak” w sześciu kolorach wygląda jak migająca reklama.
3. **Wybuch po impakcie musi być DUŻY:** 30–60% kadru w chwili szczytu. Kamera bliżej albo efekt większy. Plan z daleka ma sens tylko wtedy, gdy efekt jest w nim ogromny (v2 filar, v3 kopuła).
4. **Wybuch ma ciąg dalszy przez 1,5–3 s:** kopuła albo filar rośnie, co 0,2–0,5 s nowa fala kolców albo pierścień, dym, opadające odłamki, a kamera powoli się rusza albo trzęsie. Zero „martwych sekund”.
5. **Pokazać skutek i postać.** Po wybuchu cięcie na gracza w pozie (v1, v3 kończą zatrzymaniem na pozie) albo na krater i dym (v2). Napis z nazwą wtedy na postaci, duży i kontrastowy (biel albo kolor z czarnym obrysem, nie pomarańcz na zieleni).
6. **Lot: pocisk ma być duży w kadrze.** Kamera tuż za pętlą, pętla świeci i ma gruby ślad, iskry i linie wokół niej, a lot krótszy (0,5–0,7 s). Kropka w oddali przez prawie sekundę zabija tempo.
7. **Technicznie:**
   - Sklonować postać do ViewportFrame zawczasu (przy ładowaniu), żeby nie było przycięcia w chwili impactu.
   - Naprawić „białą sylwetkę na czerni”: potrzebne `Ambient` + `LightColor` i jasne części, albo części białe z `Material = Neon` tylko wewnątrz ViewportFrame (to nie świat gry), albo osobny obraz. Do decyzji Agora, bo zasada „bez Neonu” dotyczy gry.
8. **Nagrywać i oglądać w pełnym tempie, nie tylko na zatrzymanych kadrach.** Zatrzymany kadr pokazywał „ładny” wybuch, a w ruchu trwa on 0,4 s i ginie w kadrze.

## Plan poprawek STAR LOOP (do zatwierdzenia)

- Impact przy trafieniu: 8–10 klatek z treścią (sylwetka wybuchu i lassa, odwrócona scena, gwiazda, kolce), nieregularny rytm, biały środek.
- Ujęcie trafienia bliżej (pętla i wybuch na pół kadru), potem cięcie na plan z daleka z wybuchem rosnącym w kolumnę lub kopułę w kolorze lassa.
- 1,5 s ciągu dalszego: 3 fale kolców, pierścienie, dym, opadające odłamki, wolny najazd kamery.
- Na koniec gracz w pozie i duży napis.
- Lot krótszy, z kamerą bliżej pętli i grubszym śladem.

## Wersja 3: co zmieniono i wynik (2026-11-13)

Agor: wybuch nie musi być duży (większe będą w rzadszych animacjach), poprawić resztę.

- **Impact frame z treścią:** przy wyrzucie sylwetka postaci i lassa z liniami mangi (biała na czerni już działa: kopie są białe, a kolor daje oświetlenie ViewportFrame, bez Neonu); przy trafieniu 11 klatek z lassem, gwiazdą, koroną kolców, odłamkami, liniami i dopełniającym kolorem, w rytmie 1-2-1-1-1-1-2-1-1. Kopie postaci i lassa powstają na starcie i tylko kopiują pozycje (bez przycięcia).
- **Lot krótszy** (1 s zamiast 1,35), kamera tuż za pętlą, bez śladu i liny w tym ujęciu (z tej kamery robiły szary klin przez pół ekranu), za to świecąca pętla, poświata i iskierki.
- **Trafienie bliżej**, potem 3 fale (gwiazda, korona, odłamki → druga korona i fala → pierścień w kolorze lassa, iskierki).
- **Koniec:** gracz w pozie po rzucie, kamera nisko z boku, duży biały napis z czarnym obrysem.

| Pomiar | v2 | v3 |
|---|---|---|
| ruch po uderzeniu (0,8 s) | 1,9 | 12,8 |
| klatki prawie bez ruchu po uderzeniu | 93% | 9% |
| klatki prawie bez ruchu od wyrzutu do końca | 37% | 15% |

![[v3 - wyrzut i lot.jpg]]
![[v3 - trafienie i fale.jpg]]

Nagranie: `output/screens/star_loop_v3.mp4` (poza repo). Nadal do zrobienia: własne dźwięki, w pozie końcowej nie ma lassa w ręce.

## Powiązane

- [[Animacja rzutu - kierunek anime]]
- [[VFX - jak robic efekty zeby pasowaly]]
- [[Referencje anime - analiza 5 TikTokow]]
