"""Builds the 'try an NIH test image' gallery for the demo. Run this once on the computer that has the NIH images.

    python make_samples.py --images "C:\\path\\to\\nih\\folder" --csv "C:\\path\\to\\Data_Entry_2017.csv" --test-list "C:\\path\\to\\test_list.txt"

--images is the folder that contains the NIH image folders (images_001 ... images_012) or the PNG files; it is searched recursively.
It picks images ONLY from test_list.txt (images the model never trained on), chosen at random with a fixed seed,
copies them (resized to 512 px) into static/samples/ and writes static/samples/samples.json with the NIH labels.
Nothing is hand-picked for good results: rerun with another --seed to get a different set."""
import argparse, csv, json, os, random
from PIL import Image

RARE = ['Hernia', 'Pneumonia', 'Fibrosis', 'Emphysema']
ap = argparse.ArgumentParser()
ap.add_argument('--images', required=True); ap.add_argument('--csv', required=True); ap.add_argument('--test-list', required=True)
ap.add_argument('--seed', type=int, default=7); ap.add_argument('--per-rare', type=int, default=2)
ap.add_argument('--normal', type=int, default=2); ap.add_argument('--other', type=int, default=2)
ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'samples'))
a = ap.parse_args()

test = set(open(a.test_list).read().split())
rows = {}
with open(a.csv, newline='', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        if r['Image Index'] in test: rows[r['Image Index']] = r
print('test images in csv:', len(rows))
paths = {}
for dp, _, fn in os.walk(a.images):
    for n in fn:
        if n in rows and n.lower().endswith('.png'): paths[n] = os.path.join(dp, n)
print('test images found on disk:', len(paths))
if not paths: raise SystemExit('No test images found. Check --images points at the NIH folder.')

def labs(n): return rows[n]['Finding Labels'].split('|')
def view(n): return rows[n].get('View Position', '')
pool = sorted(n for n in paths if view(n) == 'PA')            # frontal PA images look most like the training data
rng = random.Random(a.seed); picked = []
def take(cond, k):
    c = [n for n in pool if cond(n) and n not in picked]; rng.shuffle(c); picked.extend(c[:k]); return min(k, len(c))
for d in RARE:
    got = take(lambda n, d=d: d in labs(n), a.per_rare)
    if got < a.per_rare: print(f'  only {got} {d} images with PA view found')
take(lambda n: labs(n) == ['No Finding'], a.normal)
take(lambda n: labs(n)[0] in ('Effusion', 'Cardiomegaly', 'Atelectasis') and not set(labs(n)) & set(RARE), a.other)

os.makedirs(a.out, exist_ok=True); meta = []
for n in picked:
    im = Image.open(paths[n]).convert('L'); im.thumbnail((512, 512)); im.save(os.path.join(a.out, n))
    meta.append(dict(file=n, labels=labs(n), view=view(n), age=rows[n].get('Patient Age', ''), sex=rows[n].get('Patient Gender', '')))
json.dump(meta, open(os.path.join(a.out, 'samples.json'), 'w'), indent=1)
print(f'saved {len(meta)} images to {a.out}')
for m in meta: print(' ', m['file'], '|'.join(m['labels']))
