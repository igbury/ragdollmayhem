# Arena: wersja świąteczna (wersja deweloperska)

Stan na 5.12.2026. Wersja świąteczna działa tylko w `src/`, czyli w Studio i dla nxmv3. Do publicznej wersji trafi dopiero po `promote.py`.

## Co jest

- `server/Christmas.luau`: trawa we wszystkich dzielnicach zamienia się w śnieg (biel i dwa odcienie, materiał Snow). Dotyczy to też tego, co odbuduje reset mapy. Modele z `ReplicatedStorage.XmasKit` stawia tylko tam, gdzie ziemia jest płaska i nic nie stoi:
  - choinka na środku placu, z niewidzialnym pniem do zderzeń, i trzy prezenty pod nią,
  - bałwany w 7 kandydackich miejscach,
  - laski cukrowe w 8 miejscach przy pętli.
- `client/Snow.luau`: pada śnieg wokół kamery. Wyłącza się od poziomu 2 trybu wydajności.
- Wyłączanie: atrybut Workspace `Christmas = false` w place albo `ON = false` w `server/Christmas.luau`.

## Modele (Blender przez MCP)

- `assets/xmas/build.py`: X_Tree (choinka z bombkami i gwiazdą), X_Gifts, X_Snowman, X_CandyCane. Narzędzia z `assets/arena2/build.py`, ten sam styl z czarnymi konturami.
- `assets/xmas/export.py`: `XmasKit.glb` (23 siatki, 6,3 tys. trójkątów), `manifest.json`, `install.luau`, `xmas.blend`.

## Wdrożenie do place (jeszcze niezrobione)

1. File > Import 3D `assets/xmas/XmasKit.glb`, z ustawieniami jak przy Arena2Kit: twórca **grupa** 1109456163, No Rig, Studs, Merge Meshes wyłączone, Anchored i Insert Using Scene Position włączone.
2. `assets/xmas/install.luau` w trybie Edit (znajdzie model o nazwie `XmasKit`, `Xmas` albo `Scene`). Zapisać.
3. Bez kitu jest tylko śnieg; serwer pisze wtedy ostrzeżenie `[Christmas]`.

## Sprawdzone (lokalny plik, Studio, klocki zastępcze zamiast siatek)

- 499 części trawy zamienionych w śnieg, żadnej zielonej nie zostało.
- Stanęły: choinka (0, 0), 3 prezenty, 5 z 7 bałwanów i 1 z 8 lasek. Reszta miejsc była zajęta albo pochyła.
- Śnieg pada przy trybie wydajności wyłączonym; przy poziomie 3 się wyłącza.

## Niesprawdzone

- Prawdziwe siatki w grze: kit nie jest jeszcze zaimportowany.
- Telefon i FPS.
- Laski cukrowe: tylko 1 z 8 miejsc było wolne, trzeba przesunąć punkty w `CANES`.
- Lampki na latarniach i światło świąteczne: nie zrobione (zabrakło limitu).
