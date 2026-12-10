# daily-babel

One exhibit a day from the gallery of every possible image.

**[Make one →](https://temupo.github.io/daily-babel/)**

![Nine days of exhibits](docs/grid-2027-01-01.png)

Each exhibit is a 30×30 grid where every pixel is one of 16 colours. That gives
**16⁹⁰⁰ ≈ 5.1 × 10¹⁰⁸³** possible images, a number 1,084 digits long. Somewhere in there is
every face, every map, every frame of every film, and a picture of tomorrow. Almost all of it
looks like static.

Every calendar date maps to exactly one exhibit, so the image for a given day is the same for
everyone, forever. This repo makes that image, writes a caption with a fact computed from the
real numbers, and rebuilds any exhibit from its ID.

Inspired by Jorge Luis Borges' short story *The Library of Babel*.

## How it works

- **Date → pixels.** The date, plus a fixed salt, goes through SHA-256 in counter mode. Each
  hex digit of the output becomes one pixel's colour. That makes the result deterministic,
  exactly uniform, and easy to reproduce in any language.
- **The ID is the image.** An exhibit's ID is its 900 pixels written as 900 hex digits. It
  doesn't point to the image. It *is* the image, and `decode` turns it back into a picture.
- **Crisp at Instagram size.** Images render at 1080×1080 with each pixel as a 36×36 block, so
  compression doesn't blur them into mush.
- **No dependencies.** Standard-library Python 3.9+. It even writes its own PNGs.

## Web page

`index.html` is a one-page gallery. **Make one** draws a brand-new random exhibit, the arrows
step through the exhibit for each day, and you can download a 1080×1080 PNG or copy a link that
contains the whole image. It uses the same algorithm as `babel.py`, so a date gives the
identical picture in both.

## Usage

```bash
python babel.py random                        # a brand-new random exhibit -> random.png (+ prints its ID)
python babel.py make                          # today's exhibit -> out/YYYY-MM-DD.png, .txt (caption), .id
python babel.py make --date 2027-01-01 --days 1000   # a run of 1,000 days
python babel.py caption --date 2027-03-14     # print a caption
python babel.py grid --date 2027-01-01        # 3×3 preview of consecutive days
python babel.py decode out/2027-01-01.id -o exhibit.png   # rebuild an exhibit from its ID
```

## Example caption

```
Exhibit #1 · Friday, January 1, 2027

Every image that could ever exist is in here: your future, your past, and everything else.
This is the one for today.

There are 5.1 × 10¹⁰⁸³ possible 30×30 images in 16 colours. Written out, that number is
1,084 digits long.

Shown so far: 1
Still to come: about 5.1 × 10¹⁰⁸³
ID: f060f024…658bbe58
```

Facts rotate daily. All of them are calculated in code, not typed in, so they stay correct if
you change the grid size or palette.

## Settings

At the top of `babel.py`:

| Setting      | Default        | Notes                                                    |
|--------------|----------------|----------------------------------------------------------|
| `GRID`       | `30`           | Pixels per side. 1080 divides evenly by 30.              |
| `START_DATE` | `2027-01-01`   | The date of Exhibit #1.                                  |
| `SALT`       | `daily-babel/v1` | Changing it changes every exhibit. Pick once and keep it. |
| `PALETTE`    | 16 colours     | The order defines the IDs.                               |

## Roadmap

- [ ] Post to Instagram automatically every day (Graph API + GitHub Actions)
- [ ] Upload any image to find its nearest exhibit

## License

MIT
